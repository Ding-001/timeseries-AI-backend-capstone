"""
传感器数据提取器
支持从CSV文件读取历史数据并模拟实时发送到Kafka
"""
import pandas as pd
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Iterator
from kafka import KafkaProducer
from kafka.errors import KafkaError
import os
from pathlib import Path

from ..config.settings import settings
from ..utils.logger import ETLLogger


class SensorDataExtractor:
    """
    传感器数据提取器
    
    功能：
    1. 从CSV文件读取历史IAQ数据
    2. 模拟实时传感器数据发送到Kafka
    3. 支持批量发送和速度控制
    4. 支持循环播放和时间加速
    """
    
    def __init__(self, kafka_topic: str = None):
        self.logger = ETLLogger("sensor_data_extractor")
        self.kafka_topic = kafka_topic or settings.KAFKA_TOPIC
        
        # Kafka生产者配置
        self.producer = None
        self._init_kafka_producer()
        
        # 数据文件路径
        self.data_file_path = os.path.join(
            settings.DATA_ROOT_PATH,
            settings.IAQ_DATA_FILE
        )
        
        # 检查数据文件是否存在
        if not os.path.exists(self.data_file_path):
            self.logger.error(f"数据文件不存在: {self.data_file_path}")
            raise FileNotFoundError(f"数据文件不存在: {self.data_file_path}")
    
    def _init_kafka_producer(self):
        """初始化Kafka生产者"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                retries=3,
                batch_size=16384,
                linger_ms=10,
                acks='all'
            )
            self.logger.info("Kafka生产者初始化成功")
        except Exception as e:
            self.logger.error(f"Kafka生产者初始化失败: {e}")
            raise
    
    def load_data(self) -> pd.DataFrame:
        """
        从CSV文件加载IAQ数据
        
        Returns:
            加载的数据DataFrame
        """
        try:
            self.logger.info(f"开始加载数据文件: {self.data_file_path}")
            
            # 读取CSV文件
            df = pd.read_csv(self.data_file_path)
            
            # 数据预处理
            df = self._preprocess_data(df)
            
            self.logger.info(f"数据加载完成, 共 {len(df)} 条记录")
            return df
            
        except Exception as e:
            self.logger.error(f"数据加载失败: {e}")
            raise
    
    def _preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        数据预处理
        
        Args:
            df: 原始数据DataFrame
            
        Returns:
            处理后的数据DataFrame
        """
        # 转换时间戳
        if 'ts' in df.columns:
            df['ts'] = pd.to_datetime(df['ts'])
        
        # 数据清洗
        df = df.dropna(subset=['ts', 'space', 'metric', 'value'])
        
        # 按时间排序
        df = df.sort_values('ts')
        
        # 解析空间信息
        df = self._parse_space_info(df)
        
        self.logger.info(f"数据预处理完成, 有效记录: {len(df)}")
        return df
    
    def _parse_space_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        解析空间信息
        从space字段中提取building, level, room等信息
        
        例如: "C27_Level_01_Room_001" -> building="C27", level="01", room="001"
        """
        def parse_space(space_str: str) -> Dict[str, str]:
            """解析单个空间字符串"""
            if not space_str:
                return {'building': None, 'level': None, 'room': None}
            
            parts = space_str.split('_')
            return {
                'building': parts[0] if len(parts) > 0 else None,
                'level': parts[2] if len(parts) > 2 else None,
                'room': parts[4] if len(parts) > 4 else None
            }
        
        # 应用空间解析
        space_info = df['space'].apply(parse_space)
        df['building'] = space_info.apply(lambda x: x['building'])
        df['level'] = space_info.apply(lambda x: x['level'])
        df['room'] = space_info.apply(lambda x: x['room'])
        
        return df
    
    def create_kafka_message(self, row: pd.Series) -> Dict:
        """
        创建Kafka消息
        
        Args:
            row: 数据行
            
        Returns:
            Kafka消息字典
        """
        message = {
            'ts': row['ts'].isoformat(),
            'space': row['space'],
            'building': row.get('building'),
            'level': row.get('level'),
            'room': row.get('room'),
            'metric': row['metric'],
            'value': float(row['value']) if pd.notna(row['value']) else None,
            'unit': row.get('unit', ''),
            'timestamp': int(row['ts'].timestamp() * 1000),  # 毫秒时间戳
            'source': 'sensor_simulator_v2'
        }
        
        return message
    
    def send_to_kafka(self, message: Dict, key: str = None) -> bool:
        """
        发送消息到Kafka
        
        Args:
            message: 消息内容
            key: 消息key
            
        Returns:
            是否发送成功
        """
        try:
            # 使用space作为key，确保同一空间的数据按顺序处理
            if key is None:
                key = message.get('space', 'default')
            
            future = self.producer.send(
                self.kafka_topic,
                value=message,
                key=key
            )
            
            # 等待发送完成
            future.get(timeout=10)
            return True
            
        except KafkaError as e:
            self.logger.error(f"Kafka发送失败: {e}")
            return False
        except Exception as e:
            self.logger.error(f"消息发送异常: {e}")
            return False
    
    def simulate_real_time_stream(
        self,
        df: pd.DataFrame,
        speed_factor: float = 1.0,
        batch_size: int = 1,
        start_from: Optional[datetime] = None,
        end_at: Optional[datetime] = None,
        loop: bool = False
    ) -> Iterator[Dict]:
        """
        模拟实时数据流
        
        Args:
            df: 数据DataFrame
            speed_factor: 速度因子 (1.0=实时, 2.0=2倍速, 0.5=半速)
            batch_size: 批次大小
            start_from: 开始时间
            end_at: 结束时间
            loop: 是否循环播放
            
        Yields:
            Kafka消息字典
        """
        # 过滤时间范围
        if start_from:
            df = df[df['ts'] >= start_from]
        if end_at:
            df = df[df['ts'] <= end_at]
        
        if df.empty:
            self.logger.warning("没有符合条件的数据")
            return
        
        self.logger.info(f"开始模拟实时数据流, 共 {len(df)} 条记录")
        
        batch = []
        last_ts = None
        sent_count = 0
        
        while True:
            for _, row in df.iterrows():
                current_ts = row['ts']
                
                # 计算时间间隔
                if last_ts is not None:
                    time_diff = (current_ts - last_ts).total_seconds()
                    if time_diff > 0:
                        # 根据速度因子调整睡眠时间
                        sleep_time = time_diff / speed_factor
                        if sleep_time > 0.001:  # 最小睡眠时间1ms
                            time.sleep(sleep_time)
                
                # 创建消息
                message = self.create_kafka_message(row)
                batch.append(message)
                
                # 批量发送
                if len(batch) >= batch_size:
                    for msg in batch:
                        if self.send_to_kafka(msg):
                            sent_count += 1
                        yield msg
                    
                    batch.clear()
                    
                    # 记录进度
                    if sent_count % 1000 == 0:
                        self.logger.info(f"已发送 {sent_count} 条消息")
                
                last_ts = current_ts
            
            # 发送剩余的消息
            for msg in batch:
                if self.send_to_kafka(msg):
                    sent_count += 1
                yield msg
            
            batch.clear()
            
            if not loop:
                break
            
            self.logger.info(f"完成一轮数据发送, 准备重新开始")
            last_ts = None
        
        self.logger.info(f"数据流模拟完成, 总共发送 {sent_count} 条消息")
    
    def start_streaming(
        self,
        speed_factor: float = 1.0,
        batch_size: int = 1,
        loop: bool = False
    ):
        """
        开始数据流传输
        
        Args:
            speed_factor: 速度因子
            batch_size: 批次大小
            loop: 是否循环播放
        """
        try:
            # 加载数据
            df = self.load_data()
            
            # 开始模拟
            self.logger.job_start(f"开始传感器数据流传输, 速度因子: {speed_factor}")
            
            message_count = 0
            for message in self.simulate_real_time_stream(
                df=df,
                speed_factor=speed_factor,
                batch_size=batch_size,
                loop=loop
            ):
                message_count += 1
                
                # 定期记录进度
                if message_count % 100 == 0:
                    self.logger.process_batch(batch_size, message_count)
            
            self.logger.job_end(f"数据流传输完成, 总消息数: {message_count}")
            
        except Exception as e:
            self.logger.job_error(e, "数据流传输失败")
            raise
        finally:
            if self.producer:
                self.producer.flush()
                self.producer.close()
    
    def send_batch_data(self, batch_size: int = 1000, max_records: int = None):
        """
        批量发送历史数据
        
        Args:
            batch_size: 批次大小
            max_records: 最大记录数
        """
        try:
            # 加载数据
            df = self.load_data()
            
            if max_records:
                df = df.head(max_records)
            
            self.logger.job_start(f"开始批量发送数据, 共 {len(df)} 条记录")
            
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
                
                # 记录批次进度
                self.logger.process_batch(len(batch_df), sent_count, len(df))
                
                # 短暂休息，避免过载
                time.sleep(0.01)
            
            self.logger.job_end(f"批量发送完成, 成功: {sent_count}, 失败: {failed_count}")
            
        except Exception as e:
            self.logger.job_error(e, "批量发送失败")
            raise
        finally:
            if self.producer:
                self.producer.flush()
                self.producer.close()
    
    def __del__(self):
        """析构函数，确保Kafka生产者关闭"""
        if self.producer:
            self.producer.close()