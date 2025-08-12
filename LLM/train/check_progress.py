#!/usr/bin/env python3
"""
Check training progress
"""
import os
import time
import json
from pathlib import Path

def check_training_progress():
    """Check latest training progress"""
    
    # Check if training is in progress
    if os.path.exists("train.pid"):
        with open("train.pid") as f:
            pid = f.read().strip()
        
        # Check if process is still running
        import subprocess
        try:
            subprocess.check_output(["ps", "-p", pid])
            print(f"Training process {pid} is running")
        except subprocess.CalledProcessError:
            print(f"Training process {pid} has ended")
            os.remove("train.pid")
    else:
        print("No training process running")
    
    # Find latest training directory
    runs_dir = Path("./runs")
    if not runs_dir.exists():
        print("No training records yet")
        return
    
    # Find latest run
    latest_run = None
    latest_time = 0
    
    for run_dir in runs_dir.iterdir():
        if run_dir.is_dir() and run_dir.name.startswith("run_"):
            # Extract timestamp from directory name
            timestamp_str = run_dir.name.replace("run_", "")
            try:
                timestamp = time.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                timestamp_float = time.mktime(timestamp)
                if timestamp_float > latest_time:
                    latest_time = timestamp_float
                    latest_run = run_dir
            except ValueError:
                continue
    
    if not latest_run:
        print("No valid training records found")
        return
    
    print(f"Latest training: {latest_run.name}")
    
    # Check checkpoints
    checkpoints_dir = latest_run / "checkpoints"
    if checkpoints_dir.exists():
        checkpoints = sorted([d for d in checkpoints_dir.iterdir() 
                            if d.is_dir() and d.name.startswith("checkpoint-")])
        if checkpoints:
            latest_checkpoint = checkpoints[-1]
            print(f"Latest checkpoint: {latest_checkpoint.name}")
            
            # Read trainer state
            trainer_state_file = latest_checkpoint / "trainer_state.json"
            if trainer_state_file.exists():
                with open(trainer_state_file) as f:
                    state = json.load(f)
                
                current_step = state.get("global_step", 0)
                max_steps = state.get("max_steps", 552)
                epoch = state.get("epoch", 0)
                
                progress_pct = (current_step / max_steps) * 100 if max_steps > 0 else 0
                
                print(f"Training progress:")
                print(f"   Steps: {current_step}/{max_steps} ({progress_pct:.1f}%)")
                print(f"   Epochs: {epoch:.2f}/3")
                
                # Show recent loss
                if "log_history" in state and state["log_history"]:
                    recent_logs = state["log_history"][-3:]  # Last 3 records
                    print("Recent losses:")
                    for log in recent_logs:
                        step = log.get("step", "?")
                        loss = log.get("loss", log.get("eval_loss"))
                        if loss:
                            loss_type = "Training" if "loss" in log else "Validation"
                            print(f"   Step {step}: {loss_type} loss = {loss:.4f}")
    
    # Check metrics
    metrics_dir = latest_run / "metrics"
    if metrics_dir.exists():
        summary_file = metrics_dir / "training_summary.md"
        if summary_file.exists():
            print("Training completed, check training_summary.md")
        else:
            print("Training in progress, waiting for completion to generate final report...")
    
    # Check background log (if exists)
    if os.path.exists("train_background.log"):
        print("\nBackground log last few lines:")
        os.system("tail -5 train_background.log")

if __name__ == "__main__":
    check_training_progress()