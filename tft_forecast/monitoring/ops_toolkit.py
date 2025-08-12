"""
Operations toolkit
Provides operational and maintenance tools for TFT prediction system
"""

import os
import sys
import json
import logging
import shutil
import subprocess
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import psutil
import psycopg2
import pandas as pd

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from monitoring.system_monitor import SystemMonitor
from monitoring.alert_manager import AlertManager
from prediction.predictor import TFTPredictor

logger = logging.getLogger(__name__)

class SystemBackup:
    """System backup tool"""
    
    def __init__(self, backup_dir: str = "backups"):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(exist_ok=True)
        
    def backup_models(self) -> str:
        """Backup model files"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = self.backup_dir / f"models_backup_{timestamp}"
        backup_path.mkdir(exist_ok=True)
        
        # Backup model-related files
        model_files = [
            "checkpoints/best_model.ckpt",
            "checkpoints/training_dataset.pkl", 
            "checkpoints/validation_dataset.pkl"
        ]
        
        backed_up_files = []
        for file_path in model_files:
            if os.path.exists(file_path):
                dest_path = backup_path / os.path.basename(file_path)
                shutil.copy2(file_path, dest_path)
                backed_up_files.append(file_path)
        
        # Create backup manifest
        manifest = {
            'backup_time': timestamp,
            'backed_up_files': backed_up_files,
            'backup_path': str(backup_path)
        }
        
        with open(backup_path / "backup_manifest.json", 'w') as f:
            json.dump(manifest, f, indent=2)
        
        logger.info(f"Model backup completed: {backup_path}")
        return str(backup_path)
    
    def backup_database(self, db_config: Dict) -> str:
        """Backup database (only prediction tables)"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = self.backup_dir / f"db_backup_{timestamp}"
        backup_path.mkdir(exist_ok=True)
        
        try:
            # Connect to database and export prediction tables
            conn = psycopg2.connect(**db_config)
            
            # Export prediction table data
            tables = ['iaq_predictions_v2']
            for table in tables:
                df = pd.read_sql(f"SELECT * FROM {table}", conn)
                csv_path = backup_path / f"{table}.csv"
                df.to_csv(csv_path, index=False)
                logger.info(f"Exported table {table}: {len(df)} records")
            
            conn.close()
            
            # Create backup manifest
            manifest = {
                'backup_time': timestamp,
                'database_config': {k: v for k, v in db_config.items() if k != 'password'},
                'tables': tables,
                'backup_path': str(backup_path)
            }
            
            with open(backup_path / "db_manifest.json", 'w') as f:
                json.dump(manifest, f, indent=2)
            
            logger.info(f"Database backup completed: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            raise
    
    def list_backups(self) -> List[Dict]:
        """List all backups"""
        backups = []
        
        for backup_dir in self.backup_dir.glob("*_backup_*"):
            if backup_dir.is_dir():
                manifest_path = backup_dir / "backup_manifest.json"
                if manifest_path.exists():
                    with open(manifest_path) as f:
                        manifest = json.load(f)
                    manifest['type'] = 'model' if 'models' in backup_dir.name else 'database'
                    backups.append(manifest)
        
        return sorted(backups, key=lambda x: x['backup_time'], reverse=True)

class SystemCleaner:
    """System cleanup tool"""
    
    def __init__(self):
        self.temp_dirs = ["monitoring_data", "logs", "temp"]
    
    def clean_old_logs(self, days: int = 7) -> Dict[str, Any]:
        """Clean old log files"""
        cutoff_time = datetime.now() - timedelta(days=days)
        cleaned_files = []
        total_size = 0
        
        log_patterns = ["*.log", "*.log.*", "monitoring_*.json"]
        
        for pattern in log_patterns:
            for log_file in Path(".").rglob(pattern):
                if log_file.is_file():
                    mod_time = datetime.fromtimestamp(log_file.stat().st_mtime)
                    if mod_time < cutoff_time:
                        file_size = log_file.stat().st_size
                        log_file.unlink()
                        cleaned_files.append(str(log_file))
                        total_size += file_size
        
        return {
            'cleaned_files_count': len(cleaned_files),
            'cleaned_files': cleaned_files,
            'total_size_mb': total_size / 1024 / 1024,
            'days_threshold': days
        }
    
    def clean_old_backups(self, keep_count: int = 5) -> Dict[str, Any]:
        """Keep the latest N backups, clean others"""
        backup_tool = SystemBackup()
        backups = backup_tool.list_backups()
        
        if len(backups) <= keep_count:
            return {'message': f'Current backup count ({len(backups)}) does not exceed retention count ({keep_count})'}
        
        # Group by type and keep the latest ones
        model_backups = [b for b in backups if b.get('type') == 'model']
        db_backups = [b for b in backups if b.get('type') == 'database']
        
        cleaned_dirs = []
        for backup_group in [model_backups, db_backups]:
            if len(backup_group) > keep_count:
                to_remove = backup_group[keep_count:]
                for backup in to_remove:
                    backup_path = Path(backup['backup_path'])
                    if backup_path.exists():
                        shutil.rmtree(backup_path)
                        cleaned_dirs.append(str(backup_path))
        
        return {
            'cleaned_backup_dirs': cleaned_dirs,
            'removed_count': len(cleaned_dirs),
            'kept_count': keep_count
        }
    
    def clean_temp_files(self) -> Dict[str, Any]:
        """Clean temporary files"""
        cleaned_files = []
        total_size = 0
        
        temp_patterns = ["*.tmp", "*.temp", "*~", ".#*"]
        
        for pattern in temp_patterns:
            for temp_file in Path(".").rglob(pattern):
                if temp_file.is_file():
                    file_size = temp_file.stat().st_size
                    temp_file.unlink()
                    cleaned_files.append(str(temp_file))
                    total_size += file_size
        
        return {
            'cleaned_files_count': len(cleaned_files),
            'total_size_mb': total_size / 1024 / 1024
        }

class SystemDiagnostics:
    """System diagnostics tool"""
    
    def __init__(self, db_config: Dict):
        self.db_config = db_config
    
    def check_system_requirements(self) -> Dict[str, Any]:
        """Check system requirements"""
        results = {}
        
        # Python version check
        python_version = sys.version
        results['python_version'] = {
            'version': python_version,
            'ok': sys.version_info >= (3, 8)
        }
        
        # Required packages check
        required_packages = [
            'torch', 'pytorch_forecasting', 'pandas', 'numpy',
            'psycopg2', 'psutil', 'scikit-learn'
        ]
        
        package_status = {}
        for package in required_packages:
            try:
                __import__(package)
                package_status[package] = {'installed': True, 'error': None}
            except ImportError as e:
                package_status[package] = {'installed': False, 'error': str(e)}
        
        results['packages'] = package_status
        
        # System resources check
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        results['system_resources'] = {
            'memory_gb': memory.total / 1024 / 1024 / 1024,
            'memory_available_gb': memory.available / 1024 / 1024 / 1024,
            'disk_total_gb': disk.total / 1024 / 1024 / 1024,
            'disk_free_gb': disk.free / 1024 / 1024 / 1024,
            'cpu_count': psutil.cpu_count()
        }
        
        return results
    
    def check_model_integrity(self) -> Dict[str, Any]:
        """Check model integrity"""
        results = {}
        
        # Check required files
        required_files = [
            "checkpoints/best_model.ckpt",
            "checkpoints/training_dataset.pkl",
            "checkpoints/validation_dataset.pkl"
        ]
        
        file_status = {}
        for file_path in required_files:
            if os.path.exists(file_path):
                stat = os.stat(file_path)
                file_status[file_path] = {
                    'exists': True,
                    'size_mb': stat.st_size / 1024 / 1024,
                    'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                }
            else:
                file_status[file_path] = {'exists': False}
        
        results['files'] = file_status
        
        # Try to load model
        try:
            from pytorch_forecasting import TemporalFusionTransformer
            model = TemporalFusionTransformer.load_from_checkpoint("checkpoints/best_model.ckpt")
            results['model_loading'] = {'success': True, 'error': None}
        except Exception as e:
            results['model_loading'] = {'success': False, 'error': str(e)}
        
        return results
    
    def check_database_connectivity(self) -> Dict[str, Any]:
        """Check database connectivity"""
        results = {}
        
        try:
            # Basic connection test
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            
            # Check table existence
            cur.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name IN ('iaq_wide_v2', 'iaq_predictions_v2')
            """)
            tables = [row[0] for row in cur.fetchall()]
            
            # Check data volume
            table_counts = {}
            for table in tables:
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                table_counts[table] = cur.fetchone()[0]
            
            conn.close()
            
            results = {
                'connection': {'success': True, 'error': None},
                'tables': {
                    'existing': tables,
                    'counts': table_counts,
                    'missing': [t for t in ['iaq_wide_v2', 'iaq_predictions_v2'] if t not in tables]
                }
            }
            
        except Exception as e:
            results = {
                'connection': {'success': False, 'error': str(e)},
                'tables': {'existing': [], 'counts': {}, 'missing': ['iaq_wide_v2', 'iaq_predictions_v2']}
            }
        
        return results
    
    def run_comprehensive_diagnosis(self) -> Dict[str, Any]:
        """Run comprehensive diagnosis"""
        return {
            'diagnosis_time': datetime.now().isoformat(),
            'system_requirements': self.check_system_requirements(),
            'model_integrity': self.check_model_integrity(),
            'database_connectivity': self.check_database_connectivity()
        }

class OpsToolkit:
    """Main operations toolkit class"""
    
    def __init__(self, db_config: Dict):
        self.db_config = db_config
        self.backup_tool = SystemBackup()
        self.cleaner = SystemCleaner()
        self.diagnostics = SystemDiagnostics(db_config)
        self.system_monitor = SystemMonitor(db_config)
        self.alert_manager = AlertManager()
    
    def health_check(self) -> Dict[str, Any]:
        """System health check"""
        health = self.system_monitor.check_system_health()
        performance = self.system_monitor.measure_prediction_performance()
        
        return {
            'check_time': datetime.now().isoformat(),
            'overall_healthy': health.overall_healthy,
            'system_health': {
                'cpu_usage': health.cpu_usage,
                'memory_usage': health.memory_usage,
                'disk_usage': health.disk_usage,
                'database_status': health.database_status,
                'model_status': health.model_status,
                'prediction_status': health.prediction_status
            },
            'performance': {
                'prediction_latency': performance.prediction_latency,
                'database_query_time': performance.database_query_time,
                'model_inference_time': performance.model_inference_time,
                'memory_peak': performance.memory_peak
            },
            'alerts': {
                'total_alerts': len(self.alert_manager.alerts),
                'active_alerts': len(self.alert_manager.get_active_alerts())
            }
        }
    
    def maintenance_routine(self, full_cleanup: bool = False) -> Dict[str, Any]:
        """Operations maintenance routine"""
        results = {
            'maintenance_time': datetime.now().isoformat(),
            'operations': {}
        }
        
        try:
            # 1. Health check
            results['operations']['health_check'] = self.health_check()
            
            # 2. Clean old logs
            if full_cleanup:
                results['operations']['log_cleanup'] = self.cleaner.clean_old_logs(days=7)
            else:
                results['operations']['log_cleanup'] = self.cleaner.clean_old_logs(days=30)
            
            # 3. Clean temporary files
            results['operations']['temp_cleanup'] = self.cleaner.clean_temp_files()
            
            # 4. Clean old backups (only during full cleanup)
            if full_cleanup:
                results['operations']['backup_cleanup'] = self.cleaner.clean_old_backups(keep_count=3)
            
            # 5. System diagnostics
            results['operations']['diagnostics'] = self.diagnostics.run_comprehensive_diagnosis()
            
            # 6. Clean expired alerts
            self.alert_manager.cleanup_old_alerts()
            results['operations']['alert_cleanup'] = {
                'total_alerts_remaining': len(self.alert_manager.alerts)
            }
            
            results['success'] = True
            
        except Exception as e:
            results['success'] = False
            results['error'] = str(e)
            logger.error(f"Maintenance routine failed: {e}")
        
        return results
    
    def emergency_restart(self) -> Dict[str, Any]:
        """Emergency restart procedure"""
        results = {
            'restart_time': datetime.now().isoformat(),
            'operations': []
        }
        
        try:
            # 1. Backup current state
            model_backup = self.backup_tool.backup_models()
            results['operations'].append(f"Model backup: {model_backup}")
            
            # 2. Clean resources
            cleanup_result = self.cleaner.clean_temp_files()
            results['operations'].append(f"Cleaned temp files: {cleanup_result['cleaned_files_count']} files")
            
            # 3. Check system status
            health = self.health_check()
            results['operations'].append(f"System health: {'Normal' if health['overall_healthy'] else 'Abnormal'}")
            
            results['success'] = True
            results['message'] = "Emergency restart preparation completed, recommend manual service restart"
            
        except Exception as e:
            results['success'] = False
            results['error'] = str(e)
            logger.error(f"Emergency restart failed: {e}")
        
        return results
    
    def run_prediction_test(self) -> Dict[str, Any]:
        """Run prediction test"""
        results = {
            'test_time': datetime.now().isoformat()
        }
        
        try:
            # Create predictor and run test
            predictor = TFTPredictor()
            success = predictor.predict_and_save()
            
            results['prediction_test'] = {
                'success': success,
                'message': 'Prediction test completed' if success else 'Prediction test failed'
            }
            
            # Check prediction results
            if success:
                conn = psycopg2.connect(**self.db_config)
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) FROM iaq_predictions_v2")
                count = cur.fetchone()[0]
                conn.close()
                
                results['prediction_test']['records_count'] = count
            
        except Exception as e:
            results['prediction_test'] = {
                'success': False,
                'error': str(e)
            }
        
        return results
    
    def generate_ops_report(self) -> str:
        """Generate operations report"""
        # Execute maintenance routine
        maintenance_result = self.maintenance_routine()
        
        # Generate report
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("TFT Prediction System Operations Report")
        report_lines.append("=" * 80)
        report_lines.append(f"Report time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # System health status
        health = maintenance_result['operations']['health_check']
        report_lines.append("System Health Status:")
        report_lines.append(f"  Overall status: {'HEALTHY' if health['overall_healthy'] else 'ABNORMAL'}")
        report_lines.append(f"  CPU usage: {health['system_health']['cpu_usage']:.1f}%")
        report_lines.append(f"  Memory usage: {health['system_health']['memory_usage']:.1f}%")
        report_lines.append(f"  Disk usage: {health['system_health']['disk_usage']:.1f}%")
        report_lines.append("")
        
        # Performance metrics
        perf = health['performance']
        report_lines.append("Performance metrics:")
        report_lines.append(f"  Prediction latency: {perf['prediction_latency']:.2f} seconds")
        report_lines.append(f"  Database query time: {perf['database_query_time']:.2f} seconds")
        report_lines.append(f"  Model inference time: {perf['model_inference_time']:.2f} seconds")
        report_lines.append("")
        
        # Cleanup operation results
        if 'log_cleanup' in maintenance_result['operations']:
            cleanup = maintenance_result['operations']['log_cleanup']
            report_lines.append("Cleanup operations:")
            report_lines.append(f"  Cleaned log files: {cleanup['cleaned_files_count']} files")
            report_lines.append(f"  Freed space: {cleanup['total_size_mb']:.2f}MB")
        
        if 'temp_cleanup' in maintenance_result['operations']:
            temp_cleanup = maintenance_result['operations']['temp_cleanup']
            report_lines.append(f"  Cleaned temp files: {temp_cleanup['cleaned_files_count']} files")
        report_lines.append("")
        
        # System diagnostics
        diag = maintenance_result['operations']['diagnostics']
        report_lines.append("System diagnostics:")
        report_lines.append(f"  Python version: {'OK' if diag['system_requirements']['python_version']['ok'] else 'ERROR'}")
        report_lines.append(f"  Model loading: {'OK' if diag['model_integrity']['model_loading']['success'] else 'ERROR'}")
        report_lines.append(f"  Database connection: {'OK' if diag['database_connectivity']['connection']['success'] else 'ERROR'}")
        report_lines.append("")
        
        # Alert status
        alerts = health['alerts']
        report_lines.append("Alert Status:")
        report_lines.append(f"  Total alerts: {alerts['total_alerts']}")
        report_lines.append(f"  Active alerts: {alerts['active_alerts']}")
        report_lines.append("")
        
        report_lines.append("=" * 80)
        
        # Save report
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"monitoring_data/ops_report_{timestamp}.txt"
        os.makedirs("monitoring_data", exist_ok=True)
        
        report_content = "\n".join(report_lines)
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        logger.info(f"Operations report saved: {report_file}")
        return report_content

# Command line tool
def main():
    """Command line main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="TFT prediction system operations tool")
    parser.add_argument('command', choices=[
        'health', 'maintenance', 'cleanup', 'backup', 'diagnosis', 
        'restart', 'test', 'report'
    ], help='Operations command')
    parser.add_argument('--full', action='store_true', help='Full operation mode')
    
    args = parser.parse_args()
    
    # Database configuration
    db_config = {
        'host': 'localhost',
        'port': 5433,
        'database': 'app',
        'user': 'postgres',
        'password': 'changethis'
    }
    
    # Create operations tool
    ops = OpsToolkit(db_config)
    
    if args.command == 'health':
        result = ops.health_check()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.command == 'maintenance':
        result = ops.maintenance_routine(full_cleanup=args.full)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.command == 'cleanup':
        cleaner = ops.cleaner
        results = {}
        results['logs'] = cleaner.clean_old_logs(days=7 if args.full else 30)
        results['temp'] = cleaner.clean_temp_files()
        if args.full:
            results['backups'] = cleaner.clean_old_backups()
        print(json.dumps(results, indent=2, ensure_ascii=False))
        
    elif args.command == 'backup':
        backup = ops.backup_tool
        results = {}
        results['models'] = backup.backup_models()
        results['database'] = backup.backup_database(db_config)
        print(json.dumps(results, indent=2, ensure_ascii=False))
        
    elif args.command == 'diagnosis':
        result = ops.diagnostics.run_comprehensive_diagnosis()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.command == 'restart':
        result = ops.emergency_restart()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.command == 'test':
        result = ops.run_prediction_test()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    elif args.command == 'report':
        report = ops.generate_ops_report()
        print(report)

if __name__ == "__main__":
    main()