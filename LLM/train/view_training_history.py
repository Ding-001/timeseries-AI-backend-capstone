#!/usr/bin/env python3
"""
查看训练历史记录
"""
import os
import json
from pathlib import Path
from datetime import datetime

def view_training_history():
    """列出所有训练历史"""
    runs_dir = Path("./runs")
    
    if not runs_dir.exists():
        print("❌ 还没有训练记录 (runs/ 目录不存在)")
        return
    
    # 收集所有运行记录
    runs = []
    for run_dir in sorted(runs_dir.iterdir()):
        if run_dir.is_dir() and run_dir.name.startswith("run_"):
            info_file = run_dir / "run_info.json"
            if info_file.exists():
                with open(info_file) as f:
                    info = json.load(f)
                    
                # 检查metrics文件
                metrics_file = run_dir / "metrics" / "training_summary.md"
                if metrics_file.exists():
                    with open(metrics_file) as f:
                        metrics_content = f.read()
                        # 提取关键指标
                        if "最终损失:" in metrics_content:
                            final_loss = metrics_content.split("最终损失:")[1].split("\n")[0].strip()
                            info["final_loss"] = final_loss
                
                runs.append(info)
    
    if not runs:
        print("❌ 没有找到训练记录")
        return
    
    # 显示训练历史
    print("📊 训练历史记录")
    print("=" * 80)
    
    for i, run in enumerate(runs, 1):
        print(f"\n{i}. {run['run_name']}")
        print(f"   时间: {run['timestamp']}")
        print(f"   样本: {run['training_samples']} 训练, {run['validation_samples']} 验证")
        print(f"   配置: {run['epochs']} epochs, batch_size={run['batch_size']}, lr={run['learning_rate']}")
        print(f"   LoRA: r={run['lora_config']['r']}, alpha={run['lora_config']['alpha']}")
        print(f"   耗时: {run['total_time_minutes']:.1f} 分钟")
        if 'final_loss' in run:
            print(f"   最终损失: {run['final_loss']}")
        print(f"   模型路径: {run['final_model_path']}")
    
    # 检查最新模型链接
    latest_link = Path("./latest_model")
    if latest_link.exists() and latest_link.is_symlink():
        target = os.readlink(latest_link)
        print(f"\n🔗 最新模型链接: latest_model -> {target}")
    
    print("\n" + "=" * 80)
    print(f"共 {len(runs)} 次训练记录")

if __name__ == "__main__":
    view_training_history()