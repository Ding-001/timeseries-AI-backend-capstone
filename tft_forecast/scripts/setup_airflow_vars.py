#!/usr/bin/env python3
"""
设置Airflow环境变量的脚本
由于Airflow Web UI不可用，创建设置说明
"""

import json
from pathlib import Path

def generate_airflow_variables():
    """生成需要设置的Airflow变量"""
    
    variables = {
        # 项目路径配置
        "TFT_PROJECT_PATH": "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast",
        
        # 数据库配置
        "DB_HOST": "localhost",
        "DB_PORT": "5433",
        "DB_NAME": "app", 
        "DB_USER": "postgres",
        "DB_PASSWORD": "changethis",
        
        # 模型配置
        "MIN_QUALITY_SCORE": "70.0",
        "MODEL_PERFORMANCE_THRESHOLD": "20.0",
        
        # 训练配置
        "TRAINING_EPOCHS": "50",
        "TRAINING_BATCH_SIZE": "64",
        
        # 部署配置
        "SHADOW_DEPLOYMENT_DURATION_HOURS": "72",
        "AUTO_PROMOTION_THRESHOLD": "15.0",
        
        # 通知配置
        "ADMIN_EMAIL": "admin@yourcompany.com",
        "ALERT_EMAIL": "alerts@yourcompany.com",
        
        # 系统配置
        "MAX_CPU_USAGE": "90",
        "MAX_MEMORY_USAGE": "95",
        "MAX_DISK_USAGE": "95"
    }
    
    return variables

def generate_setup_commands():
    """生成设置命令"""
    variables = generate_airflow_variables()
    
    commands = []
    for key, value in variables.items():
        # 使用airflow variables set命令
        commands.append(f'airflow variables set {key} "{value}"')
    
    return commands

def main():
    """主函数"""
    print("TFT Airflow环境变量设置指南")
    print("=" * 50)
    
    variables = generate_airflow_variables()
    commands = generate_setup_commands()
    
    # 保存变量到JSON文件（正确的Airflow目录）
    airflow_dir = Path("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow")
    vars_file = airflow_dir / "airflow_variables.json"
    with open(vars_file, 'w', encoding='utf-8') as f:
        json.dump(variables, f, indent=2, ensure_ascii=False)
    
    print(f"Variable configuration saved to: {vars_file}")
    
    # Save commands to shell script
    script_file = airflow_dir / "setup_airflow_vars.sh"
    with open(script_file, 'w', encoding='utf-8') as f:
        f.write("#!/bin/bash\n")
        f.write("# TFT Airflow variable setup script\n")
        f.write("# Execute this script inside Airflow container\n\n")
        for cmd in commands:
            f.write(f"{cmd}\n")
        f.write("\necho 'All Airflow variables setup completed!'\n")
    
    print(f"Setup script saved to: {script_file}")
    
    print("\nAirflow variables list:")
    print("-" * 30)
    for key, value in variables.items():
        print(f"{key}: {value}")
    
    print("\nSetup methods:")
    print("1. Method 1: Execute script inside Airflow container")
    print(f"   docker exec -it airflow_airflow-scheduler_1 bash {script_file}")
    
    print("\n2. Method 2: Manual setup (if Web UI is available)")
    print("   Visit http://localhost:8081/variable/list")
    print("   Add the above variables one by one")
    
    print("\n3. Method 3: Use airflow variables import")
    print(f"   airflow variables import {vars_file}")
    
    return 0

if __name__ == "__main__":
    exit(main())