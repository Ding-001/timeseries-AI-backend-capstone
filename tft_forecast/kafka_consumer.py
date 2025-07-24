#!/usr/bin/env python3
"""
TFT预测Kafka消费者
接收来自后端的预测请求并执行TFT预测
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any
from kafka import KafkaConsumer
from kafka.errors import KafkaError

# 添加项目路径
sys.path.append(os.path.dirname(__file__))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TFTPredictionConsumer:
    """TFT预测Kafka消费者"""
    
    def __init__(self, kafka_servers=['localhost:9092'], topic='tft_prediction_requests'):
        """
        初始化Kafka消费者
        
        Args:
            kafka_servers: Kafka服务器地址列表
            topic: 监听的topic名称
        """
        self.kafka_servers = kafka_servers
        self.topic = topic
        self.consumer = None
        
        logger.info(f"初始化TFT预测消费者")
        logger.info(f"Kafka服务器: {kafka_servers}")
        logger.info(f"监听Topic: {topic}")
    
    def connect(self):
        """连接到Kafka"""
        try:
            self.consumer = KafkaConsumer(
                self.topic,
                bootstrap_servers=self.kafka_servers,
                auto_offset_reset='latest',
                enable_auto_commit=True,
                group_id='tft_prediction_group',
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                consumer_timeout_ms=1000  # 1秒超时
            )
            logger.info("✅ Kafka消费者连接成功")
            return True
        except Exception as e:
            logger.error(f"❌ Kafka消费者连接失败: {str(e)}")
            return False
    
    def process_prediction_request(self, message: Dict[str, Any]) -> bool:
        """
        处理预测请求消息
        
        Args:
            message: 预测请求消息
            
        Returns:
            bool: 处理是否成功
        """
        try:
            logger.info(f"📨 收到预测请求: {message.get('timestamp', 'unknown')}")
            
            # 验证消息格式
            required_fields = ['request_type', 'trigger_source']
            for field in required_fields:
                if field not in message:
                    logger.error(f"❌ 消息缺少必需字段: {field}")
                    return False
            
            if message.get('request_type') != 'tft_prediction':
                logger.warning(f"⚠️ 未知请求类型: {message.get('request_type')}")
                return False
            
            # 执行TFT预测
            logger.info("🔮 开始执行TFT预测...")
            prediction_result = self.execute_tft_prediction(message)
            
            if prediction_result['status'] == 'success':
                logger.info(f"✅ TFT预测完成: {prediction_result.get('predictions_generated', 0)} 条预测")
                return True
            else:
                logger.error(f"❌ TFT预测失败: {prediction_result.get('message', 'Unknown error')}")
                return False
                
        except Exception as e:
            logger.error(f"❌ 处理预测请求异常: {str(e)}")
            import traceback
            logger.error(f"详细错误: {traceback.format_exc()}")
            return False
    
    def execute_tft_prediction(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行TFT预测
        
        Args:
            request: 预测请求
            
        Returns:
            Dict: 预测结果
        """
        try:
            # 方法1: 调用prediction pipeline
            try:
                from prediction.prediction_pipeline import PredictionPipeline
                
                pipeline = PredictionPipeline()
                result = pipeline.run_full_prediction()
                
                if result and result.get('status') == 'success':
                    return {
                        'status': 'success',
                        'message': 'TFT prediction completed via pipeline',
                        'predictions_generated': result.get('prediction_count', 0),
                        'method': 'prediction_pipeline'
                    }
            except ImportError as e:
                logger.warning(f"⚠️ 预测管道模块未找到: {e}")
            except Exception as e:
                logger.warning(f"⚠️ 预测管道调用失败: {e}")
            
            # 方法2: 调用简单测试脚本
            try:
                import subprocess
                
                script_path = os.path.join(os.path.dirname(__file__), 'simple_prediction_test.py')
                logger.info(f"执行预测脚本: {script_path}")
                
                result = subprocess.run(
                    [sys.executable, script_path],
                    cwd=os.path.dirname(__file__),
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if result.returncode == 0:
                    # 解析输出中的预测记录数
                    prediction_count = 0
                    for line in result.stdout.split('\n'):
                        if '条预测数据' in line or 'predictions' in line.lower():
                            import re
                            numbers = re.findall(r'\d+', line)
                            if numbers:
                                prediction_count = max(prediction_count, int(numbers[-1]))
                    
                    return {
                        'status': 'success',
                        'message': 'TFT prediction completed via script',
                        'predictions_generated': prediction_count,
                        'method': 'simple_script',
                        'output': result.stdout[:300]
                    }
                else:
                    return {
                        'status': 'error',
                        'message': f'TFT script failed: {result.stderr}',
                        'method': 'simple_script'
                    }
                    
            except subprocess.TimeoutExpired:
                return {
                    'status': 'timeout',
                    'message': 'TFT prediction script timeout (5 minutes)',
                    'method': 'simple_script'
                }
            except Exception as e:
                return {
                    'status': 'error',
                    'message': f'TFT script execution failed: {str(e)}',
                    'method': 'simple_script'
                }
            
            # 如果所有方法都失败，返回错误
            return {
                'status': 'error',
                'message': 'All TFT prediction methods failed',
                'method': 'all_failed'
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'message': f'TFT prediction execution failed: {str(e)}',
                'method': 'unknown'
            }
    
    def start_consuming(self):
        """开始消费消息"""
        if not self.connect():
            logger.error("无法连接到Kafka，退出消费者")
            return
        
        logger.info("🎧 开始监听TFT预测请求...")
        
        try:
            while True:
                try:
                    # 获取消息
                    message_pack = self.consumer.poll(timeout_ms=1000)
                    
                    if not message_pack:
                        continue
                    
                    for topic_partition, messages in message_pack.items():
                        for message in messages:
                            try:
                                # 处理每条消息
                                success = self.process_prediction_request(message.value)
                                
                                if success:
                                    logger.info(f"✅ 消息处理成功: offset {message.offset}")
                                else:
                                    logger.error(f"❌ 消息处理失败: offset {message.offset}")
                                    
                            except Exception as e:
                                logger.error(f"❌ 处理单条消息异常: {str(e)}")
                                continue
                
                except KafkaError as e:
                    logger.error(f"❌ Kafka错误: {str(e)}")
                    # 尝试重新连接
                    logger.info("🔄 尝试重新连接Kafka...")
                    if not self.connect():
                        logger.error("重连失败，等待30秒后重试...")
                        import time
                        time.sleep(30)
                
                except KeyboardInterrupt:
                    logger.info("收到中断信号，停止消费者...")
                    break
                    
        except Exception as e:
            logger.error(f"❌ 消费者运行异常: {str(e)}")
        finally:
            if self.consumer:
                self.consumer.close()
                logger.info("🔌 Kafka消费者已关闭")

def main():
    """主函数"""
    # Kafka配置 - 使用环境变量
    kafka_servers_env = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:29092')
    kafka_servers = kafka_servers_env.split(',') if ',' in kafka_servers_env else [kafka_servers_env]
    
    # 创建并启动消费者
    consumer = TFTPredictionConsumer(
        kafka_servers=kafka_servers,
        topic=os.getenv('KAFKA_TOPIC', 'tft_prediction_requests')
    )
    
    logger.info("🚀 启动TFT预测Kafka消费者...")
    consumer.start_consuming()

if __name__ == "__main__":
    main()