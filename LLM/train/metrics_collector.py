#!/usr/bin/env python3
"""
Training Metrics Collector
Used to collect and save various metrics during model training, for PPT presentation use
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
        """Record initial information when training starts"""
        self.start_time = time.time()
        
        # Basic information
        self.metrics["training_info"] = {
            "start_time": datetime.now().isoformat(),
            "model_name": "GPT-Neo 1.3B + QLoRA",
            "training_samples": len(train_dataset),
            "validation_samples": len(eval_dataset),
            "device": str(next(model.parameters()).device)
        }
        
        # Model parameter statistics
        total_params = sum(p.numel() for p in model.parameters())
        trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
        
        self.metrics["technical_specs"] = {
            "total_parameters": total_params,
            "trainable_parameters": trainable_params,
            "trainable_percentage": round(trainable_params / total_params * 100, 2),
            "model_size_mb": round(total_params * 4 / 1024 / 1024, 2)  # Assume float32
        }
        
        # GPU information
        if torch.cuda.is_available():
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
            self.metrics["technical_specs"]["gpu_memory_gb"] = round(gpu_memory, 2)
        
        print(f"Metrics collector started, output directory: {self.output_dir}")
        
    def log_epoch_metrics(self, epoch, train_loss, eval_loss=None, lr=None, gpu_memory_used=None, step=None):
        """Record metrics for each epoch"""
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
        print(f"Step {step if step else 'N/A'}, Epoch {epoch:.2f}: Loss={train_loss_str}, Eval={eval_str}")
        
    def test_generation_quality(self, model, tokenizer, test_questions=None):
        """Test generation quality"""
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
            
            # Format input
            prompt = f"Question: {question}\nAnswer:"
            inputs = tokenizer(prompt, return_tensors="pt")
            if hasattr(model, 'device'):
                inputs = {k: v.to(model.device) for k, v in inputs.items()}
            elif torch.cuda.is_available():
                inputs = {k: v.cuda() for k, v in inputs.items()}
            
            # Generate answer
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=100,
                    temperature=0.7,
                    do_sample=True,
                    pad_token_id=tokenizer.eos_token_id
                )
            
            # Decode answer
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
        """Compare answer quality between base model and fine-tuned model"""
        comparison = []
        
        for base, finetuned in zip(base_responses, finetuned_responses):
            comparison.append({
                "question": base["question"],
                "base_model_response": base["response"],
                "finetuned_model_response": finetuned["response"],
                "base_tokens_per_second": base["tokens_per_second"],
                "finetuned_tokens_per_second": finetuned["tokens_per_second"],
                "improvement": "More professional IAQ answers" if "CO2" in finetuned["response"] or "temperature" in finetuned["response"].lower() else "Similar answers"
            })
        
        self.metrics["model_comparison"] = {
            "test_cases": len(comparison),
            "average_base_speed": round(np.mean([c["base_tokens_per_second"] for c in comparison]), 2),
            "average_finetuned_speed": round(np.mean([c["finetuned_tokens_per_second"] for c in comparison]), 2),
            "detailed_comparison": comparison
        }
        
    def finish_training(self):
        """Save all metrics when training ends"""
        if self.start_time:
            total_time = time.time() - self.start_time
            self.metrics["training_info"]["total_training_time_minutes"] = round(total_time / 60, 2)
            self.metrics["training_info"]["end_time"] = datetime.now().isoformat()
        
        # Save JSON format (detailed data)
        json_file = self.output_dir / "training_metrics.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.metrics, f, indent=2, ensure_ascii=False)
        
        # Save CSV format (training history)
        if self.metrics["training_history"]:
            csv_file = self.output_dir / "training_history.csv"
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                # Collect all possible fields
                all_fieldnames = set()
                for record in self.metrics["training_history"]:
                    all_fieldnames.update(record.keys())
                
                fieldnames = sorted(all_fieldnames)  # Ensure consistent field order
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.metrics["training_history"])
        
        # Generate training curve plots
        self.plot_training_curves()
        
        # Generate summary report
        self.generate_summary_report()
        
        print(f"Training metrics saved to: {self.output_dir}")
        
    def plot_training_curves(self):
        """Generate training curve plots"""
        if not self.metrics["training_history"]:
            return
        
        history = self.metrics["training_history"]
        epochs = [h["epoch"] for h in history]
        train_losses = [h["train_loss"] for h in history]
        
        plt.figure(figsize=(12, 4))
        
        # Training loss curve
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
        
        # Perplexity curve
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
        """Generate summary report (for PPT)"""
        report_lines = []
        
        report_lines.append("# IAQ LLM Training Report")
        report_lines.append(f"Training Time: {self.metrics['training_info'].get('start_time', 'Unknown')}")
        report_lines.append("")
        
        # Technical Specifications
        specs = self.metrics["technical_specs"]
        report_lines.append("## Technical Specifications")
        report_lines.append(f"- Total Parameters: {specs.get('total_parameters', 0):,}")
        report_lines.append(f"- Trainable Parameters: {specs.get('trainable_parameters', 0):,} ({specs.get('trainable_percentage', 0)}%)")
        report_lines.append(f"- Training Data Size: {self.metrics['training_info'].get('training_samples', 0)} samples")
        report_lines.append("")
        
        # Training Results
        if self.metrics["training_history"]:
            first_epoch = self.metrics["training_history"][0]
            last_epoch = self.metrics["training_history"][-1]
            
            report_lines.append("## Training Effectiveness")
            report_lines.append(f"- Initial Loss: {first_epoch['train_loss']:.4f}")
            report_lines.append(f"- Final Loss: {last_epoch['train_loss']:.4f}")
            report_lines.append(f"- Loss Reduction: {((first_epoch['train_loss'] - last_epoch['train_loss']) / first_epoch['train_loss'] * 100):.1f}%")
            
            if "perplexity" in last_epoch:
                report_lines.append(f"- Final Perplexity: {last_epoch['perplexity']:.2f}")
            
        report_lines.append(f"- Total Training Time: {self.metrics['training_info'].get('total_training_time_minutes', 0):.1f} minutes")
        
        # Save report
        report_file = self.output_dir / "training_summary.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))