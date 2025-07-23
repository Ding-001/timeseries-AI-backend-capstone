"""
运维工具集
提供TFT预测系统的运维操作和维护工具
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

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from monitoring.system_monitor import SystemMonitor
from monitoring.alert_manager import AlertManager
from prediction.predictor import TFTPredictor

logger = logging.getLogger(__name__)

class SystemBackup:
    """系统备份工具"""
    
    def __init__(self, backup_dir: str = "backups"):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(exist_ok=True)
        
    def backup_models(self) -> str:
        """备份模型文件"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = self.backup_dir / f"models_backup_{timestamp}"
        backup_path.mkdir(exist_ok=True)
        
        # 备份模型相关文件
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
        
        # 创建备份清单
        manifest = {
            'backup_time': timestamp,
            'backed_up_files': backed_up_files,
            'backup_path': str(backup_path)
        }
        
        with open(backup_path / "backup_manifest.json", 'w') as f:
            json.dump(manifest, f, indent=2)
        
        logger.info(f"模型备份完成: {backup_path}")
        return str(backup_path)
    
    def backup_database(self, db_config: Dict) -> str:
        """备份数据库（仅备份预测表）"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = self.backup_dir / f"db_backup_{timestamp}"
        backup_path.mkdir(exist_ok=True)
        
        try:
            # 连接数据库并导出预测表
            conn = psycopg2.connect(**db_config)
            
            # 导出预测表数据
            tables = ['iaq_predictions_v2']
            for table in tables:
                df = pd.read_sql(f"SELECT * FROM {table}", conn)
                csv_path = backup_path / f"{table}.csv"
                df.to_csv(csv_path, index=False)
                logger.info(f"导出表 {table}: {len(df)} 条记录")
            
            conn.close()
            
            # 创建备份清单
            manifest = {
                'backup_time': timestamp,
                'database_config': {k: v for k, v in db_config.items() if k != 'password'},
                'tables': tables,
                'backup_path': str(backup_path)
            }
            
            with open(backup_path / "db_manifest.json", 'w') as f:
                json.dump(manifest, f, indent=2)
            
            logger.info(f"数据库备份完成: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"数据库备份失败: {e}")
            raise
    
    def list_backups(self) -> List[Dict]:
        """列出所有备份"""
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
    """系统清理工具"""
    
    def __init__(self):
        self.temp_dirs = ["monitoring_data", "logs", "temp"]
    
    def clean_old_logs(self, days: int = 7) -> Dict[str, Any]:
        """清理旧日志文件"""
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
        """保留最新的N个备份，清理其他"""
        backup_tool = SystemBackup()
        backups = backup_tool.list_backups()
        
        if len(backups) <= keep_count:
            return {'message': f'当前备份数量 ({len(backups)}) 不超过保留数量 ({keep_count})'}
        
        # 按类型分组并保留最新的几个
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
        """清理临时文件"""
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
    """系统诊断工具"""
    
    def __init__(self, db_config: Dict):
        self.db_config = db_config
    
    def check_system_requirements(self) -> Dict[str, Any]:
        """检查系统要求"""
        results = {}
        
        # Python版本检查
        python_version = sys.version
        results['python_version'] = {
            'version': python_version,
            'ok': sys.version_info >= (3, 8)
        }
        
        # 必要包检查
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
        
        # 系统资源检查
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
        """检查模型完整性"""
        results = {}
        
        # 检查必要文件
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
        
        # 尝试加载模型
        try:
            from pytorch_forecasting import TemporalFusionTransformer
            model = TemporalFusionTransformer.load_from_checkpoint("checkpoints/best_model.ckpt")
            results['model_loading'] = {'success': True, 'error': None}
        except Exception as e:
            results['model_loading'] = {'success': False, 'error': str(e)}
        
        return results
    
    def check_database_connectivity(self) -> Dict[str, Any]:
        """检查数据库连接性"""
        results = {}
        
        try:
            # 基本连接测试
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            
            # 检查表存在性
            cur.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name IN ('iaq_wide_v2', 'iaq_predictions_v2')
            """)
            tables = [row[0] for row in cur.fetchall()]
            
            # 检查数据量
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
        """运行综合诊断"""
        return {
            'diagnosis_time': datetime.now().isoformat(),
            'system_requirements': self.check_system_requirements(),
            'model_integrity': self.check_model_integrity(),
            'database_connectivity': self.check_database_connectivity()
        }

