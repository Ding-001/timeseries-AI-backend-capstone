#!/usr/bin/env python3
"""
IAQ Kafka Consumer Manager - Module C
提供消费者的管理和监控功能
"""

import argparse
import logging
import time
import signal
import sys
from pathlib import Path
from typing import Optional

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from app.kafka_consumer import IAQKafkaConsumer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class ConsumerManager:
    """消费者管理器"""
    
    def __init__(self):
        self.consumer: Optional[IAQKafkaConsumer] = None
        self.running = False
    
    def start_consumer(
        self, 
        bootstrap_servers: str = "localhost:9092",
        topic: str = "iaq_stream", 
        group_id: str = "iaq_consumer_group",
        batch_size: int = 100,
        batch_timeout: float = 5.0
    ) -> None:
        """启动消费者"""
        if self.consumer and self.consumer.running:
            logger.warning("Consumer is already running")
            return
        
        logger.info("Starting IAQ Kafka Consumer...")
        
        self.consumer = IAQKafkaConsumer(
            bootstrap_servers=bootstrap_servers,
            topic=topic,
            group_id=group_id,
            batch_size=batch_size,
            batch_timeout=batch_timeout
        )
        
        try:
            self.consumer.start()
            self.running = True
            logger.info("Consumer started successfully")
        except Exception as e:
            logger.error(f"Failed to start consumer: {e}")
            raise
    
    def stop_consumer(self) -> None:
        """停止消费者"""
        if not self.consumer or not self.consumer.running:
            logger.warning("Consumer is not running")
            return
        
        logger.info("Stopping consumer...")
        self.consumer.stop()
        self.running = False
        logger.info("Consumer stopped")
    
    def pause_consumer(self) -> None:
        """暂停消费者"""
        if not self.consumer or not self.consumer.running:
            logger.warning("Consumer is not running")
            return
        
        self.consumer.pause()
        logger.info("Consumer paused")
    
    def resume_consumer(self) -> None:
        """恢复消费者"""
        if not self.consumer or not self.consumer.running:
            logger.warning("Consumer is not running")
            return
        
        self.consumer.resume()
        logger.info("Consumer resumed")
    
    def get_stats(self) -> dict:
        """获取统计信息"""
        if not self.consumer:
            return {"status": "not_initialized"}
        
        return self.consumer.get_stats()
    
    def monitor(self, interval: int = 10) -> None:
        """监控消费者"""
        logger.info(f"Starting consumer monitoring (interval: {interval}s)")
        
        def signal_handler(signum, frame):
            logger.info("Received interrupt signal, stopping monitoring...")
            self.stop_consumer()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        try:
            while self.running:
                stats = self.get_stats()
                
                if stats.get('running'):
                    logger.info(
                        f"Consumer Status - "
                        f"Consumed: {stats['total_consumed']}, "
                        f"Stored: {stats['total_stored']}, "
                        f"Errors: {stats['total_errors']}, "
                        f"Rate: {stats['current_rate']:.2f} msg/s, "
                        f"Success Rate: {stats['success_rate']:.2%}, "
                        f"Buffer: {stats['buffer_size']}, "
                        f"Uptime: {stats['uptime']:.1f}s"
                    )
                else:
                    logger.warning("Consumer is not running")
                    break
                
                time.sleep(interval)
                
        except Exception as e:
            logger.error(f"Error in monitoring: {e}")
        finally:
            self.stop_consumer()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="IAQ Kafka Consumer Manager")
    parser.add_argument("command", choices=["start", "stop", "status", "monitor"], 
                       help="Command to execute")
    parser.add_argument("--bootstrap-servers", default="localhost:9092",
                       help="Kafka bootstrap servers")
    parser.add_argument("--topic", default="iaq_stream",
                       help="Kafka topic to consume from")
    parser.add_argument("--group-id", default="iaq_consumer_group",
                       help="Consumer group ID")
    parser.add_argument("--batch-size", type=int, default=100,
                       help="Batch size for database inserts")
    parser.add_argument("--batch-timeout", type=float, default=5.0,
                       help="Batch timeout in seconds")
    parser.add_argument("--monitor-interval", type=int, default=10,
                       help="Monitoring interval in seconds")
    
    args = parser.parse_args()
    
    manager = ConsumerManager()
    
    try:
        if args.command == "start":
            manager.start_consumer(
                bootstrap_servers=args.bootstrap_servers,
                topic=args.topic,
                group_id=args.group_id,
                batch_size=args.batch_size,
                batch_timeout=args.batch_timeout
            )
            
            # 持续运行
            logger.info("Consumer is running. Press Ctrl+C to stop.")
            while manager.running:
                time.sleep(1)
                
        elif args.command == "monitor":
            manager.start_consumer(
                bootstrap_servers=args.bootstrap_servers,
                topic=args.topic,
                group_id=args.group_id,
                batch_size=args.batch_size,
                batch_timeout=args.batch_timeout
            )
            manager.monitor(interval=args.monitor_interval)
            
        elif args.command == "status":
            # 这里需要实现从外部检查消费者状态的逻辑
            logger.info("Status check not implemented for external processes")
            
        elif args.command == "stop":
            # 这里需要实现停止外部消费者进程的逻辑
            logger.info("Stop command not implemented for external processes")
            
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    except Exception as e:
        logger.error(f"Error: {e}")
    finally:
        manager.stop_consumer()


if __name__ == "__main__":
    main()