#!/usr/bin/env python3
"""
测试TFT Kafka集成
"""

import json
import logging
from datetime import datetime, timedelta
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_kafka_connection():
    """测试Kafka连接"""
    try:
        # 测试生产者
        producer = KafkaProducer(
            bootstrap_servers=['localhost:9092'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            timeout_ms=5000
        )
        
        # 测试消费者
        consumer = KafkaConsumer(
            'tft_prediction_requests',
            bootstrap_servers=['localhost:9092'],
            auto_offset_reset='latest',
            consumer_timeout_ms=1000
        )
        
        logger.info("Kafka connection test successful")
        producer.close()
        consumer.close()
        return True
        
    except Exception as e:
        logger.error(f"Kafka connection test failed: {str(e)}")
        return False

def send_test_prediction_request():
    """发送测试预测请求"""
    try:
        producer = KafkaProducer(
            bootstrap_servers=['localhost:9092'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            timeout_ms=10000
        )
        
        test_request = {
            "timestamp": datetime.now().isoformat(),
            "request_type": "tft_prediction",
            "trigger_source": "test_script",
            "data_range": {
                "start": datetime.now().isoformat(),
                "end": (datetime.now() + timedelta(days=30)).isoformat()
            },
            "test": True
        }
        
        future = producer.send('tft_prediction_requests', test_request)
        producer.flush(timeout=10)
        
        logger.info("Test prediction request sent")
        producer.close()
        return True
        
    except Exception as e:
        logger.error(f"Failed to send test request: {str(e)}")
        return False

def main():
    """主函数"""
    logger.info("🧪 开始TFT Kafka集成测试...")
    
    # 测试连接
    if not test_kafka_connection():
        logger.error("Kafka connection failed, please check Kafka service status")
        return
    
    # 发送测试请求
    if send_test_prediction_request():
        logger.info("Test completed! Please check TFT consumer logs for processing results")
    else:
        logger.error("Test failed")

if __name__ == "__main__":
    main()