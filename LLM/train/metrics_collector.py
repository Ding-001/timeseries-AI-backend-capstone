#!/usr/bin/env python3
"""
训练指标收集器
用于收集和保存模型训练的各种指标，供PPT展示使用
"""
import json
import time
import csv
import torch
import psutil
import subprocess
from datetime import datetime
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

class MetricsCollector:
    def __init__(self, output_dir="./metrics"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.metrics = {
            "training_info": {},
            "training_history": [],
            "model_comparison": {},
            "technical_specs": {},
            "generation_examples": []
        }
        self.start_time = None
        
    def start_training(self, model, tokenizer, train_dataset, eval_dataset):
        """开始训练时记录初始信息"""
        self.start_time = time.time()
        
        # 基本信息
        self.metrics["training_info"] = {
            "start_time": datetime.now().isoformat(),
            "model_name": "GPT-Neo 1.3B + QLoRA",
            "training_samples": len(train_dataset),
            "validation_samples": len(eval_dataset),
            "device": str(next(model.parameters()).device)
        }
        
        # 模型参数统计
        total_params = sum(p.numel() for p in model.parameters())
        trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
        
        self.metrics["technical_specs"] = {
            "total_parameters": total_params,
            "trainable_parameters": trainable_params,
            "trainable_percentage": round(trainable_params / total_params * 100, 2),
            "model_size_mb": round(total_params * 4 / 1024 / 1024, 2)  # 假设float32
        }
        
        # GPU信息
        if torch.cuda.is_available():
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
            self.metrics["technical_specs"]["gpu_memory_gb"] = round(gpu_memory, 2)
        
        print(f"📊 指标收集器已启动，输出目录: {self.output_dir}")
        
    def log_epoch_metrics(self, epoch, train_loss, eval_loss=None, lr=None, gpu_memory_used=None, step=None):
        """记录每个epoch的指标"""
        epoch_metrics = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4) if train_loss is not None else 0.0,
            "timestamp": time.time() - self.start_time if self.start_time else 0
        }
        
        if step is not None:
            epoch_metrics["step"] = step
        
        if eval_loss is not None:
            epoch_metrics["eval_loss"] = round(eval_loss, 4)
            epoch_metrics["perplexity"] = round(torch.exp(torch.tensor(eval_loss)).item(), 2)
        
        if lr is not None:
            epoch_metrics["learning_rate"] = lr
            
        if gpu_memory_used is not None:
            epoch_metrics["gpu_memory_used_gb"] = round(gpu_memory_used, 2)
        
        self.metrics["training_history"].append(epoch_metrics)
        eval_str = f"{eval_loss:.4f}" if eval_loss is not None else "N/A"
        train_loss_str = f"{train_loss:.4f}" if train_loss is not None else "0.0000"
        print(f"📈 Step {step if step else 'N/A'}, Epoch {epoch:.2f}: Loss={train_loss_str}, Eval={eval_str}")
        
    def test_generation_quality(self, model, tokenizer, test_questions=None):
        """测试生成质量"""
        if test_questions is None:
            test_questions = [
                "What is the CO2 level in room K-C27-106?",
                "What is the average temperature in room K-C27-107?",
                "Is room K-C27-108 comfortable?",
                "What factors affect indoor air quality?"
            ]
        
        model.eval()
        generation_results = []
        
        for question in test_questions:
            start_time = time.time()
            
            # 格式化输入
            prompt = f"Question: {question}\nAnswer:"
            inputs = tokenizer(prompt, return_tensors="pt")
            if hasattr(model, 'device'):
                inputs = {k: v.to(model.device) for k, v in inputs.items()}
            elif torch.cuda.is_available():
                inputs = {k: v.cuda() for k, v in inputs.items()}
            
            # 生成回答
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=100,
                    temperature=0.7,
                    do_sample=True,
                    pad_token_id=tokenizer.eos_token_id
                )
            
            # 解码回答
            response = tokenizer.decode(outputs[0][len(inputs.input_ids[0]):], skip_special_tokens=True)
            generation_time = time.time() - start_time
            tokens_generated = len(outputs[0]) - len(inputs.input_ids[0])
            
            generation_results.append({
                "question": question,
                "response": response.strip(),
                "generation_time_seconds": round(generation_time, 3),
                "tokens_per_second": round(tokens_generated / generation_time, 2)
            })
        
        return generation_results
        
    def compare_models(self, base_responses, finetuned_responses):
        """比较基础模型和微调后模型的回答质量"""
        comparison = []
        
        for base, finetuned in zip(base_responses, finetuned_responses):
            comparison.append({
                "question": base["question"],
                "base_model_response": base["response"],
                "finetuned_model_response": finetuned["response"],
                "base_tokens_per_second": base["tokens_per_second"],
                "finetuned_tokens_per_second": finetuned["tokens_per_second"],
                "improvement": "更专业的IAQ回答" if "CO2" in finetuned["response"] or "temperature" in finetuned["response"].lower() else "回答相似"
            })
        
        self.metrics["model_comparison"] = {
            "test_cases": len(comparison),
            "average_base_speed": round(np.mean([c["base_tokens_per_second"] for c in comparison]), 2),
            "average_finetuned_speed": round(np.mean([c["finetuned_tokens_per_second"] for c in comparison]), 2),
            "detailed_comparison": comparison
        }
        
    def finish_training(self):
        """训练结束时保存所有指标"""
        if self.start_time:
            total_time = time.time() - self.start_time
            self.metrics["training_info"]["total_training_time_minutes"] = round(total_time / 60, 2)
            self.metrics["training_info"]["end_time"] = datetime.now().isoformat()
        
        # 保存JSON格式（详细数据）
        json_file = self.output_dir / "training_metrics.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.metrics, f, indent=2, ensure_ascii=False)
        
        # 保存CSV格式（训练历史）
        if self.metrics["training_history"]:
            csv_file = self.output_dir / "training_history.csv"
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                # 收集所有可能的字段
                all_fieldnames = set()
                for record in self.metrics["training_history"]:
                    all_fieldnames.update(record.keys())
                
                fieldnames = sorted(all_fieldnames)  # 确保字段顺序一致
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.metrics["training_history"])
        
        # 生成训练曲线图
        self.plot_training_curves()
        
        # 生成简要报告
        self.generate_summary_report()
        
        print(f"📊 训练指标已保存到: {self.output_dir}")
        
    def plot_training_curves(self):
        """生成训练曲线图"""
        if not self.metrics["training_history"]:
            return
        
        history = self.metrics["training_history"]
        epochs = [h["epoch"] for h in history]
        train_losses = [h["train_loss"] for h in history]
        
        plt.figure(figsize=(12, 4))
        
        # 训练损失曲线
        plt.subplot(1, 2, 1)
        plt.plot(epochs, train_losses, 'b-', label='Training Loss')
        if "eval_loss" in history[0]:
            eval_losses = [h["eval_loss"] for h in history]
            plt.plot(epochs, eval_losses, 'r-', label='Validation Loss')
        plt.xlabel('Epoch')
        plt.ylabel('Loss')
        plt.title('Training Progress')
        plt.legend()
        plt.grid(True)
        
        # 困惑度曲线
        plt.subplot(1, 2, 2)
        if "perplexity" in history[0]:
            perplexities = [h.get("perplexity", 0) for h in history]
            plt.plot(epochs, perplexities, 'g-', label='Perplexity')
            plt.xlabel('Epoch')
            plt.ylabel('Perplexity')
            plt.title('Model Perplexity')
            plt.legend()
            plt.grid(True)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / "training_curves.png", dpi=300, bbox_inches='tight')
        plt.close()
        
    def generate_summary_report(self):
        """生成简要报告（用于PPT）"""
        report_lines = []
        
        report_lines.append("# IAQ LLM 训练报告")
        report_lines.append(f"训练时间: {self.metrics['training_info'].get('start_time', 'Unknown')}")
        report_lines.append("")
        
        # 技术规格
        specs = self.metrics["technical_specs"]
        report_lines.append("## 技术指标")
        report_lines.append(f"- 模型参数总量: {specs.get('total_parameters', 0):,}")
        report_lines.append(f"- 可训练参数: {specs.get('trainable_parameters', 0):,} ({specs.get('trainable_percentage', 0)}%)")
        report_lines.append(f"- 训练数据量: {self.metrics['training_info'].get('training_samples', 0)} 样本")
        report_lines.append("")
        
        # 训练结果
        if self.metrics["training_history"]:
            first_epoch = self.metrics["training_history"][0]
            last_epoch = self.metrics["training_history"][-1]
            
            report_lines.append("## 训练效果")
            report_lines.append(f"- 初始损失: {first_epoch['train_loss']:.4f}")
            report_lines.append(f"- 最终损失: {last_epoch['train_loss']:.4f}")
            report_lines.append(f"- 损失降低: {((first_epoch['train_loss'] - last_epoch['train_loss']) / first_epoch['train_loss'] * 100):.1f}%")
            
            if "perplexity" in last_epoch:
                report_lines.append(f"- 最终困惑度: {last_epoch['perplexity']:.2f}")
            
        report_lines.append(f"- 总训练时间: {self.metrics['training_info'].get('total_training_time_minutes', 0):.1f} 分钟")
        
        # 保存报告
        report_file = self.output_dir / "training_summary.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))