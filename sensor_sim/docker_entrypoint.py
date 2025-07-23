#!/usr/bin/env python3
"""
Docker容器启动脚本 - 处理环境变量并启动传感器模拟器
"""

import os
import yaml
import sys
from pathlib import Path

def update_config_with_env():
    """使用环境变量更新配置文件"""
    config_path = Path("config.yaml")
    
    # 读取配置文件
    with open(config_path, 'r') as f:
        config_content = f.read()
    
    # 替换环境变量
    kafka_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
    kafka_topic = os.getenv('KAFKA_TOPIC', 'iaq_stream')
    
    # 简单的字符串替换
    config_content = config_content.replace(
        '${KAFKA_BOOTSTRAP_SERVERS:-localhost:9092}', 
        kafka_servers
    )
    config_content = config_content.replace(
        '${KAFKA_TOPIC:-iaq_stream}', 
        kafka_topic
    )
    
    # 写回配置文件
    with open(config_path, 'w') as f:
        f.write(config_content)
    
    print(f"Updated config: Kafka={kafka_servers}, Topic={kafka_topic}")

def main():
    """主函数"""
    print("Starting IAQ Sensor Simulator in Docker...")
    
    # 更新配置
    update_config_with_env()
    
    # 等待Kafka可用
    import time
    print("Waiting for Kafka to be ready...")
    time.sleep(10)
    
    # 启动传感器模拟器
    print("Launching sensor simulator...")
    
    # 直接导入并运行main函数，避免模块导入问题
    try:
        from main import main as sensor_main
        sensor_main()
    except ImportError as e:
        print(f"Import error: {e}")
        # 降级到系统调用
        os.system("python main.py")

if __name__ == "__main__":
    main()