class OpsToolkit:
    """运维工具集主类"""
    
    def __init__(self, db_config: Dict):
        self.db_config = db_config
        self.backup_tool = SystemBackup()
        self.cleaner = SystemCleaner()
        self.diagnostics = SystemDiagnostics(db_config)
        self.system_monitor = SystemMonitor(db_config)
        self.alert_manager = AlertManager()
    
    def health_check(self) -> Dict[str, Any]:
        """系统健康检查"""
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
        """运维维护例程"""
        results = {
            'maintenance_time': datetime.now().isoformat(),
            'operations': {}
        }
        
        try:
            # 1. 健康检查
            results['operations']['health_check'] = self.health_check()
            
            # 2. 清理旧日志
            if full_cleanup:
                results['operations']['log_cleanup'] = self.cleaner.clean_old_logs(days=7)
            else:
                results['operations']['log_cleanup'] = self.cleaner.clean_old_logs(days=30)
            
            # 3. 清理临时文件
            results['operations']['temp_cleanup'] = self.cleaner.clean_temp_files()
            
            # 4. 清理旧备份（仅完整清理时）
            if full_cleanup:
                results['operations']['backup_cleanup'] = self.cleaner.clean_old_backups(keep_count=3)
            
            # 5. 系统诊断
            results['operations']['diagnostics'] = self.diagnostics.run_comprehensive_diagnosis()
            
            # 6. 清理过期警报
            self.alert_manager.cleanup_old_alerts()
            results['operations']['alert_cleanup'] = {
                'total_alerts_remaining': len(self.alert_manager.alerts)
            }
            
            results['success'] = True
            
        except Exception as e:
            results['success'] = False
            results['error'] = str(e)
            logger.error(f"维护例程失败: {e}")
        
        return results
    
    def emergency_restart(self) -> Dict[str, Any]:
        """紧急重启程序"""
        results = {
            'restart_time': datetime.now().isoformat(),
            'operations': []
        }
        
        try:
            # 1. 备份当前状态
            model_backup = self.backup_tool.backup_models()
            results['operations'].append(f"模型备份: {model_backup}")
            
            # 2. 清理资源
            cleanup_result = self.cleaner.clean_temp_files()
            results['operations'].append(f"清理临时文件: {cleanup_result['cleaned_files_count']}个")
            
            # 3. 检查系统状态
            health = self.health_check()
            results['operations'].append(f"系统健康: {'正常' if health['overall_healthy'] else '异常'}")
            
            results['success'] = True
            results['message'] = "紧急重启准备完成，建议手动重启服务"
            
        except Exception as e:
            results['success'] = False
            results['error'] = str(e)
            logger.error(f"紧急重启失败: {e}")
        
        return results
    
    def run_prediction_test(self) -> Dict[str, Any]:
        """运行预测测试"""
        results = {
            'test_time': datetime.now().isoformat()
        }
        
        try:
            # 创建预测器并运行测试
            predictor = TFTPredictor()
            success = predictor.predict_and_save()
            
            results['prediction_test'] = {
                'success': success,
                'message': '预测测试完成' if success else '预测测试失败'
            }
            
            # 检查预测结果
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
        """生成运维报告"""
        # 执行维护例程
        maintenance_result = self.maintenance_routine()
        
        # 生成报告
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("TFT预测系统运维报告")
        report_lines.append("=" * 80)
        report_lines.append(f"报告时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # 系统健康状态
        health = maintenance_result['operations']['health_check']
        report_lines.append("🏥 系统健康状态:")
        report_lines.append(f"  总体状态: {'🟢 健康' if health['overall_healthy'] else '🔴 异常'}")
        report_lines.append(f"  CPU使用率: {health['system_health']['cpu_usage']:.1f}%")
        report_lines.append(f"  内存使用率: {health['system_health']['memory_usage']:.1f}%")
        report_lines.append(f"  磁盘使用率: {health['system_health']['disk_usage']:.1f}%")
        report_lines.append("")
        
        # 性能指标
        perf = health['performance']
        report_lines.append("⚡ 性能指标:")
        report_lines.append(f"  预测延迟: {perf['prediction_latency']:.2f}秒")
        report_lines.append(f"  数据库查询: {perf['database_query_time']:.2f}秒")
        report_lines.append(f"  模型推理: {perf['model_inference_time']:.2f}秒")
        report_lines.append("")
        
        # 清理操作结果
        if 'log_cleanup' in maintenance_result['operations']:
            cleanup = maintenance_result['operations']['log_cleanup']
            report_lines.append("🧹 清理操作:")
            report_lines.append(f"  清理日志文件: {cleanup['cleaned_files_count']}个")
            report_lines.append(f"  释放空间: {cleanup['total_size_mb']:.2f}MB")
        
        if 'temp_cleanup' in maintenance_result['operations']:
            temp_cleanup = maintenance_result['operations']['temp_cleanup']
            report_lines.append(f"  清理临时文件: {temp_cleanup['cleaned_files_count']}个")
        report_lines.append("")
        
        # 系统诊断
        diag = maintenance_result['operations']['diagnostics']
        report_lines.append("🔍 系统诊断:")
        report_lines.append(f"  Python版本: {'✅' if diag['system_requirements']['python_version']['ok'] else '❌'}")
        report_lines.append(f"  模型加载: {'✅' if diag['model_integrity']['model_loading']['success'] else '❌'}")
        report_lines.append(f"  数据库连接: {'✅' if diag['database_connectivity']['connection']['success'] else '❌'}")
        report_lines.append("")
        
        # 警报状态
        alerts = health['alerts']
        report_lines.append("🚨 警报状态:")
        report_lines.append(f"  总警报数: {alerts['total_alerts']}")
        report_lines.append(f"  活跃警报: {alerts['active_alerts']}")
        report_lines.append("")
        
        report_lines.append("=" * 80)
        
        # 保存报告
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"monitoring_data/ops_report_{timestamp}.txt"
        os.makedirs("monitoring_data", exist_ok=True)
        
        report_content = "\n".join(report_lines)
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        logger.info(f"运维报告已保存: {report_file}")
        return report_content

# 命令行工具
def main():
    """命令行主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="TFT预测系统运维工具")
    parser.add_argument('command', choices=[
        'health', 'maintenance', 'cleanup', 'backup', 'diagnosis', 
        'restart', 'test', 'report'
    ], help='运维命令')
    parser.add_argument('--full', action='store_true', help='完整操作模式')
    
    args = parser.parse_args()
    
    # 数据库配置
    db_config = {
        'host': 'localhost',
        'port': 5433,
        'database': 'app',
        'user': 'postgres',
        'password': 'changethis'
    }
    
    # 创建运维工具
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