"""
增强版 QLoRA 训练脚本
专门为 DeepSeek R1 洞察生成优化的微调训练
"""

import os
import sys
import json
import yaml
import argparse
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
import warnings

import torch
import transformers
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
    Trainer,
    DataCollatorForSeq2Seq,
    EarlyStoppingCallback
)
from peft import (
    LoraConfig,
    get_peft_model,
    prepare_model_for_kbit_training,
    PeftModel,
    TaskType
)
from datasets import load_dataset, Dataset
import numpy as np
from tqdm.auto import tqdm

# 抑制一些警告
warnings.filterwarnings("ignore", category=FutureWarning)
os.environ["TOKENIZERS_PARALLELISM"] = "false"

class InsightQLoRATrainer:
    """
    专门为洞察生成优化的 QLoRA 训练器
    """
    
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.setup_logging()
        
        # 初始化组件
        self.tokenizer = None
        self.model = None
        self.training_args = None
        self.trainer = None
        
        # 检查硬件
        self.device = self._check_hardware()
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """加载配置文件"""
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def setup_logging(self):
        """设置日志"""
        log_dir = Path(self.config['monitoring']['logging_dir'])
        log_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = log_dir / f"training_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=getattr(logging, self.config['monitoring']['log_level'].upper()),
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Logging initialized. Log file: {log_file}")
    
    def _check_hardware(self) -> str:
        """检查硬件配置"""
        if torch.cuda.is_available():
            device = f"cuda:{torch.cuda.current_device()}"
            gpu_name = torch.cuda.get_device_name()
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1e9
            
            self.logger.info(f"GPU detected: {gpu_name}")
            self.logger.info(f"GPU memory: {gpu_memory:.1f} GB")
            
            if gpu_memory < 12:
                self.logger.warning("Low GPU memory detected. Consider reducing batch size.")
                
        else:
            device = "cpu"
            self.logger.warning("No GPU detected. Training will be very slow on CPU.")
            
        return device
    
    def setup_model_and_tokenizer(self):
        """设置模型和分词器"""
        self.logger.info("Loading tokenizer and model...")
        
        model_name = self.config['model']['base_model']
        
        # 加载分词器
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=self.config['model']['trust_remote_code'],
            padding_side="right"
        )
        
        # 添加 pad token 如果不存在
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
            self.tokenizer.pad_token_id = self.tokenizer.eos_token_id
        
        # 配置量化
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=self.config['quantization']['load_in_4bit'],
            bnb_4bit_quant_type=self.config['quantization']['bnb_4bit_quant_type'],
            bnb_4bit_use_double_quant=self.config['quantization']['bnb_4bit_use_double_quant'],
            bnb_4bit_compute_dtype=getattr(torch, self.config['quantization']['bnb_4bit_compute_dtype'])
        )
        
        # 加载基础模型
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=quantization_config,
            device_map=self.config['hardware']['device_map'],
            trust_remote_code=self.config['model']['trust_remote_code'],
            torch_dtype=torch.bfloat16 if self.config['optimization']['bf16'] else torch.float16,
            low_cpu_mem_usage=self.config['optimization']['low_cpu_mem_usage']
        )
        
        # 准备模型进行训练
        self.model = prepare_model_for_kbit_training(self.model)
        
        # 配置 LoRA
        lora_config = LoraConfig(
            r=self.config['lora']['r'],
            lora_alpha=self.config['lora']['alpha'],
            target_modules=self.config['lora']['target_modules'],
            lora_dropout=self.config['lora']['dropout'],
            bias=self.config['lora']['bias'],
            task_type=TaskType.CAUSAL_LM
        )
        
        # 应用 LoRA
        self.model = get_peft_model(self.model, lora_config)
        
        # 启用梯度检查点
        if self.config['optimization']['gradient_checkpointing']:
            self.model.enable_input_require_grads()
        
        self.logger.info(f"Model loaded: {model_name}")
        self.logger.info(f"Trainable parameters: {self.model.num_parameters():,}")
        self.model.print_trainable_parameters()
    
    def load_and_prepare_dataset(self, dataset_path: str) -> Dataset:
        """加载和准备数据集"""
        self.logger.info(f"Loading dataset from: {dataset_path}")
        
        # 加载 JSONL 数据
        dataset = load_dataset('json', data_files=dataset_path, split='train')
        
        self.logger.info(f"Dataset size: {len(dataset):,} samples")
        
        # 数据预处理
        def preprocess_function(examples):
            # 构建完整的训练文本
            full_texts = []
            for i in range(len(examples['instruction'])):
                # 使用 ChatML 格式
                text = f\"\"\"<|im_start|>system\n{examples['instruction'][i]}<|im_end|>\n<|im_start|>user\n{examples['input'][i]}<|im_end|>\n<|im_start|>assistant\n{examples['output'][i]}<|im_end|>\"\"\"\n                full_texts.append(text)\n            \n            # 分词\n            tokenized = self.tokenizer(\n                full_texts,\n                truncation=True,\n                padding=False,\n                max_length=self.config['data']['max_length'],\n                return_tensors=None\n            )\n            \n            # 设置标签（忽略输入部分的损失）\n            tokenized[\"labels\"] = tokenized[\"input_ids\"].copy()\n            \n            return tokenized\n        \n        # 应用预处理\n        tokenized_dataset = dataset.map(\n            preprocess_function,\n            batched=True,\n            num_proc=self.config['data']['preprocessing_num_workers'],\n            remove_columns=dataset.column_names,\n            desc=\"Tokenizing dataset\"\n        )\n        \n        # 分割数据集\n        train_size = int(self.config['data']['train_split'] * len(tokenized_dataset))\n        train_dataset = tokenized_dataset.select(range(train_size))\n        eval_dataset = tokenized_dataset.select(range(train_size, len(tokenized_dataset)))\n        \n        self.logger.info(f\"Train set size: {len(train_dataset):,}\")\n        self.logger.info(f\"Eval set size: {len(eval_dataset):,}\")\n        \n        return train_dataset, eval_dataset\n    \n    def setup_training_arguments(self) -> TrainingArguments:\n        \"\"\"设置训练参数\"\"\"\n        training_config = self.config['training']\n        optimization_config = self.config['optimization']\n        monitoring_config = self.config['monitoring']\n        \n        # 确保输出目录存在\n        output_dir = Path(training_config['output_dir'])\n        output_dir.mkdir(parents=True, exist_ok=True)\n        \n        args = TrainingArguments(\n            # 基础配置\n            output_dir=str(output_dir),\n            num_train_epochs=training_config['num_train_epochs'],\n            per_device_train_batch_size=training_config['per_device_train_batch_size'],\n            per_device_eval_batch_size=training_config['per_device_eval_batch_size'],\n            gradient_accumulation_steps=training_config['gradient_accumulation_steps'],\n            \n            # 优化器配置\n            learning_rate=training_config['learning_rate'],\n            weight_decay=training_config['weight_decay'],\n            lr_scheduler_type=training_config['lr_scheduler_type'],\n            warmup_ratio=training_config['warmup_ratio'],\n            \n            # 日志和保存\n            logging_dir=monitoring_config['logging_dir'],\n            logging_steps=training_config['logging_steps'],\n            save_steps=training_config['save_steps'],\n            save_total_limit=training_config['save_total_limit'],\n            \n            # 评估配置\n            evaluation_strategy=\"steps\",\n            eval_steps=training_config['eval_steps'],\n            load_best_model_at_end=training_config['load_best_model_at_end'],\n            metric_for_best_model=training_config['metric_for_best_model'],\n            greater_is_better=training_config['greater_is_better'],\n            \n            # 优化设置\n            fp16=optimization_config['fp16'],\n            bf16=optimization_config['bf16'],\n            gradient_checkpointing=optimization_config['gradient_checkpointing'],\n            dataloader_pin_memory=optimization_config['dataloader_pin_memory'],\n            group_by_length=optimization_config['group_by_length'],\n            \n            # 其他设置\n            remove_unused_columns=training_config['remove_unused_columns'],\n            run_name=training_config['run_name'],\n            seed=training_config['seed'],\n            dataloader_num_workers=training_config['dataloader_num_workers'],\n            \n            # 报告设置\n            report_to=training_config['report_to']\n        )\n        \n        return args\n    \n    def setup_trainer(self, train_dataset: Dataset, eval_dataset: Dataset):\n        \"\"\"设置训练器\"\"\"\n        self.training_args = self.setup_training_arguments()\n        \n        # 数据整理器\n        data_collator = DataCollatorForSeq2Seq(\n            tokenizer=self.tokenizer,\n            model=self.model,\n            padding=True,\n            return_tensors=\"pt\"\n        )\n        \n        # 回调函数\n        callbacks = []\n        \n        # 早停回调\n        if self.config['training'].get('early_stopping', False):\n            early_stopping = EarlyStoppingCallback(\n                early_stopping_patience=3,\n                early_stopping_threshold=0.01\n            )\n            callbacks.append(early_stopping)\n        \n        # 创建训练器\n        self.trainer = Trainer(\n            model=self.model,\n            args=self.training_args,\n            train_dataset=train_dataset,\n            eval_dataset=eval_dataset,\n            tokenizer=self.tokenizer,\n            data_collator=data_collator,\n            callbacks=callbacks\n        )\n        \n        self.logger.info(\"Trainer setup completed\")\n    \n    def train(self, dataset_path: str, resume_from_checkpoint: Optional[str] = None):\n        \"\"\"执行训练\"\"\"\n        try:\n            # 设置模型和分词器\n            self.setup_model_and_tokenizer()\n            \n            # 加载数据集\n            train_dataset, eval_dataset = self.load_and_prepare_dataset(dataset_path)\n            \n            # 设置训练器\n            self.setup_trainer(train_dataset, eval_dataset)\n            \n            # 开始训练\n            self.logger.info(\"Starting training...\")\n            train_result = self.trainer.train(resume_from_checkpoint=resume_from_checkpoint)\n            \n            # 保存模型\n            self.logger.info(\"Saving final model...\")\n            self.trainer.save_model()\n            self.tokenizer.save_pretrained(self.training_args.output_dir)\n            \n            # 保存训练统计\n            self._save_training_stats(train_result)\n            \n            self.logger.info(\"Training completed successfully!\")\n            \n        except Exception as e:\n            self.logger.error(f\"Training failed: {e}\")\n            raise\n    \n    def _save_training_stats(self, train_result):\n        \"\"\"保存训练统计信息\"\"\"\n        stats = {\n            \"train_runtime\": train_result.metrics[\"train_runtime\"],\n            \"train_samples_per_second\": train_result.metrics[\"train_samples_per_second\"],\n            \"train_steps_per_second\": train_result.metrics[\"train_steps_per_second\"],\n            \"total_flos\": train_result.metrics[\"total_flos\"],\n            \"train_loss\": train_result.metrics[\"train_loss\"],\n            \"config\": self.config,\n            \"timestamp\": datetime.now().isoformat()\n        }\n        \n        stats_file = Path(self.training_args.output_dir) / \"training_stats.json\"\n        with open(stats_file, 'w', encoding='utf-8') as f:\n            json.dump(stats, f, indent=2, ensure_ascii=False)\n        \n        self.logger.info(f\"Training stats saved to: {stats_file}\")\n    \n    def evaluate_model(self, test_dataset_path: Optional[str] = None):\n        \"\"\"评估模型性能\"\"\"\n        if test_dataset_path:\n            # 加载测试数据集\n            test_dataset = load_dataset('json', data_files=test_dataset_path, split='train')\n            \n            # 评估\n            eval_results = self.trainer.evaluate(eval_dataset=test_dataset)\n            \n            self.logger.info(f\"Evaluation results: {eval_results}\")\n            \n            return eval_results\n        else:\n            self.logger.warning(\"No test dataset provided for evaluation\")\n    \n    def generate_sample_insights(self, sample_inputs: List[str], output_file: Optional[str] = None):\n        \"\"\"生成样本洞察以测试模型\"\"\"\n        self.logger.info(\"Generating sample insights...\")\n        \n        generation_config = self.config['generation']\n        \n        results = []\n        \n        for i, input_text in enumerate(sample_inputs):\n            # 构建提示\n            prompt = f\"\"\"<|im_start|>system\nYou are a senior building performance analyst specializing in Australian commercial buildings. Generate surprising, actionable insights that reveal hidden patterns and business opportunities.<|im_end|>\n<|im_start|>user\n{input_text}<|im_end|>\n<|im_start|>assistant\n\"\"\"\n            \n            # 分词\n            inputs = self.tokenizer(prompt, return_tensors=\"pt\").to(self.model.device)\n            \n            # 生成\n            with torch.no_grad():\n                outputs = self.model.generate(\n                    **inputs,\n                    max_new_tokens=generation_config['max_new_tokens'],\n                    temperature=generation_config['temperature'],\n                    top_p=generation_config['top_p'],\n                    do_sample=generation_config['do_sample'],\n                    repetition_penalty=generation_config['repetition_penalty'],\n                    pad_token_id=self.tokenizer.eos_token_id\n                )\n            \n            # 解码\n            generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)\n            insight = generated_text.split(\"<|im_start|>assistant\\n\")[-1]\n            \n            results.append({\n                \"input\": input_text,\n                \"generated_insight\": insight,\n                \"sample_id\": i + 1\n            })\n            \n            self.logger.info(f\"Generated insight {i + 1}/{len(sample_inputs)}\")\n        \n        if output_file:\n            with open(output_file, 'w', encoding='utf-8') as f:\n                json.dump(results, f, indent=2, ensure_ascii=False)\n            self.logger.info(f\"Sample insights saved to: {output_file}\")\n        \n        return results\n\ndef main():\n    \"\"\"主函数\"\"\"\n    parser = argparse.ArgumentParser(description=\"QLoRA training for DeepSeek insight generation\")\n    parser.add_argument(\"--config\", type=str, required=True, help=\"Path to training config YAML file\")\n    parser.add_argument(\"--dataset\", type=str, required=True, help=\"Path to training dataset JSONL file\")\n    parser.add_argument(\"--resume\", type=str, help=\"Path to checkpoint to resume from\")\n    parser.add_argument(\"--test-dataset\", type=str, help=\"Path to test dataset for evaluation\")\n    parser.add_argument(\"--generate-samples\", action=\"store_true\", help=\"Generate sample insights after training\")\n    \n    args = parser.parse_args()\n    \n    print(\"🚀 Starting DeepSeek QLoRA Training for Insight Generation\")\n    print(f\"📄 Config: {args.config}\")\n    print(f\"📊 Dataset: {args.dataset}\")\n    \n    # 创建训练器\n    trainer = InsightQLoRATrainer(args.config)\n    \n    # 执行训练\n    trainer.train(args.dataset, resume_from_checkpoint=args.resume)\n    \n    # 评估（如果提供了测试数据集）\n    if args.test_dataset:\n        trainer.evaluate_model(args.test_dataset)\n    \n    # 生成样本洞察\n    if args.generate_samples:\n        sample_inputs = [\n            \"Analyze the CO2 patterns in this office building showing elevated levels during lunch breaks.\",\n            \"Explain the relationship between outdoor weather conditions and indoor productivity metrics.\",\n            \"Investigate the correlation between humidity levels and equipment maintenance patterns.\"\n        ]\n        \n        output_dir = Path(trainer.training_args.output_dir)\n        sample_file = output_dir / \"sample_insights.json\"\n        \n        trainer.generate_sample_insights(sample_inputs, str(sample_file))\n    \n    print(\"✅ Training pipeline completed successfully!\")\n\nif __name__ == \"__main__\":\n    main()