import json
import logging
import signal
import threading
import time
from typing import Dict, Any, Optional, List
from datetime import datetime

from kafka import KafkaConsumer
from kafka.errors import KafkaError
from sqlmodel import Session, select

from app.core.db import engine
from app.models import IAQFact, IAQFactCreate

logger = logging.getLogger(__name__)


class IAQKafkaConsumer:
    """
    IAQ数据Kafka消费者 - Module C: Consumer-PG入库
    
    从Kafka消费传感器数据并存储到PostgreSQL数据库
    """
    
    def __init__(
        self, 
        bootstrap_servers: str = "localhost:9092",
        topic: str = "iaq_stream",
        group_id: str = "iaq_consumer_group",
        batch_size: int = 100,
        batch_timeout: float = 5.0
    ):
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.group_id = group_id
        self.batch_size = batch_size
        self.batch_timeout = batch_timeout
        
        # 消费者配置
        self.consumer_config = {
            'bootstrap_servers': bootstrap_servers,
            'group_id': group_id,
            'auto_offset_reset': 'earliest',  # 从最早的消息开始消费
            'enable_auto_commit': False,  # 手动提交偏移量
            'value_deserializer': lambda x: json.loads(x.decode('utf-8')),
            'key_deserializer': lambda x: x.decode('utf-8') if x else None,
            'session_timeout_ms': 30000,
            'heartbeat_interval_ms': 10000,
            'max_poll_records': batch_size
        }
        
        self.consumer: Optional[KafkaConsumer] = None
        self.running = False
        self.paused = False
        
        # 统计信息
        self.total_consumed = 0
        self.total_stored = 0
        self.total_errors = 0
        self.start_time = None
        self.batch_buffer: List[Dict[str, Any]] = []
        self.last_batch_time = time.time()
        
        # 数据库引擎
        self.engine = engine
        
        # 线程和信号处理
        self.consumer_thread: Optional[threading.Thread] = None
        self._setup_signal_handlers()
    
    def _setup_signal_handlers(self) -> None:
        """设置信号处理器"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down consumer...")
            self.stop()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def start(self) -> None:
        """启动消费者"""
        if self.running:
            logger.warning("Consumer is already running")
            return
        
        logger.info(f"Starting IAQ Kafka Consumer...")
        logger.info(f"Topic: {self.topic}")
        logger.info(f"Bootstrap servers: {self.bootstrap_servers}")
        logger.info(f"Group ID: {self.group_id}")
        logger.info(f"Batch size: {self.batch_size}")
        
        try:
            self.consumer = KafkaConsumer(
                self.topic,
                **self.consumer_config
            )
            
            self.running = True
            self.start_time = time.time()
            
            # 启动消费线程
            self.consumer_thread = threading.Thread(target=self._consume_loop, daemon=True)
            self.consumer_thread.start()
            
            logger.info("IAQ Kafka Consumer started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start consumer: {e}")
            self.running = False
            raise
    
    def _consume_loop(self) -> None:
        """消费循环"""
        logger.info("Starting consumer loop...")
        
        try:
            while self.running:
                # 暂停检查
                while self.paused and self.running:
                    time.sleep(0.1)
                
                if not self.running:
                    break
                
                try:
                    # 批量获取消息
                    message_batch = self.consumer.poll(timeout_ms=1000)
                    
                    if not message_batch:
                        # 超时检查是否需要提交缓存的批次
                        self._check_batch_timeout()
                        continue
                    
                    # 处理每个分区的消息
                    for topic_partition, messages in message_batch.items():
                        for message in messages:
                            self._process_message(message)
                    
                    # 检查是否需要批量提交
                    self._check_batch_commit()
                    
                except KafkaError as e:
                    logger.error(f"Kafka error in consume loop: {e}")
                    self.total_errors += 1
                    time.sleep(1)  # 错误后短暂休息
                    
                except Exception as e:
                    logger.error(f"Unexpected error in consume loop: {e}")
                    self.total_errors += 1
                    time.sleep(1)
        
        except Exception as e:
            logger.error(f"Critical error in consumer loop: {e}")
            self.total_errors += 1
        
        finally:
            # 处理剩余的批次
            if self.batch_buffer:
                self._commit_batch()
            
            logger.info("Consumer loop ended")
    
    def _process_message(self, message) -> None:
        """处理单个消息"""
        try:
            # 解析消息数据
            sensor_data = message.value
            
            # 验证数据格式
            if not self._validate_message_data(sensor_data):
                logger.warning(f"Invalid message format: {sensor_data}")
                self.total_errors += 1
                return
            
            # 转换为IAQ格式
            iaq_data = self._convert_to_iaq_format(sensor_data, message.offset)
            
            # 添加到批次缓冲区
            self.batch_buffer.append(iaq_data)
            self.total_consumed += 1
            
            # 记录消费统计
            if self.total_consumed % 1000 == 0:
                self._log_stats()
        
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            self.total_errors += 1
    
    def _validate_message_data(self, data: Dict[str, Any]) -> bool:
        """验证消息数据格式"""
        # 支持两种字段名格式
        required_fields_v1 = ['Timeslot', 'SpaceIdentifier', 'Value', 'Metric']
        required_fields_v2 = ['ts', 'space', 'value', 'metric']
        
        # 检查是否匹配任一格式
        if all(field in data for field in required_fields_v1):
            return self._validate_value(data['Value'])
        elif all(field in data for field in required_fields_v2):
            return self._validate_value(data['value'])
        
        return False
    
    def _validate_value(self, value) -> bool:
        """验证数值字段"""
        try:
            float(value)  # 确保值可以转换为浮点数
            return True
        except (ValueError, TypeError):
            return False
    
    def _convert_to_iaq_format(self, sensor_data: Dict[str, Any], kafka_offset: int) -> Dict[str, Any]:
        """将传感器数据转换为IAQ格式"""
        # 支持两种字段名格式
        if 'Timeslot' in sensor_data:
            # 格式1: Timeslot, SpaceIdentifier, Value, Metric
            timestamp = sensor_data.get('Timeslot')
            space = sensor_data.get('SpaceIdentifier', '')
            metric = sensor_data.get('Metric', 'Unknown')
            value = sensor_data.get('Value', 0)
        else:
            # 格式2: ts, space, value, metric
            timestamp = sensor_data.get('ts')
            space = sensor_data.get('space', '')
            metric = sensor_data.get('metric', 'Unknown')
            value = sensor_data.get('value', 0)
        
        # 处理时间戳
        if isinstance(timestamp, str):
            # 如果是字符串，保持原样
            ts_str = timestamp
        else:
            # 如果是其他类型，转换为ISO格式字符串
            ts_str = str(timestamp)
        
        return {
            'ts': ts_str,
            'building': sensor_data.get('buildingidentifier', sensor_data.get('building')),
            'space': space,
            'level': sensor_data.get('level'),
            'metric': metric,
            'value': float(value),
            'kafka_offset': kafka_offset,
            'created_at': datetime.utcnow().isoformat()
        }
    
    def _check_batch_commit(self) -> None:
        """检查是否需要批量提交"""
        if len(self.batch_buffer) >= self.batch_size:
            self._commit_batch()
    
    def _check_batch_timeout(self) -> None:
        """检查批次超时"""
        current_time = time.time()
        if (self.batch_buffer and 
            current_time - self.last_batch_time >= self.batch_timeout):
            self._commit_batch()
    
    def _commit_batch(self) -> None:
        """提交批次到数据库"""
        if not self.batch_buffer:
            return
        
        try:
            start_time = time.time()
            
            with Session(self.engine) as session:
                # 批量插入数据
                iaq_facts = [IAQFact(**data) for data in self.batch_buffer]
                session.add_all(iaq_facts)
                session.commit()
                
                # 提交Kafka偏移量
                self.consumer.commit()
                
                batch_size = len(self.batch_buffer)
                self.total_stored += batch_size
                
                commit_time = time.time() - start_time
                logger.debug(f"Committed batch of {batch_size} records in {commit_time:.3f}s")
                
                # 清空缓冲区
                self.batch_buffer.clear()
                self.last_batch_time = time.time()
        
        except Exception as e:
            logger.error(f"Error committing batch: {e}")
            self.total_errors += 1
            # 不清空缓冲区，以便重试
    
    def _log_stats(self) -> None:
        """记录统计信息"""
        if not self.start_time:
            return
        
        elapsed_time = time.time() - self.start_time
        rate = self.total_consumed / elapsed_time if elapsed_time > 0 else 0
        
        logger.info(
            f"Consumer Stats - "
            f"Consumed: {self.total_consumed}, "
            f"Stored: {self.total_stored}, "
            f"Errors: {self.total_errors}, "
            f"Rate: {rate:.2f} msg/s, "
            f"Buffer: {len(self.batch_buffer)}, "
            f"Runtime: {elapsed_time:.1f}s"
        )
    
    def pause(self) -> None:
        """暂停消费者"""
        self.paused = True
        logger.info("Consumer paused")
    
    def resume(self) -> None:
        """恢复消费者"""
        self.paused = False
        logger.info("Consumer resumed")
    
    def stop(self) -> None:
        """停止消费者"""
        if not self.running:
            return
        
        logger.info("Stopping IAQ Kafka Consumer...")
        self.running = False
        self.paused = False
        
        # 等待消费线程结束
        if self.consumer_thread:
            self.consumer_thread.join(timeout=10)
        
        # 关闭消费者
        if self.consumer:
            try:
                self.consumer.close()
            except Exception as e:
                logger.error(f"Error closing consumer: {e}")
        
        # 打印最终统计
        self._log_final_stats()
        
        logger.info("IAQ Kafka Consumer stopped")
    
    def _log_final_stats(self) -> None:
        """记录最终统计信息"""
        if not self.start_time:
            return
        
        elapsed_time = time.time() - self.start_time
        avg_rate = self.total_consumed / elapsed_time if elapsed_time > 0 else 0
        success_rate = (self.total_stored / self.total_consumed * 100) if self.total_consumed > 0 else 0
        
        final_stats = (
            f"Final Consumer Statistics:\n"
            f"  Total Consumed: {self.total_consumed}\n"
            f"  Total Stored: {self.total_stored}\n"
            f"  Total Errors: {self.total_errors}\n"
            f"  Success Rate: {success_rate:.2f}%\n"
            f"  Average Rate: {avg_rate:.2f} msg/s\n"
            f"  Total Runtime: {elapsed_time:.1f}s"
        )
        
        logger.info(final_stats)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取消费者统计信息"""
        elapsed_time = time.time() - self.start_time if self.start_time else 0
        rate = self.total_consumed / elapsed_time if elapsed_time > 0 else 0
        success_rate = (self.total_stored / self.total_consumed) if self.total_consumed > 0 else 0
        
        return {
            'running': self.running,
            'paused': self.paused,
            'total_consumed': self.total_consumed,
            'total_stored': self.total_stored,
            'total_errors': self.total_errors,
            'success_rate': success_rate,
            'current_rate': rate,
            'buffer_size': len(self.batch_buffer),
            'uptime': elapsed_time
        }