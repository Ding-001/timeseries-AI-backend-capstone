#!/usr/bin/env python3
"""
检查训练进度
"""
import os
import time
import json
from pathlib import Path

def check_training_progress():
    """检查最新训练进度"""
    
    # 检查是否有训练在进行
    if os.path.exists("train.pid"):
        with open("train.pid") as f:
            pid = f.read().strip()
        
        # 检查进程是否还在运行
        import subprocess
        try:
            subprocess.check_output(["ps", "-p", pid])
            print(f"✅ 训练进程 {pid} 正在运行")
        except subprocess.CalledProcessError:
            print(f"❌ 训练进程 {pid} 已结束")
            os.remove("train.pid")
    else:
        print("📋 没有运行中的训练进程")
    
    # 查找最新的训练目录
    runs_dir = Path("./runs")
    if not runs_dir.exists():
        print("❌ 还没有训练记录")
        return
    
    # 找到最新的运行
    latest_run = None
    latest_time = 0
    
    for run_dir in runs_dir.iterdir():
        if run_dir.is_dir() and run_dir.name.startswith("run_"):
            # 从目录名提取时间戳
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
        print("❌ 没有找到有效的训练记录")
        return
    
    print(f"📁 最新训练: {latest_run.name}")
    
    # 检查checkpoints
    checkpoints_dir = latest_run / "checkpoints"
    if checkpoints_dir.exists():
        checkpoints = sorted([d for d in checkpoints_dir.iterdir() 
                            if d.is_dir() and d.name.startswith("checkpoint-")])
        if checkpoints:
            latest_checkpoint = checkpoints[-1]
            print(f"📊 最新checkpoint: {latest_checkpoint.name}")
            
            # 读取trainer state
            trainer_state_file = latest_checkpoint / "trainer_state.json"
            if trainer_state_file.exists():
                with open(trainer_state_file) as f:
                    state = json.load(f)
                
                current_step = state.get("global_step", 0)
                max_steps = state.get("max_steps", 552)
                epoch = state.get("epoch", 0)
                
                progress_pct = (current_step / max_steps) * 100 if max_steps > 0 else 0
                
                print(f"📈 训练进度:")
                print(f"   步数: {current_step}/{max_steps} ({progress_pct:.1f}%)")
                print(f"   轮数: {epoch:.2f}/3")
                
                # 显示最近的loss
                if "log_history" in state and state["log_history"]:
                    recent_logs = state["log_history"][-3:]  # 最近3条记录
                    print("📉 最近损失:")
                    for log in recent_logs:
                        step = log.get("step", "?")
                        loss = log.get("loss", log.get("eval_loss"))
                        if loss:
                            loss_type = "训练" if "loss" in log else "验证"
                            print(f"   Step {step}: {loss_type}损失 = {loss:.4f}")
    
    # 检查metrics
    metrics_dir = latest_run / "metrics"
    if metrics_dir.exists():
        summary_file = metrics_dir / "training_summary.md"
        if summary_file.exists():
            print("📄 训练已完成，检查 training_summary.md")
        else:
            print("⏳ 训练中，等待完成生成最终报告...")
    
    # 检查后台日志（如果存在）
    if os.path.exists("train_background.log"):
        print("\n📋 后台日志最后几行:")
        os.system("tail -5 train_background.log")

if __name__ == "__main__":
    check_training_progress()