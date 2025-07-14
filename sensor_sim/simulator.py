import time
import signal
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import threading
from pathlib import Path

from data_loader import DataLoader
from kafka_producer import IAQKafkaProducer

logger = logging.getLogger(__name__)


class SensorSimulator:
    """
    传感器数据模拟器
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.running = False
        self.paused = False
        self.current_loop = 0
        
        # 初始化组件
        worksheets = config['simulation'].get('worksheets', [])
        self.data_loader = DataLoader(
            data_path=config['simulation']['data_path'],
            worksheets=worksheets
        )
        self.kafka_producer = IAQKafkaProducer(
            bootstrap_servers=config['kafka']['bootstrap_servers'],
            topic=config['kafka']['topic']
        )
        
        # 统计信息
        self.total_sent = 0
        self.start_time = None
        self.last_stats_time = time.time()
        self.stats_interval = config.get('logging', {}).get('stats_interval', 10)
        
        # 信号处理
        self._setup_signal_handlers()
        
        # 统计线程
        self.stats_thread = None
        self.stats_thread_running = False
    
    def _setup_signal_handlers(self) -> None:
        """设置信号处理器"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down gracefully...")
            self.stop()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def start(self) -> None:
        """启动模拟器"""
        if self.running:
            logger.warning("Simulator is already running")
            return
        
        logger.info("Starting sensor simulator...")
        self.running = True
        self.start_time = time.time()
        
        # 加载数据
        self.data_loader.load_data()
        data_count = self.data_loader.get_data_count()
        time_range = self.data_loader.get_time_range()
        
        logger.info(f"Loaded {data_count} data points")
        logger.info(f"Time range: {time_range[0]} to {time_range[1]}")
        
        # 启动统计线程
        self._start_stats_thread()
        
        # 开始模拟
        self._run_simulation()
    
    def _start_stats_thread(self) -> None:
        """启动统计线程"""
        self.stats_thread_running = True
        self.stats_thread = threading.Thread(target=self._stats_worker, daemon=True)
        self.stats_thread.start()
    
    def _stats_worker(self) -> None:
        """统计线程工作函数"""
        while self.stats_thread_running and self.running:
            time.sleep(self.stats_interval)
            if self.running:
                self._print_stats()
    
    def _run_simulation(self) -> None:
        """运行模拟"""
        acceleration_factor = self.config['simulation']['acceleration_factor']
        loop_forever = self.config['simulation']['loop_forever']
        batch_size = self.config['simulation']['batch_size']
        
        try:
            while self.running:
                self.current_loop += 1
                logger.info(f"Starting simulation loop {self.current_loop}")
                
                # 获取数据迭代器
                data_iterator = self.data_loader.get_data_iterator()
                
                prev_timestamp = None
                batch_data = []
                
                for data in data_iterator:
                    if not self.running:
                        break
                    
                    # 暂停检查
                    while self.paused and self.running:
                        time.sleep(0.1)
                    
                    # 计算时间延迟
                    if prev_timestamp is not None:
                        current_timestamp = data.get('Timeslot')
                        if current_timestamp and prev_timestamp:
                            time_delta = self._calculate_time_delta(
                                prev_timestamp, current_timestamp, acceleration_factor
                            )
                            if time_delta > 0:
                                time.sleep(time_delta)
                    
                    # 批量处理
                    if batch_size > 1:
                        batch_data.append(data)
                        if len(batch_data) >= batch_size:
                            self._send_batch(batch_data)
                            batch_data = []
                    else:
                        self._send_single_data(data)
                    
                    prev_timestamp = data.get('Timeslot')
                
                # 发送剩余的批量数据
                if batch_data:
                    self._send_batch(batch_data)
                
                logger.info(f"Completed simulation loop {self.current_loop}")
                
                # 检查是否需要循环
                if not loop_forever:
                    break
                
                # 循环间隔
                if self.running:
                    time.sleep(1)
                    
        except Exception as e:
            logger.error(f"Error in simulation: {e}")
            raise
        finally:
            self.stop()
    
    def _calculate_time_delta(self, prev_time, current_time, acceleration_factor: float) -> float:
        """
        计算时间间隔
        
        Args:
            prev_time: 上一个时间点
            current_time: 当前时间点
            acceleration_factor: 加速因子
            
        Returns:
            float: 睡眠时间（秒）
        """
        try:
            if hasattr(prev_time, 'timestamp') and hasattr(current_time, 'timestamp'):
                # pandas Timestamp
                delta_seconds = (current_time - prev_time).total_seconds()
            elif isinstance(prev_time, datetime) and isinstance(current_time, datetime):
                # datetime对象
                delta_seconds = (current_time - prev_time).total_seconds()
            else:
                # 字符串或其他格式
                return 0
            
            return max(0, delta_seconds / acceleration_factor)
            
        except Exception as e:
            logger.warning(f"Error calculating time delta: {e}")
            return 0
    
    def _send_single_data(self, data: Dict[str, Any]) -> None:
        """发送单条数据"""
        key = data.get('SpaceIdentifier', '')
        if self.kafka_producer.send_data(data, key):
            self.total_sent += 1
    
    def _send_batch(self, batch_data: list) -> None:
        """发送批量数据"""
        success_count = self.kafka_producer.send_batch(
            batch_data,
            key_func=lambda x: x.get('SpaceIdentifier', '')
        )
        self.total_sent += success_count
    
    def _print_stats(self) -> None:
        """打印统计信息"""
        current_time = time.time()
        elapsed_time = current_time - self.start_time if self.start_time else 0
        
        # 计算TPS
        time_since_last_stats = current_time - self.last_stats_time
        if time_since_last_stats > 0:
            recent_sent = self.total_sent - getattr(self, '_last_total_sent', 0)
            current_tps = recent_sent / time_since_last_stats
        else:
            current_tps = 0
        
        # 获取Kafka统计
        kafka_stats = self.kafka_producer.get_stats()
        
        # 最新时间戳
        latest_timestamp = getattr(self, '_latest_timestamp', 'N/A')
        
        stats_msg = (
            f"Loop: {self.current_loop} | "
            f"Sent: {self.total_sent} | "
            f"TPS: {current_tps:.2f} | "
            f"Success Rate: {kafka_stats['success_rate']:.2%} | "
            f"Latest TS: {latest_timestamp} | "
            f"Runtime: {elapsed_time:.1f}s"
        )
        
        logger.info(stats_msg)
        
        # 更新上次统计
        self.last_stats_time = current_time
        self._last_total_sent = self.total_sent
    
    def pause(self) -> None:
        """暂停模拟"""
        self.paused = True
        logger.info("Simulator paused")
    
    def resume(self) -> None:
        """恢复模拟"""
        self.paused = False
        logger.info("Simulator resumed")
    
    def stop(self) -> None:
        """停止模拟器"""
        if not self.running:
            return
        
        logger.info("Stopping sensor simulator...")
        self.running = False
        self.paused = False
        
        # 停止统计线程
        self.stats_thread_running = False
        if self.stats_thread:
            self.stats_thread.join(timeout=5)
        
        # 刷新和关闭Kafka生产者
        self.kafka_producer.flush()
        self.kafka_producer.close()
        
        # 最终统计
        self._print_final_stats()
        
        logger.info("Sensor simulator stopped")
    
    def _print_final_stats(self) -> None:
        """打印最终统计"""
        if not self.start_time:
            return
        
        elapsed_time = time.time() - self.start_time
        avg_tps = self.total_sent / elapsed_time if elapsed_time > 0 else 0
        kafka_stats = self.kafka_producer.get_stats()
        
        final_stats = (
            f"Final Statistics:\n"
            f"  Total Sent: {self.total_sent}\n"
            f"  Total Failed: {kafka_stats['failed_count']}\n"
            f"  Success Rate: {kafka_stats['success_rate']:.2%}\n"
            f"  Average TPS: {avg_tps:.2f}\n"
            f"  Total Runtime: {elapsed_time:.1f}s\n"
            f"  Loops Completed: {self.current_loop}"
        )
        
        logger.info(final_stats)
    
    def get_status(self) -> Dict[str, Any]:
        """获取当前状态"""
        return {
            'running': self.running,
            'paused': self.paused,
            'current_loop': self.current_loop,
            'total_sent': self.total_sent,
            'kafka_stats': self.kafka_producer.get_stats(),
            'uptime': time.time() - self.start_time if self.start_time else 0
        }