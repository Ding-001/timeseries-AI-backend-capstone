#!/usr/bin/env python3
"""
启动TFT Kafka消费者的脚本
"""

import os
import sys
import logging
import signal
import time
from kafka_consumer import TFTPredictionConsumer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('kafka_consumer.log')
    ]
)
logger = logging.getLogger(__name__)

def signal_handler(signum, frame):
    """信号处理器"""
    logger.info(f"收到信号 {signum}，准备停止消费者...")
    sys.exit(0)

def main():
    """主函数"""
    # 注册信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("🚀 启动TFT Kafka消费者服务...")
    
    # Kafka配置 - 使用环境变量
    kafka_servers_env = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:29092')
    kafka_servers = kafka_servers_env.split(',') if ',' in kafka_servers_env else [kafka_servers_env]
    
    # 创建消费者
    consumer = TFTPredictionConsumer(
        kafka_servers=kafka_servers,
        topic=os.getenv('KAFKA_TOPIC', 'tft_prediction_requests')
    )
    
    # 启动消费者（带重试机制）
    max_retries = 5
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            logger.info(f"尝试启动消费者 (第 {retry_count + 1} 次)...")
            consumer.start_consuming()
            break
        except Exception as e:
            retry_count += 1
            logger.error(f"❌ 消费者启动失败: {str(e)}")
            
            if retry_count < max_retries:
                wait_time = min(60, 2 ** retry_count)  # 指数退避，最大60秒
                logger.info(f"⏰ 等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
            else:
                logger.error("❌ 达到最大重试次数，退出程序")
                sys.exit(1)

if __name__ == "__main__":
    main()