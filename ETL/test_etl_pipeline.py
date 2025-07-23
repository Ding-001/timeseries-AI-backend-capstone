#!/usr/bin/env python3
"""
ETL流程测试脚本
"""
import sys
import os
import json
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

# 添加当前目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from kafka import KafkaProducer
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from config.database import engine
from config.settings import settings
from transform.fact_to_wide import FactToWideTransformer

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

Session = sessionmaker(bind=engine)


class ETLPipelineTester:
    """ETL流程测试器"""
    
    def __init__(self):
        self.producer = None
        self.setup_kafka_producer()
    
    def setup_kafka_producer(self):
        """设置Kafka生产者"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            logger.info("Kafka生产者已设置")
        except Exception as e:
            logger.error(f"设置Kafka生产者时出错: {str(e)}")
            raise
    
    def generate_test_data(self, num_records: int = 200) -> List[Dict[str, Any]]:
        """生成测试数据"""
        import random
        
        test_data = []
        base_time = datetime.utcnow().replace(second=0, microsecond=0)
        
        spaces = ['K-C27-106', 'K-C27-107', 'K-C27-108']
        metrics = ['CO2', 'Humidity', 'Temperature', 'Occupancy']
        
        for i in range(num_records):
            # 每4条记录为一组（同一时间同一空间的4个指标）
            space_idx = (i // 4) % len(spaces)
            metric_idx = i % 4
            time_offset = (i // (4 * len(spaces))) * 30  # 每轮增加30分钟
            
            record_time = base_time + timedelta(minutes=time_offset)
            space = spaces[space_idx]
            metric = metrics[metric_idx]
            
            # 生成符合实际情况的数值
            if metric == 'CO2':
                value = random.uniform(400, 1200)
            elif metric == 'Humidity':
                value = random.uniform(40, 80)
            elif metric == 'Temperature':
                value = random.uniform(20, 26)
            else:  # Occupancy
                value = random.uniform(0, 5)
            
            record = {
                'Timeslot': record_time.strftime('%Y-%m-%d %H:%M:%S'),
                'SpaceIdentifier': space,
                'Level': 'L1',
                'BuildingIdentifier': 'C27',
                'Metric': metric,
                'Value': round(value, 2)
            }
            
            test_data.append(record)
        
        return test_data
    
    def send_test_data(self, test_data: List[Dict[str, Any]]):
        """发送测试数据到Kafka"""
        logger.info(f"发送 {len(test_data)} 条测试数据到Kafka...")
        
        for i, record in enumerate(test_data):
            try:
                future = self.producer.send(settings.KAFKA_TOPIC, record)
                result = future.get(timeout=10)
                
                if (i + 1) % 10 == 0:
                    logger.info(f"已发送 {i + 1}/{len(test_data)} 条记录")
                    
            except Exception as e:
                logger.error(f"发送记录 {i} 时出错: {str(e)}")
                continue
        
        # 确保所有消息都已发送
        self.producer.flush()
        logger.info("测试数据发送完成")
    
    def run_kafka_consumer_test(self, duration: int = 120):
        """运行Kafka消费者测试"""
        import subprocess
        
        logger.info(f"启动Kafka消费者，运行 {duration} 秒...")
        
        try:
            process = subprocess.Popen([
                'python', 'extract/kafka_consumer_v2.py'
            ], cwd=os.path.dirname(os.path.abspath(__file__)))
            
            time.sleep(duration)
            
            process.terminate()
            process.wait(timeout=10)
            
            logger.info("Kafka消费者测试完成")
            
        except Exception as e:
            logger.error(f"Kafka消费者测试时出错: {str(e)}")
            raise
    
    def test_fact_to_wide_transform(self):
        """测试长表到宽表转换"""
        logger.info("开始测试长表到宽表转换...")
        
        try:
            transformer = FactToWideTransformer()
            
            # 转换最近2小时的数据
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=2)
            
            result = transformer.transform_batch(start_time, end_time)
            logger.info(f"转换测试完成: {result}")
            
            return result
            
        except Exception as e:
            logger.error(f"转换测试时出错: {str(e)}")
            raise
    
    def verify_data_flow(self):
        """验证数据流完整性"""
        logger.info("验证数据流完整性...")
        
        session = Session()
        try:
            # 检查长表数据
            result = session.execute(text("""
                SELECT COUNT(*) as fact_count 
                FROM iaq_fact_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))
            fact_count = result.fetchone()[0]
            logger.info(f"长表记录数（最近2小时）: {fact_count}")
            
            # 检查宽表数据
            result = session.execute(text("""
                SELECT COUNT(*) as wide_count 
                FROM iaq_wide_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))
            wide_count = result.fetchone()[0]
            logger.info(f"宽表记录数（最近2小时）: {wide_count}")
            
            # 检查数据质量
            result = session.execute(text("""
                SELECT 
                    AVG(co2) as avg_co2,
                    AVG(humidity) as avg_humidity,
                    AVG(temperature) as avg_temp,
                    AVG(occupancy) as avg_occupancy,
                    COUNT(CASE WHEN outdoor_co2 IS NOT NULL THEN 1 END) as has_weather_data
                FROM iaq_wide_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))
            
            row = result.fetchone()
            if row and row[0]:
                logger.info(f"数据质量检查:")
                logger.info(f"  平均CO2: {row[0]:.1f} ppm")
                logger.info(f"  平均湿度: {row[1]:.1f} %")
                logger.info(f"  平均温度: {row[2]:.1f} °C")
                logger.info(f"  平均占用: {row[3]:.1f}")
                logger.info(f"  包含天气数据的记录: {row[4]}")
            
            # 检查扩展信息
            result = session.execute(text("""
                SELECT 
                    COUNT(CASE WHEN academic_term IS NOT NULL THEN 1 END) as has_academic,
                    COUNT(CASE WHEN is_public_holiday IS NOT NULL THEN 1 END) as has_holiday,
                    COUNT(CASE WHEN time_of_day_category IS NOT NULL THEN 1 END) as has_time_category
                FROM iaq_wide_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))
            
            row = result.fetchone()
            if row:
                logger.info(f"扩展信息检查:")
                logger.info(f"  包含学期信息: {row[0]}")
                logger.info(f"  包含节假日信息: {row[1]}")
                logger.info(f"  包含时段分类: {row[2]}")
            
            # 验证数据一致性
            expected_wide_count = fact_count // 4  # 每4条长表记录应对应1条宽表记录
            if wide_count == expected_wide_count:
                logger.info("✅ 数据流验证通过：长表和宽表记录数一致")
            else:
                logger.warning(f"⚠️  数据不一致：期望宽表记录 {expected_wide_count}，实际 {wide_count}")
            
            return {
                'fact_count': fact_count,
                'wide_count': wide_count,
                'expected_wide_count': expected_wide_count,
                'data_consistent': wide_count == expected_wide_count
            }
            
        except Exception as e:
            logger.error(f"验证数据流时出错: {str(e)}")
            raise
        finally:
            session.close()
    
    def run_full_test(self):
        """运行完整测试"""
        logger.info("🚀 开始ETL流程完整测试...")
        
        try:
            # 1. 生成并发送测试数据
            test_data = self.generate_test_data(240)  # 20个时间点 * 3个房间 * 4个指标
            self.send_test_data(test_data)
            
            # 2. 等待消息传播
            logger.info("等待消息传播...")
            time.sleep(5)
            
            # 3. 运行Kafka消费者
            self.run_kafka_consumer_test(90)
            
            # 4. 等待数据存储
            logger.info("等待数据存储...")
            time.sleep(5)
            
            # 5. 运行长表到宽表转换
            transform_result = self.test_fact_to_wide_transform()
            
            # 6. 验证数据流
            verification_result = self.verify_data_flow()
            
            # 7. 测试总结
            logger.info("🎉 ETL流程测试完成!")
            logger.info(f"转换结果: {transform_result}")
            logger.info(f"验证结果: {verification_result}")
            
            if verification_result['data_consistent']:
                logger.info("✅ 测试成功：ETL流程正常工作")
                return True
            else:
                logger.error("❌ 测试失败：数据不一致")
                return False
                
        except Exception as e:
            logger.error(f"❌ 测试失败: {str(e)}")
            return False
        finally:
            if self.producer:
                self.producer.close()


def main():
    """主函数"""
    tester = ETLPipelineTester()
    
    try:
        success = tester.run_full_test()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"测试运行失败: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()