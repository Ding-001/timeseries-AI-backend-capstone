#!/usr/bin/env python3
"""
Kafka消费者 - 将Kafka消息存储到长表
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import logging
from datetime import datetime
from typing import Dict, Any, List
from kafka import KafkaConsumer
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import and_

from config.database import engine
from config.settings import settings
from models import IAQFactV2, ETLJobLog

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

Session = sessionmaker(bind=engine)


class KafkaToFactConsumer:
    """Kafka到长表的消费者"""
    
    def __init__(self):
        self.consumer = None
        self.session = None
        self.setup_consumer()
    
    def setup_consumer(self):
        """设置Kafka消费者"""
        try:
            self.consumer = KafkaConsumer(
                settings.KAFKA_TOPIC,
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                group_id=settings.KAFKA_GROUP_ID,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                auto_offset_reset='earliest',
                enable_auto_commit=True,
                auto_commit_interval_ms=1000,
                max_poll_records=settings.KAFKA_BATCH_SIZE
            )
            logger.info(f"Kafka消费者已设置，监听topic: {settings.KAFKA_TOPIC}")
        except Exception as e:
            logger.error(f"设置Kafka消费者时出错: {str(e)}")
            raise
    
    def consume_messages(self):
        """消费Kafka消息并存储到数据库"""
        if not self.consumer:
            logger.error("Kafka消费者未初始化")
            return
        
        session = Session()
        job_log = None
        
        try:
            # 创建ETL任务日志
            job_log = ETLJobLog(
                job_name="kafka_to_fact_consumer",
                job_type="extract",
                start_time=datetime.utcnow(),
                status="running"
            )
            session.add(job_log)
            session.commit()
            
            logger.info("开始消费Kafka消息...")
            
            batch_count = 0
            total_processed = 0
            batch_messages = []
            
            for message in self.consumer:
                try:
                    # 解析消息数据
                    record = self._parse_message(message)
                    if record:
                        batch_messages.append(record)
                    
                    # 批量处理
                    if len(batch_messages) >= settings.KAFKA_BATCH_SIZE:
                        processed = self._process_batch(session, batch_messages)
                        total_processed += processed
                        batch_count += 1
                        batch_messages = []
                        
                        logger.info(f"处理批次 {batch_count}，本批次 {processed} 条记录，累计 {total_processed} 条")
                
                except KeyboardInterrupt:
                    logger.info("接收到停止信号，正在关闭消费者...")
                    break
                except Exception as e:
                    logger.error(f"处理消息时出错: {str(e)}")
                    continue
            
            # 处理剩余消息
            if batch_messages:
                processed = self._process_batch(session, batch_messages)
                total_processed += processed
                logger.info(f"处理最后批次，{processed} 条记录")
            
            # 更新任务日志
            job_log.end_time = datetime.utcnow()
            job_log.status = "success"
            job_log.processed_records = total_processed
            session.commit()
            
            logger.info(f"消费完成，总共处理 {total_processed} 条记录")
            
        except Exception as e:
            logger.error(f"消费过程中出错: {str(e)}")
            if job_log:
                job_log.end_time = datetime.utcnow()
                job_log.status = "failed"
                job_log.error_message = str(e)
                session.commit()
            raise
        finally:
            if self.consumer:
                self.consumer.close()
            session.close()
    
    def _parse_message(self, message) -> Dict[str, Any]:
        """解析Kafka消息"""
        try:
            data = message.value
            
            # 检查现有消息格式 (来自原始传感器模拟器)
            if 'timestamp' in data and 'space_id' in data:
                # 原始格式：timestamp, space_id, metric, value等
                timeslot_str = data.get('original_timestamp', data.get('timestamp'))
                space_id = data.get('space_id')
                building_id = data.get('building_id')
                level = data.get('level')
                metric = data.get('metric')
                value = data.get('value')
                
                # 解析时间戳
                if isinstance(timeslot_str, str):
                    for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S.%f']:
                        try:
                            timeslot = datetime.strptime(timeslot_str, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        logger.warning(f"无法解析时间格式: {timeslot_str}")
                        return None
                else:
                    timeslot = timeslot_str
                
                return {
                    'timeslot': timeslot,
                    'space_identifier': space_id,
                    'level': level,
                    'building_identifier': building_id,
                    'metric': metric,
                    'value': value,
                    'kafka_offset': message.offset,
                    'source': 'kafka'
                }
            
            # 检查新的测试消息格式
            elif 'Timeslot' in data and 'SpaceIdentifier' in data:
                # 验证必需字段
                required_fields = ['Timeslot', 'SpaceIdentifier', 'Metric', 'Value']
                for field in required_fields:
                    if field not in data:
                        logger.warning(f"消息缺少必需字段: {field}")
                        return None
                
                # 解析时间戳
                timeslot_str = data['Timeslot']
                if isinstance(timeslot_str, str):
                    # 尝试多种时间格式
                    for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S.%f']:
                        try:
                            timeslot = datetime.strptime(timeslot_str, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        logger.warning(f"无法解析时间格式: {timeslot_str}")
                        return None
                else:
                    timeslot = timeslot_str
                
                # 验证数值
                try:
                    value = float(data['Value']) if data['Value'] is not None else None
                except (ValueError, TypeError):
                    logger.warning(f"无法解析数值: {data['Value']}")
                    value = None
                
                # 数据质量检查
                if not self._validate_data(data['Metric'], value):
                    logger.warning(f"数据质量检查失败: {data['Metric']}={value}")
                    return None
                
                return {
                    'timeslot': timeslot,
                    'space_identifier': data['SpaceIdentifier'],
                    'level': data.get('Level'),
                    'building_identifier': data.get('BuildingIdentifier'),
                    'metric': data['Metric'],
                    'value': value,
                    'kafka_offset': message.offset,
                    'source': 'kafka'
                }
            else:
                logger.warning(f"未知的消息格式: {list(data.keys())}")
                return None
            
        except Exception as e:
            logger.error(f"解析消息时出错: {str(e)}, 消息: {message.value}")
            return None
    
    def _validate_data(self, metric: str, value: float) -> bool:
        """数据质量验证"""
        if value is None:
            return True  # 允许NULL值
        
        # 根据指标类型进行验证
        if metric == 'CO2':
            return settings.MIN_CO2_VALUE <= value <= settings.MAX_CO2_VALUE
        elif metric == 'Humidity':
            return settings.MIN_HUMIDITY_VALUE <= value <= settings.MAX_HUMIDITY_VALUE
        elif metric == 'Temperature':
            return settings.MIN_TEMP_VALUE <= value <= settings.MAX_TEMP_VALUE
        elif metric == 'Occupancy':
            return 0 <= value <= 10  # 假设最大占用人数为10
        
        return True  # 未知指标类型，允许通过
    
    def _process_batch(self, session, batch_messages: List[Dict[str, Any]]) -> int:
        """批量处理消息"""
        try:
            processed_count = 0
            for msg_data in batch_messages:
                # 检查是否已存在相同记录
                existing = session.query(IAQFactV2).filter(
                    and_(
                        IAQFactV2.timeslot == msg_data['timeslot'],
                        IAQFactV2.space_identifier == msg_data['space_identifier'],
                        IAQFactV2.metric == msg_data['metric']
                    )
                ).first()
                
                if existing:
                    # 更新现有记录
                    existing.value = msg_data['value']
                    existing.level = msg_data.get('level')
                    existing.building_identifier = msg_data.get('building_identifier')
                    existing.source = msg_data.get('source', 'kafka')
                else:
                    # 创建新记录
                    record = IAQFactV2(**msg_data)
                    session.add(record)
                
                processed_count += 1
            
            session.commit()
            return processed_count
            
        except SQLAlchemyError as e:
            logger.error(f"批量插入数据库时出错: {str(e)}")
            session.rollback()
            
            # 尝试逐条插入以找出问题记录
            success_count = 0
            for msg_data in batch_messages:
                try:
                    record = IAQFactV2(**msg_data)
                    session.add(record)
                    session.commit()
                    success_count += 1
                except Exception as e:
                    logger.error(f"插入单条记录失败: {str(e)}, 数据: {msg_data}")
                    session.rollback()
                    continue
            
            return success_count
        except Exception as e:
            logger.error(f"处理批次时出错: {str(e)}")
            session.rollback()
            return 0


def main():
    """主函数"""
    consumer = KafkaToFactConsumer()
    
    try:
        consumer.consume_messages()
    except KeyboardInterrupt:
        logger.info("消费者已停止")
    except Exception as e:
        logger.error(f"消费者运行失败: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()