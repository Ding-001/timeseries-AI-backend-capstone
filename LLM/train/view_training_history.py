#!/usr/bin/env python3
"""
View training history
"""
import os
import json
from pathlib import Path
from datetime import datetime

def view_training_history():
    """List all training history"""
    runs_dir = Path("./runs")
    
    if not runs_dir.exists():
        print("No training records yet (runs/ directory does not exist)")
        return
    
    # Collect all run records
    runs = []
    for run_dir in sorted(runs_dir.iterdir()):
        if run_dir.is_dir() and run_dir.name.startswith("run_"):
            info_file = run_dir / "run_info.json"
            if info_file.exists():
                with open(info_file) as f:
                    info = json.load(f)
                    
                # Check metrics file
                metrics_file = run_dir / "metrics" / "training_summary.md"
                if metrics_file.exists():
                    with open(metrics_file) as f:
                        metrics_content = f.read()
                        # Extract key metrics
                        if "Final Loss:" in metrics_content:
                            final_loss = metrics_content.split("Final Loss:")[1].split("\n")[0].strip()
                            info["final_loss"] = final_loss
                
                runs.append(info)
    
    if not runs:
        print("No training records found")
        return
    
    # Display training history
    print("Training History")
    print("=" * 80)
    
    for i, run in enumerate(runs, 1):
        print(f"\n{i}. {run['run_name']}")
        print(f"   Time: {run['timestamp']}")
        print(f"   Samples: {run['training_samples']} training, {run['validation_samples']} validation")
        print(f"   Config: {run['epochs']} epochs, batch_size={run['batch_size']}, lr={run['learning_rate']}")
        print(f"   LoRA: r={run['lora_config']['r']}, alpha={run['lora_config']['alpha']}")
        print(f"   Duration: {run['total_time_minutes']:.1f} minutes")
        if 'final_loss' in run:
            print(f"   Final Loss: {run['final_loss']}")
        print(f"   Model Path: {run['final_model_path']}")
    
    # Check latest model link
    latest_link = Path("./latest_model")
    if latest_link.exists() and latest_link.is_symlink():
        target = os.readlink(latest_link)
        print(f"\nLatest model link: latest_model -> {target}")
    
    print("\n" + "=" * 80)
    print(f"Total {len(runs)} training records")

if __name__ == "__main__":
    view_training_history()