#!/usr/bin/env python3
"""
修复DAG文件中Variable.get()在顶层调用的问题
将Variable.get()替换为os.environ.get()，避免Airflow初始化问题
"""

import os
import re
from pathlib import Path

def fix_dag_variable_issues():
    """修复DAG文件中的Variable.get()问题"""
    
    # DAG文件路径
    dag_dir = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags")
    
    # 需要修复的DAG文件
    dag_files = [
        "tft_model_lifecycle_dag.py",
        "tft_prediction_dag.py", 
        "tft_shadow_deployment_dag.py"
    ]
    
    print("Starting to fix Variable.get() issues in DAG files...")
    print("=" * 50)
    
    for dag_file in dag_files:
        file_path = dag_dir / dag_file
        if not file_path.exists():
            print(f"File does not exist: {dag_file}")
            continue
            
        print(f"\n处理文件: {dag_file}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 备份原文件
        backup_path = file_path.with_suffix('.py.backup')
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  Created backup: {backup_path.name}")
        
        # 修复方案1: 对于tft_model_lifecycle_dag.py，移除重复的导入和定义
        if dag_file == "tft_model_lifecycle_dag.py":
            # 移除第一个Variable.get()调用
            content = re.sub(
                r'# 添加项目路径\nTFT_PROJECT_PATH = Variable\.get\("TFT_PROJECT_PATH".*?\)\n',
                '',
                content,
                count=1
            )
            print("  Removed duplicate Variable.get() calls")
        
        # 修复方案2: 对于其他文件，替换Variable.get()为os.environ.get()
        else:
            # 替换Variable.get()为os.environ.get()
            pattern = r'TFT_PROJECT_PATH = Variable\.get\("TFT_PROJECT_PATH", default_var="([^"]+)"\)'
            replacement = r'TFT_PROJECT_PATH = os.environ.get("TFT_PROJECT_PATH", "\1")'
            
            new_content = re.sub(pattern, replacement, content)
            
            if new_content != content:
                content = new_content
                print("  ✅ 替换Variable.get()为os.environ.get()")
            else:
                print("  ℹ️ 未找到需要替换的Variable.get()")
        
        # 写回修复后的内容
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✅ 保存修复后的文件")
    
    print("\n" + "=" * 50)
    print("修复完成！")
    
    # 提供设置环境变量的建议
    print("\n建议在Airflow环境中设置环境变量:")
    print("export TFT_PROJECT_PATH=/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast")
    
    return True

if __name__ == "__main__":
    fix_dag_variable_issues()