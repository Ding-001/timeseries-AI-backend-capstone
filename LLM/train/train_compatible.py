#!/usr/bin/env python3
"""
兼容torch 1.12的QLoRA训练脚本 - 增强版
使用老版本包的兼容API，集成训练指标收集
"""
import torch
import json
import time
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    Trainer,
    TrainerCallback
)
from peft import LoraConfig, get_peft_model, TaskType
from torch.utils.data import Dataset
import os
from metrics_collector import MetricsCollector

class MetricsCallback(TrainerCallback):
    """训练指标收集回调"""
    def __init__(self, metrics_collector):
        self.metrics_collector = metrics_collector
        
    def on_log(self, args, state, control, logs=None, **kwargs):
        """每次日志记录时收集指标"""
        if logs is None:
            return
            
        # 获取所有可能的loss字段
        train_loss = logs.get("loss")  # 训练时是"loss"不是"train_loss"
        eval_loss = logs.get("eval_loss") 
        lr = logs.get("learning_rate")
        
        # 获取GPU内存使用
        gpu_memory = None
        if torch.cuda.is_available():
            gpu_memory = torch.cuda.memory_allocated() / 1024**3
        
        # 记录训练loss或评估loss
        if train_loss is not None or eval_loss is not None:
            self.metrics_collector.log_epoch_metrics(
                epoch=state.epoch if state.epoch else 0,
                train_loss=train_loss if train_loss is not None else 0.0,
                eval_loss=eval_loss,
                lr=lr,
                gpu_memory_used=gpu_memory,
                step=state.global_step
            )

class SimpleDataset(Dataset):
    def __init__(self, jsonl_file, tokenizer, max_length=256):
        self.data = []
        with open(jsonl_file, 'r', encoding='utf-8') as f:
            for line in f:
                self.data.append(json.loads(line.strip()))
        
        self.tokenizer = tokenizer
        self.max_length = max_length
        
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        item = self.data[idx]
        
        # 简化的prompt格式
        text = f"Question: {item['instruction']}\nAnswer: {item['output']}<|endoftext|>"
        
        # Tokenize
        encoding = self.tokenizer(
            text,
            truncation=True,
            max_length=self.max_length,
            padding="max_length",
            return_tensors="pt"
        )
        
        return {
            "input_ids": encoding["input_ids"].flatten(),
            "attention_mask": encoding["attention_mask"].flatten(),
            "labels": encoding["input_ids"].flatten()
        }

