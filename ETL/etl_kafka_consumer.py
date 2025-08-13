#!/usr/bin/env python3
"""
ETL Kafka消费者 - 监听ETL触发消息并执行转换
"""
import json
import logging
import sys
import os
from datetime import datetime
from kafka import KafkaConsumer
from kafka.errors import KafkaError

# 添加ETL模块到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from transform.fact_to_wide import FactToWideTransformer

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def process_etl_message(message):
    """处理ETL触发消息"""
    try:
        # 解析消息
        data = json.loads(message.value.decode('utf-8'))
        logger.info(f"Received ETL trigger: {data}")
        
        # 检查任务类型
        if data.get('task') != 'transform_fact_to_wide':
            logger.warning(f"Unknown task type: {data.get('task')}")
            return
        
        # 获取时间范围
        start_time = datetime.fromisoformat(data['start_time'])
        end_time = datetime.fromisoformat(data['end_time'])
        
        logger.info(f"Starting ETL transformation: {start_time} to {end_time}")
        
        # 执行转换
        transformer = FactToWideTransformer()
        result = transformer.transform_batch(start_time, end_time)
        
        logger.info(f"ETL transformation completed: {result}")
        
    except Exception as e:
        logger.error(f"Error processing ETL message: {e}")
        import traceback
        logger.error(traceback.format_exc())

def main():
    """主消费循环"""
    logger.info("Starting ETL Kafka consumer...")
    
    # 创建Kafka消费者
    consumer = KafkaConsumer(
        'etl_triggers',
        bootstrap_servers=['kafka:29092'],
        auto_offset_reset='latest',
        enable_auto_commit=True,
        group_id='etl_consumer_group',
        value_deserializer=lambda m: m
    )
    
    logger.info("Connected to Kafka, listening for ETL triggers on topic 'etl_triggers'...")
    
    try:
        # 消费消息
        for message in consumer:
            logger.info(f"Received message from partition {message.partition} at offset {message.offset}")
            process_etl_message(message)
            
    except KeyboardInterrupt:
        logger.info("Shutting down ETL consumer...")
    except Exception as e:
        logger.error(f"Consumer error: {e}")
    finally:
        consumer.close()
        logger.info("ETL consumer closed")

if __name__ == "__main__":
    main()