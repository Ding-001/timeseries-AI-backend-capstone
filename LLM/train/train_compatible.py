#!/usr/bin/env python3
"""
Compatible QLoRA training script for torch 1.12 - Enhanced version
Use compatible APIs for older version packages, integrate training metrics collection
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
    """Training metrics collection callback"""
    def __init__(self, metrics_collector):
        self.metrics_collector = metrics_collector
        
    def on_log(self, args, state, control, logs=None, **kwargs):
        """Collect metrics on each log record"""
        if logs is None:
            return
            
        # Get all possible loss fields
        train_loss = logs.get("loss")  # Training uses "loss" not "train_loss"
        eval_loss = logs.get("eval_loss") 
        lr = logs.get("learning_rate")
        
        # Get GPU memory usage
        gpu_memory = None
        if torch.cuda.is_available():
            gpu_memory = torch.cuda.memory_allocated() / 1024**3
        
        # Record training loss or evaluation loss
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
        
        # Simplified prompt format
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
    print("Starting compatible QLoRA fine-tuning - Enhanced version...")
    
    # Create run directory with timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_name = f"run_{timestamp}"
    run_dir = f"./runs/{run_name}"
    
    # Create directory structure
    os.makedirs(f"{run_dir}/model", exist_ok=True)
    os.makedirs(f"{run_dir}/metrics", exist_ok=True)
    os.makedirs(f"{run_dir}/checkpoints", exist_ok=True)
    
    print(f"This training saved in: {run_dir}")
    
    # Initialize metrics collector, pointing to timestamped directory
    metrics_collector = MetricsCollector(f"{run_dir}/metrics")
    
    # Use local GPT-Neo 1.3B model
    model_name = "./gpt-neo-1.3B"
    output_dir = f"{run_dir}/model"
    
    print(f"Loading model: {model_name}")
    print(f"CUDA available: {torch.cuda.is_available()}")
    
    # GPT-Neo uses standard GPT2 tokenizer, good compatibility
    print("Loading GPT-Neo tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    tokenizer.pad_token = tokenizer.eos_token
    print("Tokenizer loaded successfully")
    
    # Load model - use converted pytorch_model.bin
    print("Loading GPT-Neo model...")
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=torch.float16,
        device_map="auto" if torch.cuda.is_available() else None,
        local_files_only=True  # Only use local files
    )
    print("Model loaded successfully")
    
    # LoRA configuration - adapt to GPT-Neo
    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=64,                    # Moderate rank
        lora_alpha=128,          # Moderate alpha  
        lora_dropout=0.05,
        target_modules=["c_attn", "c_proj"]  # GPT-Neo attention modules
    )
    
    # Apply LoRA
    model = get_peft_model(model, lora_config)
    
    print("Trainable parameters:")
    model.print_trainable_parameters()
    
    # Load dataset
    print("Loading dataset...")
    train_dataset = SimpleDataset("../data/merged_iaq_train.jsonl", tokenizer)
    eval_dataset = SimpleDataset("../data/merged_iaq_val.jsonl", tokenizer)
    
    print(f"Training samples: {len(train_dataset)}")
    print(f"Validation samples: {len(eval_dataset)}")
    
    # Start metrics collection
    metrics_collector.start_training(model, tokenizer, train_dataset, eval_dataset)
    
    # Skip pre-training test to avoid PEFT model device issues
    print("Pre-training test skipped (PEFT model device management issues)")
    base_responses = []
    
    # Training arguments - adapt to GPT-Neo 1.3B memory requirements, increase training epochs
    training_args = TrainingArguments(
        output_dir=f"{run_dir}/checkpoints",  # Save checkpoints to independent directory
        num_train_epochs=3,              # Increase to 3 epochs for better results
        per_device_train_batch_size=2,   # Further reduce to 2 to avoid OOM
        gradient_accumulation_steps=4,   # Increase accumulation compensation
        per_device_eval_batch_size=2,    # Synchronously reduce
        warmup_steps=100,                # Increase warmup steps
        logging_steps=25,                # More frequent logging
        eval_steps=50,                   # Increase evaluation frequency
        save_strategy="steps",           # Change to save by steps, match evaluation strategy
        save_steps=50,                   # Save step interval
        evaluation_strategy="steps",     # Change to evaluate by steps for more data points
        save_total_limit=2,              # Save more checkpoints
        load_best_model_at_end=True,     # Load best model
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        learning_rate=5e-4,
        fp16=torch.cuda.is_available(),  # Use fp16 for older versions
        logging_dir="./logs",
        report_to="none",
        remove_unused_columns=False,
        dataloader_num_workers=0,        # Avoid multiprocessing issues
    )
    
    # Create trainer, add metrics collection callback
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        tokenizer=tokenizer,
        callbacks=[MetricsCallback(metrics_collector)],
    )
    
    # Start training
    print("Starting training...")
    train_start = time.time()
    trainer.train()
    train_time = time.time() - train_start
    
    # Save model
    print(f"Saving model to: {output_dir}")
    trainer.save_model(output_dir)
    tokenizer.save_pretrained(output_dir)
    
    # Create a symbolic link to the latest model (for API service use)
    latest_link = "./latest_model"
    if os.path.islink(latest_link):
        os.unlink(latest_link)
    os.symlink(f"{run_dir}/model", latest_link, target_is_directory=True)
    print(f"Creating symbolic link: latest_model -> {run_dir}/model")
    
    total_time = time.time() - start_time
    print("Training completed!")
    print(f"Training time: {train_time/60:.1f} minutes")
    print(f"Total time: {total_time/60:.1f} minutes")
    
    # Post-training quality test
    print("Post-training model quality test...")
    try:
        finetuned_responses = metrics_collector.test_generation_quality(model, tokenizer)
        # Compare results before and after training
        if base_responses:
            metrics_collector.compare_models(base_responses, finetuned_responses)
    except Exception as e:
        print(f"Post-training test skipped (device issue): {e}")
        finetuned_responses = []
    
    # Finish metrics collection and save
    metrics_collector.finish_training()
    
    # Save training configuration information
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
    print(f"Saving run information to: {run_dir}/run_info.json")
    
    # Quick test - fix type error
    print("\nQuick test:")
    model.eval()
    test_prompt = "Question: What is the CO2 in room K-C27-106?\nAnswer:"
    inputs = tokenizer(test_prompt, return_tensors="pt")
    if torch.cuda.is_available():
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
    
    try:
        # Temporarily switch to float32 to avoid type conflict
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
        print(f"Input: What is the CO2 in room K-C27-106?")
        print(f"Output: {response[len(test_prompt):]}")
        
    except Exception as e:
        print(f"Error during generation: {e}")
        print("Training completed successfully, model saved!")

if __name__ == "__main__":
    train()