def train():
    start_time = time.time()
    print("🚀 开始兼容版QLoRA微调 - 增强版...")
    
    # 创建带时间戳的运行目录
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_name = f"run_{timestamp}"
    run_dir = f"./runs/{run_name}"
    
    # 创建目录结构
    os.makedirs(f"{run_dir}/model", exist_ok=True)
    os.makedirs(f"{run_dir}/metrics", exist_ok=True)
    os.makedirs(f"{run_dir}/checkpoints", exist_ok=True)
    
    print(f"📁 本次训练保存在: {run_dir}")
    
    # 初始化指标收集器，指向带时间戳的目录
    metrics_collector = MetricsCollector(f"{run_dir}/metrics")
    
    # 使用本地GPT-Neo 1.3B模型
    model_name = "./gpt-neo-1.3B"
    output_dir = f"{run_dir}/model"
    
    print(f"📦 加载模型: {model_name}")
    print(f"🔥 CUDA可用: {torch.cuda.is_available()}")
    
    # GPT-Neo使用标准GPT2 tokenizer，兼容性好
    print("📥 加载GPT-Neo tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    tokenizer.pad_token = tokenizer.eos_token
    print("✅ Tokenizer加载成功")
    
    # 加载模型 - 使用转换后的pytorch_model.bin
    print("📦 加载GPT-Neo模型...")
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=torch.float16,
        device_map="auto" if torch.cuda.is_available() else None,
        local_files_only=True  # 只使用本地文件
    )
    print("✅ 模型加载成功")
    
    # LoRA配置 - 适配GPT-Neo
    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=64,                    # 适中的rank
        lora_alpha=128,          # 适中的alpha  
        lora_dropout=0.05,
        target_modules=["c_attn", "c_proj"]  # GPT-Neo的attention模块
    )
    
    # 应用LoRA
    model = get_peft_model(model, lora_config)
    
    print("📊 可训练参数:")
    model.print_trainable_parameters()
    
    # 加载数据集
    print("📁 加载数据集...")
    train_dataset = SimpleDataset("../data/merged_iaq_train.jsonl", tokenizer)
    eval_dataset = SimpleDataset("../data/merged_iaq_val.jsonl", tokenizer)
    
    print(f"训练样本: {len(train_dataset)}")
    print(f"验证样本: {len(eval_dataset)}")
    
    # 启动指标收集
    metrics_collector.start_training(model, tokenizer, train_dataset, eval_dataset)
    
    # 跳过训练前测试，避免PEFT模型设备问题
    print("🧪 训练前测试跳过 (PEFT模型设备管理问题)")
    base_responses = []
    
    # 训练参数 - 适配GPT-Neo 1.3B显存需求，增加训练轮数
    training_args = TrainingArguments(
        output_dir=f"{run_dir}/checkpoints",  # checkpoint保存到独立目录
        num_train_epochs=3,              # 增加到3个epochs获得更好效果
        per_device_train_batch_size=2,   # 进一步降低到2避免OOM
        gradient_accumulation_steps=4,   # 增加accumulation补偿
        per_device_eval_batch_size=2,    # 同步降低
        warmup_steps=100,                # 增加warmup steps
        logging_steps=25,                # 更频繁的日志记录
        eval_steps=50,                   # 增加评估频率
        save_strategy="steps",           # 改为按步数保存，与评估策略匹配
        save_steps=50,                   # 保存步数间隔
        evaluation_strategy="steps",     # 改为按步数评估获得更多数据点
        save_total_limit=2,              # 保存更多检查点
        load_best_model_at_end=True,     # 加载最佳模型
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        learning_rate=5e-4,
        fp16=torch.cuda.is_available(),  # 老版本用fp16
        logging_dir="./logs",
        report_to="none",
        remove_unused_columns=False,
        dataloader_num_workers=0,        # 避免多进程问题
    )
    
    # 创建trainer，添加指标收集回调
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        tokenizer=tokenizer,
        callbacks=[MetricsCallback(metrics_collector)],
    )
    
    # 开始训练
    print("🏃 开始训练...")
    train_start = time.time()
    trainer.train()
    train_time = time.time() - train_start
    
    # 保存模型
    print(f"💾 保存模型到: {output_dir}")
    trainer.save_model(output_dir)
    tokenizer.save_pretrained(output_dir)
    
    # 创建软链接指向最新模型（方便API服务使用）
    latest_link = "./latest_model"
    if os.path.islink(latest_link):
        os.unlink(latest_link)
    os.symlink(f"{run_dir}/model", latest_link, target_is_directory=True)
    print(f"🔗 创建软链接: latest_model -> {run_dir}/model")
    
    total_time = time.time() - start_time
    print("✅ 训练完成！")
    print(f"⏱️  训练时间: {train_time/60:.1f}分钟")
    print(f"⏱️  总时间: {total_time/60:.1f}分钟")
    
    # 训练后生成质量测试
    print("🧪 训练后模型质量测试...")
    try:
        finetuned_responses = metrics_collector.test_generation_quality(model, tokenizer)
        # 对比训练前后结果
        if base_responses:
            metrics_collector.compare_models(base_responses, finetuned_responses)
    except Exception as e:
        print(f"训练后测试跳过 (设备问题): {e}")
        finetuned_responses = []
    
    # 完成指标收集并保存
    metrics_collector.finish_training()
    
    # 保存训练配置信息
    import json
    run_info = {
        "run_name": run_name,
        "timestamp": timestamp,
        "model_base": model_name,
        "training_samples": len(train_dataset),
        "validation_samples": len(eval_dataset),
        "epochs": training_args.num_train_epochs,
        "batch_size": training_args.per_device_train_batch_size,
        "gradient_accumulation": training_args.gradient_accumulation_steps,
        "learning_rate": training_args.learning_rate,
        "total_time_minutes": total_time/60,
        "final_model_path": output_dir,
        "lora_config": {
            "r": lora_config.r,
            "alpha": lora_config.lora_alpha,
            "dropout": lora_config.lora_dropout,
            "target_modules": lora_config.target_modules
        }
    }
    
    with open(f"{run_dir}/run_info.json", "w") as f:
        json.dump(run_info, f, indent=2)
    print(f"📝 保存运行信息到: {run_dir}/run_info.json")
    
    # 快速测试 - 修复类型错误
    print("\n🧪 快速测试:")
    model.eval()
    test_prompt = "Question: What is the CO2 in room K-C27-106?\nAnswer:"
    inputs = tokenizer(test_prompt, return_tensors="pt")
    if torch.cuda.is_available():
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
    
    try:
        # 临时切换到float32避免类型冲突
        model = model.float()
        
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=50,
                temperature=0.7,
                pad_token_id=tokenizer.eos_token_id,
                do_sample=True
            )
        
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        print(f"输入: What is the CO2 in room K-C27-106?")
        print(f"输出: {response[len(test_prompt):]}")
        
    except Exception as e:
        print(f"测试生成时遇到错误: {e}")
        print("训练已成功完成，模型已保存！")

if __name__ == "__main__":
    train()