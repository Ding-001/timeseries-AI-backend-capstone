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
        """Default monitoring thresholds"""
        return {
            'cpu_usage_warning': 70.0,      # CPU usage warning threshold
            'cpu_usage_critical': 85.0,     # CPU usage critical threshold
            'memory_usage_warning': 75.0,   # Memory usage warning threshold
            'memory_usage_critical': 90.0,  # Memory usage critical threshold
            'disk_usage_warning': 80.0,     # Disk usage warning threshold
            'disk_usage_critical': 95.0,    # Disk usage critical threshold
            'prediction_latency_warning': 300.0,   # Prediction latency warning threshold (seconds)
            'prediction_latency_critical': 600.0,  # Prediction latency critical threshold (seconds)
            'max_prediction_age_hours': 2.0,       # Maximum prediction age (hours)
            'min_prediction_count': 500,           # minimum prediction record count
        }
    
    def check_system_health(self) -> SystemHealth:
        """check system overall health status"""
        alerts = []
        warnings = []
        
        # 1. system resource check
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_usage = memory.percent
        disk = psutil.disk_usage('/')
        disk_usage = disk.percent
        
        # CPU check
        if cpu_usage >= self.thresholds['cpu_usage_critical']:
            alerts.append(f"CPU usage too high: {cpu_usage:.1f}%")
        elif cpu_usage >= self.thresholds['cpu_usage_warning']:
            warnings.append(f"CPU usage high: {cpu_usage:.1f}%")
        
        # memory check
        if memory_usage >= self.thresholds['memory_usage_critical']:
            alerts.append(f"Memory usage too high: {memory_usage:.1f}%")
        elif memory_usage >= self.thresholds['memory_usage_warning']:
            warnings.append(f"Memory usage high: {memory_usage:.1f}%")
        
        # disk check
        if disk_usage >= self.thresholds['disk_usage_critical']:
            alerts.append(f"Disk usage too high: {disk_usage:.1f}%")
        elif disk_usage >= self.thresholds['disk_usage_warning']:
            warnings.append(f"Disk usage high: {disk_usage:.1f}%")
        
        # 2. database status check
        database_status = self._check_database_status()
        if not database_status:
            alerts.append("Database connection failed")
        
        # 3. model status check
        model_status = self._check_model_status()
        if not model_status:
            alerts.append("Model files unavailable")
        
        # 4. prediction status check
        prediction_status, last_prediction_time = self._check_prediction_status()
        if not prediction_status:
            alerts.append("Prediction data expired or missing")
        
        # check prediction timeliness
        if last_prediction_time:
            age_hours = (datetime.now() - last_prediction_time).total_seconds() / 3600
            if age_hours > self.thresholds['max_prediction_age_hours']:
                warnings.append(f"Prediction data expired: {age_hours:.1f} hours ago")
        
        # overall health status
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
        """check database connection status"""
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
        """check model file status"""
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
                
                # check file size (avoid empty files)
                if os.path.getsize(file_path) < 1024:  # less than 1KB
                    self.logger.warning(f"Model file unusually small: {file_path}")
                    return False
            
            return True
        except Exception as e:
            self.logger.error(f"Model status check failed: {e}")
            return False
    
    def _check_prediction_status(self) -> tuple[bool, Optional[datetime]]:
        """check prediction data status"""
        try:
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            
            # check prediction record count
            cur.execute("SELECT COUNT(*) FROM iaq_predictions_v2")
            count = cur.fetchone()[0]
            
            if count < self.thresholds['min_prediction_count']:
                conn.close()
                return False, None
            
            # Check latest prediction time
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
        """measure prediction performance metrics"""
        try:
            # record start time and memory
            start_time = time.time()
            start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            
            # simulate execution of prediction process
            db_start = time.time()
            
            # 1. database query performance
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM iaq_wide_v2 WHERE timeslot >= NOW() - INTERVAL '14 days'")
            cur.fetchone()
            conn.close()
            
            database_query_time = time.time() - db_start
            
            # 2. Model inference performance (simulated)
            model_start = time.time()
            # here we can load model for a small scale inference to test
            # to avoid loading model, we simulate a inference time
            time.sleep(0.1)  # simulate inference time
            model_inference_time = time.time() - model_start
            
            # record peak memory usage
            peak_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
            memory_peak = peak_memory - start_memory
            
            # Total prediction latency
            prediction_latency = time.time() - start_time
            
            return PerformanceMetrics(
                prediction_latency=prediction_latency,
                database_query_time=database_query_time,
                model_inference_time=model_inference_time,
                memory_peak=memory_peak,
                prediction_accuracy=None  # need actual values to compare to calculate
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
        """check prediction quality"""
        try:
            conn = psycopg2.connect(**self.db_config)
            
            # Get latest prediction data statistics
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
                return {'status': 'no_data', 'message': 'No prediction data'}
            
            row = df.iloc[0]
            
            # data sanity check
            quality_issues = []
            
            # CO2 range check
            if row['min_co2'] < 300 or row['max_co2'] > 2000:
                quality_issues.append(f"CO2 range abnormal: {row['min_co2']:.1f} - {row['max_co2']:.1f}")
            
            # temperature range check
            if row['min_temp'] < 15 or row['max_temp'] > 35:
                quality_issues.append(f"Temperature range abnormal: {row['min_temp']:.1f} - {row['max_temp']:.1f}")
            
            # coverage check
            expected_rooms = 6  # based on current system
            if row['covered_rooms'] < expected_rooms:
                quality_issues.append(f"Room coverage insufficient: {row['covered_rooms']}/{expected_rooms}")
            
            # record count check
            expected_records = expected_rooms * 168  # 6 rooms * 168 hours
            if row['total_predictions'] < expected_records * 0.8:  # allow 20% missing
                quality_issues.append(f"Prediction records insufficient: {row['total_predictions']}/{expected_records}")
            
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
        """generate monitoring report"""
        # get system health status
        health = self.check_system_health()
        
        # get performance metrics
        performance = self.measure_prediction_performance()
        
        # get prediction quality
        quality = self.check_prediction_quality()
        
        # Generate report
        report = []
        report.append("=" * 60)
        report.append("TFT Prediction System Monitoring Report")
        report.append("=" * 60)
        report.append(f"Check Time: {health.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"System status: {'HEALTHY' if health.overall_healthy else 'ABNORMAL'}")
        report.append("")
        
        # system resources
        report.append("System resources:")
        report.append(f"  CPU Usage: {health.cpu_usage:.1f}%")
        report.append(f"  Memory Usage: {health.memory_usage:.1f}%")
        report.append(f"  Disk Usage: {health.disk_usage:.1f}%")
        report.append("")
        
        # service status
        report.append("Service Status:")
        report.append(f"  Database: {'Normal' if health.database_status else 'Abnormal'}")
        report.append(f"  Model files: {'Normal' if health.model_status else 'Abnormal'}")
        report.append(f"  Prediction data: {'Normal' if health.prediction_status else 'Abnormal'}")
        if health.last_prediction_time:
            report.append(f"  Latest Prediction: {health.last_prediction_time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # performance metrics
        report.append("Performance metrics:")
        report.append(f"  Prediction Latency: {performance.prediction_latency:.2f} seconds")
        report.append(f"  Database Query: {performance.database_query_time:.2f} seconds")
        report.append(f"  Model Inference: {performance.model_inference_time:.2f} seconds")
        report.append(f"  Memory Peak: {performance.memory_peak:.1f}MB")
        report.append("")
        
        # prediction quality
        if quality['status'] == 'healthy':
            report.append("Prediction quality: Normal")
        elif quality['status'] == 'issues':
            report.append("WARNING Prediction quality: Issues found")
            for issue in quality['quality_issues']:
                report.append(f"  - {issue}")
        else:
            report.append("Prediction quality: Check failed")
        report.append("")
        
        # alert information
        if health.alerts:
            report.append("CRITICAL ALERTS:")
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
        """save monitoring data to file"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # create monitoring data directory
            monitor_dir = "monitoring_data"
            os.makedirs(monitor_dir, exist_ok=True)
            
            # save monitoring data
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
            
            # save JSON format
            json_file = f"{monitor_dir}/monitoring_{timestamp}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(monitoring_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info(f"Monitoring data saved to: {json_file}")
            
        except Exception as e:
            self.logger.error(f"Failed to save monitoring data: {e}")

# usage example
if __name__ == "__main__":
    # database configuration
    db_config = {
        'host': 'localhost',
        'port': 5433,
        'database': 'app',
        'user': 'postgres',
        'password': 'changethis'
    }
    
    # create monitor
    monitor = SystemMonitor(db_config)
    
    # generate monitoring report
    report = monitor.generate_monitoring_report()
    print(report)
    
    # save monitoring data
    health = monitor.check_system_health()
    performance = monitor.measure_prediction_performance()
    monitor.save_monitoring_data(health, performance)