import json
import logging
from typing import Dict, Any, Optional
from kafka import KafkaProducer
from kafka.errors import KafkaError
import time

logger = logging.getLogger(__name__)


class IAQKafkaProducer:
    """
    IAQ数据Kafka生产者
    """
    
    def __init__(self, bootstrap_servers: str, topic: str):
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.producer: Optional[KafkaProducer] = None
        self.sent_count = 0
        self.failed_count = 0
        self.last_send_time = time.time()
        
        self._create_producer()
    
    def _create_producer(self) -> None:
        """创建Kafka生产者"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                # 配置重试和超时
                retries=3,
                retry_backoff_ms=100,
                request_timeout_ms=30000,
                # 批量发送配置
                batch_size=16384,
                linger_ms=10,
                # 压缩配置
                compression_type='gzip'
            )
            logger.info(f"Kafka producer created successfully for topic: {self.topic}")
            
        except Exception as e:
            logger.error(f"Failed to create Kafka producer: {e}")
            raise
    
    def send_data(self, data: Dict[str, Any], key: Optional[str] = None) -> bool:
        """
        发送数据到Kafka
        
        Args:
            data: 要发送的数据字典
            key: 可选的消息键
            
        Returns:
            bool: 发送是否成功
        """
        if not self.producer:
            logger.error("Kafka producer not initialized")
            return False
        
        try:
            # 构建消息
            message = self._build_message(data)
            
            # 发送消息
            future = self.producer.send(
                self.topic,
                value=message,
                key=key
            )
            
            # 异步回调处理
            future.add_callback(self._on_send_success)
            future.add_errback(self._on_send_error)
            
            self.sent_count += 1
            self.last_send_time = time.time()
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending data to Kafka: {e}")
            self.failed_count += 1
            return False
    
    def _build_message(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        构建Kafka消息格式
        
        Args:
            data: 原始数据
            
        Returns:
            Dict: 格式化的消息
        """
        # 处理时间字段
        timestamp = data.get('Timeslot')
        if timestamp and hasattr(timestamp, 'isoformat'):
            timestamp_str = timestamp.isoformat()
        else:
            timestamp_str = str(timestamp)
        
        message = {
            'ts': timestamp_str,
            'space': data.get('SpaceIdentifier', ''),
            'metric': data.get('Metric', ''),
            'value': data.get('Value', 0),
            'timestamp': int(time.time() * 1000)  # 当前时间戳（毫秒）
        }
        
        # 添加其他可能的字段
        for key, value in data.items():
            if key not in ['Timeslot', 'SpaceIdentifier', 'Metric', 'Value']:
                message[key.lower()] = value
        
        return message
    
    def _on_send_success(self, record_metadata) -> None:
        """发送成功回调"""
        logger.debug(f"Message sent successfully to {record_metadata.topic}[{record_metadata.partition}] at offset {record_metadata.offset}")
    
    def _on_send_error(self, exception) -> None:
        """发送失败回调"""
        logger.error(f"Failed to send message: {exception}")
        self.failed_count += 1
    
    def send_batch(self, data_list: list, key_func=None) -> int:
        """
        批量发送数据
        
        Args:
            data_list: 数据列表
            key_func: 键生成函数
            
        Returns:
            int: 成功发送的数量
        """
        success_count = 0
        
        for data in data_list:
            key = key_func(data) if key_func else data.get('SpaceIdentifier')
            if self.send_data(data, key):
                success_count += 1
        
        return success_count
    
    def flush(self, timeout_ms: int = 10000) -> None:
        """
        刷新缓冲区，确保所有消息发送完成
        
        Args:
            timeout_ms: 超时时间（毫秒）
        """
        if self.producer:
            try:
                self.producer.flush(timeout=timeout_ms / 1000)
                logger.debug("Producer flushed successfully")
            except Exception as e:
                logger.error(f"Error flushing producer: {e}")
    
    def close(self) -> None:
        """关闭生产者"""
        if self.producer:
            try:
                self.producer.close()
                logger.info("Kafka producer closed")
            except Exception as e:
                logger.error(f"Error closing producer: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        current_time = time.time()
        time_diff = current_time - self.last_send_time
        
        return {
            'sent_count': self.sent_count,
            'failed_count': self.failed_count,
            'success_rate': self.sent_count / (self.sent_count + self.failed_count) if (self.sent_count + self.failed_count) > 0 else 0,
            'last_send_time': self.last_send_time,
            'time_since_last_send': time_diff
        }
    
    def reset_stats(self) -> None:
        """重置统计信息"""
        self.sent_count = 0
        self.failed_count = 0
        self.last_send_time = time.time()