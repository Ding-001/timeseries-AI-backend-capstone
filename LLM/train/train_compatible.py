#!/usr/bin/env python3
"""
兼容torch 1.12的QLoRA训练脚本
使用老版本包的兼容API
"""
import torch
import json
import time
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    Trainer
)
from peft import LoraConfig, get_peft_model, TaskType
from torch.utils.data import Dataset
import os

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
    print("🚀 开始兼容版QLoRA微调...")
    
    # 使用本地GPT-Neo 1.3B模型
    model_name = "./gpt-neo-1.3B"
    output_dir = "./iaq_gptneo_model"
    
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
    train_dataset = SimpleDataset("iaq_dataset_train.jsonl", tokenizer)
    eval_dataset = SimpleDataset("iaq_dataset_val.jsonl", tokenizer)
    
    print(f"训练样本: {len(train_dataset)}")
    print(f"验证样本: {len(eval_dataset)}")
    
    # 训练参数 - 适配GPT-Neo 1.3B显存需求
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=1,              # 1个epoch先跑通
        per_device_train_batch_size=4,   # 降低到4避免OOM
        gradient_accumulation_steps=2,   # 增加accumulation补偿
        per_device_eval_batch_size=4,    # 同步降低
        warmup_steps=50,
        logging_steps=50,
        save_strategy="epoch",
        evaluation_strategy="epoch",
        learning_rate=5e-4,
        fp16=torch.cuda.is_available(),  # 老版本用fp16
        logging_dir="./logs",
        report_to="none",
        remove_unused_columns=False,
        dataloader_num_workers=0,        # 避免多进程问题
    )
    
    # 创建trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        tokenizer=tokenizer,
    )
    
    # 开始训练
    print("🏃 开始训练...")
    train_start = time.time()
    trainer.train()
    train_time = time.time() - train_start
    
    # 保存模型
    print(f"💾 保存模型到: {output_dir}")
    trainer.save_model()
    tokenizer.save_pretrained(output_dir)
    
    total_time = time.time() - start_time
    print("✅ 训练完成！")
    print(f"⏱️  训练时间: {train_time/60:.1f}分钟")
    print(f"⏱️  总时间: {total_time/60:.1f}分钟")
    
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