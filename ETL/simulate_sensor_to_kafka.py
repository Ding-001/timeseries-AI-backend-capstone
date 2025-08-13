#!/usr/bin/env python3
"""
Simulate sensor data sending to Kafka
Read data from C27_optimal_9rooms_84days_30min.csv, simulate real-time sending
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import json
import time
from datetime import datetime
from kafka import KafkaProducer
from kafka.errors import KafkaError
import logging
from config.settings import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SensorDataSimulator:
    """Sensor data simulator"""
    
    def __init__(self):
        self.kafka_topic = settings.KAFKA_TOPIC
        self.producer = self._init_kafka_producer()
        
        # CSV data file path
        self.csv_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
        
    def _init_kafka_producer(self):
        """Initialize Kafka producer"""
        try:
            producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                retries=3,
                acks='all'
            )
            logger.info("✅ Kafka生产者初始化成功")
            return producer
        except Exception as e:
            logger.error(f"❌ Kafka生产者初始化失败: {e}")
            raise
    
    def load_source_data(self):
        """Load source data"""
        try:
            logger.info(f"🔄 加载源数据: {self.csv_file}")
            df = pd.read_csv(self.csv_file)
            
            # Convert time format
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # Sort by time
            df = df.sort_values('Timeslot')
            
            logger.info(f"✅ 数据加载完成: {len(df):,} 条记录")
            logger.info(f"   时间范围: {df['Timeslot'].min()} 到 {df['Timeslot'].max()}")
            logger.info(f"   房间数: {df['SpaceIdentifier'].nunique()}")
            logger.info(f"   指标类型: {df['Metric'].unique()}")
            
            return df
            
        except Exception as e:
            logger.error(f"❌ 数据加载失败: {e}")
            raise
    
    def create_kafka_message(self, row):
        """Create Kafka message"""
        message = {
            "Timeslot": row['Timeslot'].strftime('%Y-%m-%d %H:%M:%S'),
            "SpaceIdentifier": row['SpaceIdentifier'],
            "Level": row['Level'],
            "BuildingIdentifier": row['BuildingIdentifier'],
            "Metric": row['Metric'],
            "Value": float(row['Value']) if pd.notna(row['Value']) else None,
            "timestamp": int(row['Timeslot'].timestamp() * 1000),
            "source": "csv_simulator"
        }
        return message
    
    def send_to_kafka(self, message, key=None):
        """Send message to Kafka"""
        try:
            if key is None:
                key = f"{message['SpaceIdentifier']}_{message['Metric']}"
            
            future = self.producer.send(
                self.kafka_topic,
                value=message,
                key=key
            )
            
            # Wait for sending completion
            future.get(timeout=10)
            return True
            
        except KafkaError as e:
            logger.error(f"❌ Kafka发送失败: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ 消息发送异常: {e}")
            return False
    
    def simulate_batch_data(self, batch_size=100, max_records=None):
        """Batch simulate data (suitable for testing)"""
        logger.info("🚀 开始批量数据模拟...")
        
        try:
            df = self.load_source_data()
            
            if max_records:
                df = df.head(max_records)
                logger.info(f"限制记录数为: {max_records}")
            
            sent_count = 0
            failed_count = 0
            
            for i in range(0, len(df), batch_size):
                batch_df = df.iloc[i:i + batch_size]
                
                for _, row in batch_df.iterrows():
                    message = self.create_kafka_message(row)
                    
                    if self.send_to_kafka(message):
                        sent_count += 1
                    else:
                        failed_count += 1
                
                # Record progress
                if (i // batch_size + 1) % 10 == 0:
                    logger.info(f"已处理 {i + len(batch_df):,} / {len(df):,} 条记录")
                
                # Brief rest to avoid overload
                time.sleep(0.01)
            
            # Ensure all messages are sent
            self.producer.flush()
            
            logger.info(f"✅ 批量模拟完成")
            logger.info(f"   成功发送: {sent_count:,} 条")
            logger.info(f"   发送失败: {failed_count:,} 条")
            
            return sent_count, failed_count
            
        except Exception as e:
            logger.error(f"❌ 批量模拟失败: {e}")
            raise
        finally:
            if self.producer:
                self.producer.close()
    
    def simulate_realtime_data(self, speed_factor=1.0, max_duration_minutes=5):
        """Real-time data simulation (send at actual time intervals)"""
        logger.info(f"🚀 开始实时数据模拟（速度倍数: {speed_factor}x，最大时长: {max_duration_minutes}分钟）...")
        
        try:
            df = self.load_source_data()
            
            sent_count = 0
            start_time = time.time()
            last_timeslot = None
            
            for _, row in df.iterrows():
                current_timeslot = row['Timeslot']
                
                # Check if timeout
                if time.time() - start_time > max_duration_minutes * 60:
                    logger.info(f"⏰ 达到最大时长 {max_duration_minutes} 分钟，停止模拟")
                    break
                
                # Calculate time interval
                if last_timeslot is not None:
                    time_diff = (current_timeslot - last_timeslot).total_seconds()
                    if time_diff > 0:
                        sleep_time = time_diff / speed_factor
                        if sleep_time > 0.001:  # 最小间隔1ms
                            time.sleep(min(sleep_time, 1))  # 最大间隔1秒
                
                # Send message
                message = self.create_kafka_message(row)
                
                if self.send_to_kafka(message):
                    sent_count += 1
                    
                    # Record progress periodically
                    if sent_count % 100 == 0:
                        elapsed = time.time() - start_time
                        logger.info(f"已发送 {sent_count} 条消息，运行时间: {elapsed:.1f}秒")
                
                last_timeslot = current_timeslot
            
            # Ensure all messages are sent
            self.producer.flush()
            
            total_time = time.time() - start_time
            logger.info(f"✅ 实时模拟完成")
            logger.info(f"   发送消息: {sent_count:,} 条")
            logger.info(f"   运行时间: {total_time:.1f} 秒")
            
            return sent_count
            
        except Exception as e:
            logger.error(f"❌ 实时模拟失败: {e}")
            raise
        finally:
            if self.producer:
                self.producer.close()

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Sensor data simulator')
    parser.add_argument('--mode', choices=['batch', 'realtime'], default='batch',
                       help='Simulation mode: batch=batch, realtime=real-time')
    parser.add_argument('--batch-size', type=int, default=100,
                       help='Batch size for batch mode')
    parser.add_argument('--max-records', type=int,
                       help='Maximum records (for testing)')
    parser.add_argument('--speed-factor', type=float, default=1.0,
                       help='Speed factor for real-time mode')
    parser.add_argument('--max-duration', type=int, default=5,
                       help='Maximum runtime for real-time mode (minutes)')
    
    args = parser.parse_args()
    
    simulator = SensorDataSimulator()
    
    try:
        if args.mode == 'batch':
            sent, failed = simulator.simulate_batch_data(
                batch_size=args.batch_size,
                max_records=args.max_records
            )
            logger.info(f"批量模拟结果: 成功 {sent}, 失败 {failed}")
        else:
            sent = simulator.simulate_realtime_data(
                speed_factor=args.speed_factor,
                max_duration_minutes=args.max_duration
            )
            logger.info(f"实时模拟结果: 发送 {sent} 条消息")
            
    except KeyboardInterrupt:
        logger.info("🛑 接收到停止信号，正在关闭...")
    except Exception as e:
        logger.error(f"❌ 模拟失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()