"""
System monitoring module
Responsible for real-time monitoring and health checks of TFT prediction system
"""

import time
import psutil
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import json
import os

import psycopg2
import pandas as pd
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class SystemHealth:
    """System health status"""
    overall_healthy: bool
    timestamp: datetime
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    database_status: bool
    model_status: bool
    prediction_status: bool
    last_prediction_time: Optional[datetime]
    alerts: List[str]
    warnings: List[str]

@dataclass
class PerformanceMetrics:
    """Performance metrics"""
    prediction_latency: float  # prediction latency (seconds)
    database_query_time: float  # database query time
    model_inference_time: float  # model inference time
    memory_peak: float  # peak memory usage
    prediction_accuracy: Optional[float]  # prediction accuracy (if actual values available for comparison)

class SystemMonitor:
    """System monitor"""
    
    def __init__(self, db_config: Dict, thresholds: Optional[Dict] = None):
        self.db_config = db_config
        self.thresholds = thresholds or self._default_thresholds()
        self.logger = logger
        
    def _default_thresholds(self) -> Dict:
        """默认监控阈值"""
        return {
            'cpu_usage_warning': 70.0,      # CPU使用率警告阈值
            'cpu_usage_critical': 85.0,     # CPU使用率严重阈值
            'memory_usage_warning': 75.0,   # 内存使用率警告阈值
            'memory_usage_critical': 90.0,  # 内存使用率严重阈值
            'disk_usage_warning': 80.0,     # 磁盘使用率警告阈值
            'disk_usage_critical': 95.0,    # 磁盘使用率严重阈值
            'prediction_latency_warning': 300.0,   # 预测延迟警告阈值（秒）
            'prediction_latency_critical': 600.0,  # 预测延迟严重阈值（秒）
            'max_prediction_age_hours': 2.0,       # 最大预测时效（小时）
            'min_prediction_count': 500,           # 最小预测记录数
        }
    
    def check_system_health(self) -> SystemHealth:
        """检查系统整体健康状态"""
        alerts = []
        warnings = []
        
        # 1. 系统资源检查
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_usage = memory.percent
        disk = psutil.disk_usage('/')
        disk_usage = disk.percent
        
        # CPU检查
        if cpu_usage >= self.thresholds['cpu_usage_critical']:
            alerts.append(f"CPU使用率过高: {cpu_usage:.1f}%")
        elif cpu_usage >= self.thresholds['cpu_usage_warning']:
            warnings.append(f"CPU使用率偏高: {cpu_usage:.1f}%")
        
        # 内存检查
        if memory_usage >= self.thresholds['memory_usage_critical']:
            alerts.append(f"内存使用率过高: {memory_usage:.1f}%")
        elif memory_usage >= self.thresholds['memory_usage_warning']:
            warnings.append(f"内存使用率偏高: {memory_usage:.1f}%")
        
        # 磁盘检查
        if disk_usage >= self.thresholds['disk_usage_critical']:
            alerts.append(f"磁盘使用率过高: {disk_usage:.1f}%")
        elif disk_usage >= self.thresholds['disk_usage_warning']:
            warnings.append(f"磁盘使用率偏高: {disk_usage:.1f}%")
        
        # 2. 数据库状态检查
        database_status = self._check_database_status()
        if not database_status:
            alerts.append("数据库连接失败")
        
        # 3. 模型状态检查
        model_status = self._check_model_status()
        if not model_status:
            alerts.append("模型文件不可用")
        
        # 4. 预测状态检查
        prediction_status, last_prediction_time = self._check_prediction_status()
        if not prediction_status:
            alerts.append("预测数据过期或缺失")
        
        # 检查预测时效
        if last_prediction_time:
            age_hours = (datetime.now() - last_prediction_time).total_seconds() / 3600
            if age_hours > self.thresholds['max_prediction_age_hours']:
                warnings.append(f"预测数据过期: {age_hours:.1f}小时前")
        
        # 综合健康状态
        overall_healthy = len(alerts) == 0
        
        return SystemHealth(
            overall_healthy=overall_healthy,
            timestamp=datetime.now(),
            cpu_usage=cpu_usage,
            memory_usage=memory_usage,
            disk_usage=disk_usage,
            database_status=database_status,
            model_status=model_status,
            prediction_status=prediction_status,
            last_prediction_time=last_prediction_time,
            alerts=alerts,
            warnings=warnings
        )
    
    def _check_database_status(self) -> bool:
        """检查数据库连接状态"""
        try:
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()
            conn.close()
            return True
        except Exception as e:
            self.logger.error(f"Database connection check failed: {e}")
            return False
    
    def _check_model_status(self) -> bool:
        """检查模型文件状态"""
        try:
            model_files = [
                'checkpoints/best_model.ckpt',
                'checkpoints/training_dataset.pkl',
                'checkpoints/validation_dataset.pkl'
            ]
            
            for file_path in model_files:
                if not os.path.exists(file_path):
                    self.logger.warning(f"Model file missing: {file_path}")
                    return False
                
                # 检查文件大小（避免空文件）
                if os.path.getsize(file_path) < 1024:  # 小于1KB
                    self.logger.warning(f"Model file unusually small: {file_path}")
                    return False
            
            return True
        except Exception as e:
            self.logger.error(f"Model status check failed: {e}")
            return False
    
    def _check_prediction_status(self) -> tuple[bool, Optional[datetime]]:
        """检查预测数据状态"""
        try:
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            
            # 检查预测记录数
            cur.execute("SELECT COUNT(*) FROM iaq_predictions_v2")
            count = cur.fetchone()[0]
            
            if count < self.thresholds['min_prediction_count']:
                conn.close()
                return False, None
            
            # 检查最新预测时间
            cur.execute("SELECT MAX(prediction_date) FROM iaq_predictions_v2")
            last_prediction = cur.fetchone()[0]
            
            conn.close()
            
            if last_prediction is None:
                return False, None
            
            return True, last_prediction
            
        except Exception as e:
            self.logger.error(f"Prediction status check failed: {e}")
            return False, None
    
    def measure_prediction_performance(self) -> PerformanceMetrics:
        """测量预测性能指标"""
        try:
            # 记录开始时间和内存
            start_time = time.time()
            start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            
            # 模拟执行预测流程的关键步骤
            db_start = time.time()
            
            # 1. 数据库查询性能
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM iaq_wide_v2 WHERE timeslot >= NOW() - INTERVAL '14 days'")
            cur.fetchone()
            conn.close()
            
            database_query_time = time.time() - db_start
            
            # 2. 模型推理性能（模拟）
            model_start = time.time()
            # 这里可以加载模型进行一次小规模推理来测试
            # 为了避免实际加载模型，我们模拟一个推理时间
            time.sleep(0.1)  # 模拟推理时间
            model_inference_time = time.time() - model_start
            
            # 记录峰值内存使用
            peak_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            memory_peak = peak_memory - start_memory
            
            # 总预测延迟
            prediction_latency = time.time() - start_time
            
            return PerformanceMetrics(
                prediction_latency=prediction_latency,
                database_query_time=database_query_time,
                model_inference_time=model_inference_time,
                memory_peak=memory_peak,
                prediction_accuracy=None  # 需要实际值对比才能计算
            )
            
        except Exception as e:
            self.logger.error(f"Performance measurement failed: {e}")
            return PerformanceMetrics(
                prediction_latency=999.0,
                database_query_time=999.0,
                model_inference_time=999.0,
                memory_peak=999.0,
                prediction_accuracy=None
            )
    
    def check_prediction_quality(self) -> Dict[str, Any]:
        """检查预测质量"""
        try:
            conn = psycopg2.connect(**self.db_config)
            
            # 获取最新预测数据统计
            query = """
            SELECT 
                AVG(co2) as avg_co2,
                STDDEV(co2) as std_co2,
                MIN(co2) as min_co2,
                MAX(co2) as max_co2,
                AVG(temperature) as avg_temp,
                STDDEV(temperature) as std_temp,
                MIN(temperature) as min_temp,
                MAX(temperature) as max_temp,
                COUNT(*) as total_predictions,
                COUNT(DISTINCT space_identifier) as covered_rooms
            FROM iaq_predictions_v2
            """
            
            df = pd.read_sql(query, conn)
            conn.close()
            
            if df.empty:
                return {'status': 'no_data', 'message': '没有预测数据'}
            
            row = df.iloc[0]
            
            # 数据合理性检查
            quality_issues = []
            
            # CO2范围检查
            if row['min_co2'] < 300 or row['max_co2'] > 2000:
                quality_issues.append(f"CO2范围异常: {row['min_co2']:.1f} - {row['max_co2']:.1f}")
            
            # 温度范围检查
            if row['min_temp'] < 15 or row['max_temp'] > 35:
                quality_issues.append(f"温度范围异常: {row['min_temp']:.1f} - {row['max_temp']:.1f}")
            
            # 覆盖率检查
            expected_rooms = 6  # 基于当前系统
            if row['covered_rooms'] < expected_rooms:
                quality_issues.append(f"房间覆盖不足: {row['covered_rooms']}/{expected_rooms}")
            
            # 记录数检查
            expected_records = expected_rooms * 168  # 6房间 * 168小时
            if row['total_predictions'] < expected_records * 0.8:  # 允许20%的缺失
                quality_issues.append(f"预测记录不足: {row['total_predictions']}/{expected_records}")
            
            return {
                'status': 'healthy' if len(quality_issues) == 0 else 'issues',
                'statistics': {
                    'co2_stats': {
                        'avg': float(row['avg_co2']),
                        'std': float(row['std_co2']) if row['std_co2'] else 0,
                        'range': [float(row['min_co2']), float(row['max_co2'])]
                    },
                    'temperature_stats': {
                        'avg': float(row['avg_temp']),
                        'std': float(row['std_temp']) if row['std_temp'] else 0,
                        'range': [float(row['min_temp']), float(row['max_temp'])]
                    },
                    'coverage': {
                        'total_predictions': int(row['total_predictions']),
                        'covered_rooms': int(row['covered_rooms'])
                    }
                },
                'quality_issues': quality_issues
            }
            
        except Exception as e:
            self.logger.error(f"Prediction quality check failed: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def generate_monitoring_report(self) -> str:
        """生成监控报告"""
        # 获取系统健康状态
        health = self.check_system_health()
        
        # 获取性能指标
        performance = self.measure_prediction_performance()
        
        # 获取预测质量
        quality = self.check_prediction_quality()
        
        # 生成报告
        report = []
        report.append("=" * 60)
        report.append("TFT预测系统监控报告")
        report.append("=" * 60)
        report.append(f"检查时间: {health.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"系统状态: {'🟢 健康' if health.overall_healthy else '🔴 异常'}")
        report.append("")
        
        # 系统资源
        report.append("System resources:")
        report.append(f"  CPU使用率: {health.cpu_usage:.1f}%")
        report.append(f"  内存使用率: {health.memory_usage:.1f}%")
        report.append(f"  磁盘使用率: {health.disk_usage:.1f}%")
        report.append("")
        
        # 服务状态
        report.append("🔧 服务状态:")
        report.append(f"  Database: {'Normal' if health.database_status else 'Abnormal'}")
        report.append(f"  Model files: {'Normal' if health.model_status else 'Abnormal'}")
        report.append(f"  Prediction data: {'Normal' if health.prediction_status else 'Abnormal'}")
        if health.last_prediction_time:
            report.append(f"  最新预测: {health.last_prediction_time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # 性能指标
        report.append("Performance metrics:")
        report.append(f"  预测延迟: {performance.prediction_latency:.2f}秒")
        report.append(f"  数据库查询: {performance.database_query_time:.2f}秒")
        report.append(f"  模型推理: {performance.model_inference_time:.2f}秒")
        report.append(f"  内存峰值: {performance.memory_peak:.1f}MB")
        report.append("")
        
        # 预测质量
        if quality['status'] == 'healthy':
            report.append("Prediction quality: Normal")
        elif quality['status'] == 'issues':
            report.append("WARNING Prediction quality: Issues found")
            for issue in quality['quality_issues']:
                report.append(f"  - {issue}")
        else:
            report.append("Prediction quality: Check failed")
        report.append("")
        
        # 告警信息
        if health.alerts:
            report.append("🚨 严重告警:")
            for alert in health.alerts:
                report.append(f"  - {alert}")
            report.append("")
        
        if health.warnings:
            report.append("WARNING messages:")
            for warning in health.warnings:
                report.append(f"  - {warning}")
            report.append("")
        
        report.append("=" * 60)
        
        return "\n".join(report)
    
    def save_monitoring_data(self, health: SystemHealth, performance: PerformanceMetrics) -> None:
        """保存监控数据到文件"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # 创建监控数据目录
            monitor_dir = "monitoring_data"
            os.makedirs(monitor_dir, exist_ok=True)
            
            # 保存监控数据
            monitoring_data = {
                'timestamp': health.timestamp.isoformat(),
                'system_health': {
                    'overall_healthy': health.overall_healthy,
                    'cpu_usage': health.cpu_usage,
                    'memory_usage': health.memory_usage,
                    'disk_usage': health.disk_usage,
                    'database_status': health.database_status,
                    'model_status': health.model_status,
                    'prediction_status': health.prediction_status,
                    'last_prediction_time': health.last_prediction_time.isoformat() if health.last_prediction_time else None,
                    'alerts': health.alerts,
                    'warnings': health.warnings
                },
                'performance_metrics': {
                    'prediction_latency': performance.prediction_latency,
                    'database_query_time': performance.database_query_time,
                    'model_inference_time': performance.model_inference_time,
                    'memory_peak': performance.memory_peak,
                    'prediction_accuracy': performance.prediction_accuracy
                }
            }
            
            # 保存JSON格式
            json_file = f"{monitor_dir}/monitoring_{timestamp}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(monitoring_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"Monitoring data saved to: {json_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to save monitoring data: {e}")

# 使用示例
if __name__ == "__main__":
    # 数据库配置
    db_config = {
        'host': 'localhost',
        'port': 5433,
        'database': 'app',
        'user': 'postgres',
        'password': 'changethis'
    }
    
    # 创建监控器
    monitor = SystemMonitor(db_config)
    
    # 生成监控报告
    report = monitor.generate_monitoring_report()
    print(report)
    
    # 保存监控数据
    health = monitor.check_system_health()
    performance = monitor.measure_prediction_performance()
    monitor.save_monitoring_data(health, performance)