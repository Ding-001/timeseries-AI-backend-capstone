#!/usr/bin/env python3
"""
简单的DAG语法验证脚本，不依赖Airflow运行时环境
"""

import ast
import sys
import os
from pathlib import Path

def validate_python_syntax(file_path):
    """验证Python文件的语法"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            source = f.read()
        
        # 编译检查语法
        ast.parse(source)
        return True, None
    except SyntaxError as e:
        return False, f"语法错误: {e}"
    except Exception as e:
        return False, f"其他错误: {e}"

def main():
    """主函数"""
    # DAG文件路径
    dag_dir = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags")
    
    # 要验证的DAG文件
    dag_files = [
        "tft_prediction_dag.py",
        "tft_training_dag.py", 
        "tft_model_lifecycle_dag.py",
        "tft_shadow_deployment_dag.py",
        "tft_maintenance_dag.py"
    ]
    
    print("开始验证DAG文件语法...")
    print("=" * 50)
    
    all_valid = True
    
    for dag_file in dag_files:
        file_path = dag_dir / dag_file
        if file_path.exists():
            valid, error = validate_python_syntax(file_path)
            status = "✅ 通过" if valid else "❌ 失败"
            print(f"{dag_file}: {status}")
            if error:
                print(f"  错误详情: {error}")
                all_valid = False
        else:
            print(f"{dag_file}: ⚠️ 文件不存在")
            all_valid = False
    
    print("=" * 50)
    if all_valid:
        print("🎉 所有DAG文件语法验证通过!")
        return 0
    else:
        print("❌ 存在语法错误或缺失文件")
        return 1

if __name__ == "__main__":
    sys.exit(main())