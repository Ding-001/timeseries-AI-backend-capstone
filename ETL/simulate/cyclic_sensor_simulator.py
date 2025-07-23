#!/usr/bin/env python3
"""
循环传感器数据模拟器
使用最优数据集循环发送数据到Kafka，模拟真实传感器数据流
"""

import pandas as pd
import json
import time
from datetime import datetime, timedelta
import logging
from kafka import KafkaProducer
import sys
import os

# 添加项目路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings
KAFKA_BOOTSTRAP_SERVERS = settings.KAFKA_BOOTSTRAP_SERVERS
KAFKA_TOPIC = settings.KAFKA_TOPIC

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class CyclicSensorSimulator:
    def __init__(self, data_file, kafka_servers=KAFKA_BOOTSTRAP_SERVERS, kafka_topic=KAFKA_TOPIC):
        """初始化循环传感器模拟器"""
        self.data_file = data_file
        self.kafka_servers = kafka_servers
        self.kafka_topic = kafka_topic
        self.producer = None
        self.data = None
        self.current_index = 0
        self.cycle_count = 0
        
    def load_data(self):
        """加载数据文件"""
        logger.info(f"加载数据文件: {self.data_file}")
        try:
            self.data = pd.read_csv(self.data_file)
            self.data['Timeslot'] = pd.to_datetime(self.data['Timeslot'])
            
            # 按时间排序
            self.data = self.data.sort_values('Timeslot')
            
            logger.info(f"数据加载成功:")
            logger.info(f"  总记录数: {len(self.data):,}")
            logger.info(f"  时间范围: {self.data['Timeslot'].min()} 到 {self.data['Timeslot'].max()}")
            logger.info(f"  房间数: {self.data['SpaceIdentifier'].nunique()}")
            logger.info(f"  指标数: {self.data['Metric'].nunique()}")
            
            return True
            
        except Exception as e:
            logger.error(f"数据加载失败: {e}")
            return False
    
    def init_kafka_producer(self):
        """初始化Kafka生产者"""
        logger.info(f"初始化Kafka生产者: {self.kafka_servers}")
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.kafka_servers.split(','),
                value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                retries=3,
                acks='all'
            )
            logger.info("Kafka生产者初始化成功")
            return True
            
        except Exception as e:
            logger.error(f"Kafka生产者初始化失败: {e}")
            return False
    
    def generate_message(self, row):
        """生成Kafka消息"""
        # 使用当前时间替换原始时间戳，模拟实时数据
        current_time = datetime.now()
        
        message = {
            'timestamp': current_time.isoformat(),
            'original_timestamp': row['Timeslot'].isoformat(),
            'building_id': row['BuildingIdentifier'],
            'space_id': row['SpaceIdentifier'], 
            'level': row['Level'],
            'metric': row['Metric'],
            'value': float(row['Value']) if pd.notna(row['Value']) else None,
            'cycle_count': self.cycle_count,
            'data_index': self.current_index
        }
        
        # 使用房间+指标作为key，确保同一房间的同一指标消息有序
        key = f"{row['SpaceIdentifier']}_{row['Metric']}"
        
        return key, message
    
    def send_batch(self, batch_size=1000, delay_seconds=0):
        """发送一批数据"""
        if self.data is None or self.producer is None:
            logger.error("数据或Kafka生产者未初始化")
            return False
        
        batch_sent = 0
        start_time = time.time()
        
        try:
            for i in range(batch_size):
                if self.current_index >= len(self.data):
                    # 数据循环完毕，重新开始
                    self.current_index = 0
                    self.cycle_count += 1
                    logger.info(f"数据循环第 {self.cycle_count} 轮开始")
                
                row = self.data.iloc[self.current_index]
                key, message = self.generate_message(row)
                
                # 发送到Kafka
                future = self.producer.send(self.kafka_topic, key=key, value=message)
                
                self.current_index += 1
                batch_sent += 1
            
            # 确保所有消息都发送完毕
            self.producer.flush()
            
            elapsed_time = time.time() - start_time
            logger.info(f"发送批次完成: {batch_sent} 条消息, 耗时: {elapsed_time:.2f}秒")
            
            # 延迟
            if delay_seconds > 0:
                time.sleep(delay_seconds)
            
            return True
            
        except Exception as e:
            logger.error(f"发送批次失败: {e}")
            return False
    
    def run_continuous(self, batch_size=1000, delay_seconds=0, max_cycles=None):
        """持续运行循环发送"""
        logger.info("开始循环发送传感器数据")
        logger.info(f"批次大小: {batch_size}, 延迟: {delay_seconds}秒")
        
        if max_cycles:
            logger.info(f"最大循环次数: {max_cycles}")
        else:
            logger.info("无限循环模式")
        
        try:
            while True:
                # 检查是否达到最大循环次数
                if max_cycles and self.cycle_count >= max_cycles:
                    logger.info(f"达到最大循环次数 {max_cycles}，停止发送")
                    break
                
                # 发送一批数据
                success = self.send_batch(batch_size, delay_seconds)
                if not success:
                    logger.error("发送批次失败，等待重试...")
                    time.sleep(5)
                    continue
                
                # 显示进度
                if self.current_index % 10000 == 0 or self.current_index == 0:
                    progress = (self.current_index / len(self.data)) * 100
                    logger.info(f"循环第 {self.cycle_count + 1} 轮进度: {progress:.1f}% "
                              f"({self.current_index}/{len(self.data)})")
                
        except KeyboardInterrupt:
            logger.info("接收到停止信号，正在关闭...")
        except Exception as e:
            logger.error(f"循环运行出错: {e}")
        finally:
            self.cleanup()
    
    def run_single_cycle(self, batch_size=1000, delay_seconds=0):
        """运行单个循环（用于测试）"""
        logger.info("开始单循环测试发送")
        
        total_batches = (len(self.data) + batch_size - 1) // batch_size
        logger.info(f"数据总量: {len(self.data)}, 批次数: {total_batches}")
        
        batch_count = 0
        while self.current_index < len(self.data):
            batch_count += 1
            remaining = len(self.data) - self.current_index
            current_batch_size = min(batch_size, remaining)
            
            logger.info(f"发送批次 {batch_count}/{total_batches} "
                       f"(大小: {current_batch_size})")
            
            success = self.send_batch(current_batch_size, delay_seconds)
            if not success:
                logger.error(f"批次 {batch_count} 发送失败")
                return False
        
        logger.info("单循环发送完成")
        return True
    
    def cleanup(self):
        """清理资源"""
        if self.producer:
            logger.info("关闭Kafka生产者...")
            self.producer.close()
        logger.info("清理完成")

def main():
    """主函数"""
    # 数据文件路径
    data_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
    
    # 创建模拟器
    simulator = CyclicSensorSimulator(data_file)
    
    # 初始化
    if not simulator.load_data():
        logger.error("数据加载失败，退出")
        return False
    
    if not simulator.init_kafka_producer():
        logger.error("Kafka生产者初始化失败，退出")
        return False
    
    # 运行模式选择
    import sys
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        if mode == "test":
            # 测试模式：发送少量数据
            logger.info("测试模式：发送前1000条记录")
            simulator.run_single_cycle(batch_size=1000, delay_seconds=0)
        elif mode == "single":
            # 单循环模式：完整发送一轮数据
            simulator.run_single_cycle(batch_size=1000, delay_seconds=0)
        elif mode == "full":
            # 全量模式：快速发送全量数据
            logger.info("全量模式：快速发送全部数据")
            simulator.run_single_cycle(batch_size=2000, delay_seconds=0)
        else:
            logger.error(f"未知模式: {mode}")
            return False
    else:
        # 默认：持续循环模式
        simulator.run_continuous(batch_size=100, delay_seconds=2)
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)