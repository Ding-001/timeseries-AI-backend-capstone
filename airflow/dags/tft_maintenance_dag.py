"""
TFT系统每日维护 Airflow DAG
负责系统的定期维护和健康检查
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.models import Variable
import logging
import os
import sys
import json

# 添加项目路径 - 使用相对路径确保团队协作
import os
import sys
from pathlib import Path

# 获取当前DAG文件的目录
dag_dir = Path(__file__).resolve().parent
# 向上两级找到项目根目录，然后定位到tft_forecast
project_root = dag_dir.parent.parent
tft_project_path = project_root / "tft_forecast"

# 添加到Python路径
if str(tft_project_path) not in sys.path:
    sys.path.append(str(tft_project_path))

logger = logging.getLogger(__name__)

# DAG默认参数
default_args = {
    'owner': 'tft-ops',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=10),
    'execution_timeout': timedelta(hours=1),
    'email': ['ops@yourcompany.com']  # 配置实际邮箱
}

# 创建DAG
dag = DAG(
    'tft_daily_maintenance',
    default_args=default_args,
    description='TFT系统每日维护任务',
    schedule_interval='0 2 * * *',  # 每天凌晨2点运行
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'maintenance', 'ops']
)

def daily_health_check(**context):
    """每日健康检查"""
    try:
        from monitoring.ops_toolkit import OpsToolkit
        
        # 数据库配置
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        ops = OpsToolkit(db_config)
        
        # 执行健康检查
        health_result = ops.health_check()
        
        # 检查关键指标
        if not health_result['overall_healthy']:
            logger.error(f"系统健康检查失败: {health_result}")
            # 不抛出异常，允许维护任务继续
        
        logger.info(f"每日健康检查完成: 系统状态 {'正常' if health_result['overall_healthy'] else '异常'}")
        
        # 推送结果到XCom
        context['task_instance'].xcom_push(key='health_result', value=health_result)
        
        return health_result['overall_healthy']
        
    except Exception as e:
        logger.error(f"每日健康检查失败: {e}")
        return False

def backup_system(**context):
    """系统备份"""
    try:
        from monitoring.ops_toolkit import SystemBackup
        
        # 数据库配置
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        backup_tool = SystemBackup()
        
        # 备份模型文件
        model_backup_path = backup_tool.backup_models()
        logger.info(f"模型备份完成: {model_backup_path}")
        
        # 备份数据库（仅限工作日）
        weekday = datetime.now().weekday()
        if weekday < 5:  # 周一到周五
            db_backup_path = backup_tool.backup_database(db_config)
            logger.info(f"数据库备份完成: {db_backup_path}")
        else:
            db_backup_path = "周末跳过数据库备份"
            logger.info("周末跳过数据库备份")
        
        # 推送备份路径到XCom
        context['task_instance'].xcom_push(key='model_backup_path', value=model_backup_path)
        context['task_instance'].xcom_push(key='db_backup_path', value=db_backup_path)
        
        return True
        
    except Exception as e:
        logger.error(f"系统备份失败: {e}")
        return False

def cleanup_system(**context):
    """系统清理"""
    try:
        from monitoring.ops_toolkit import SystemCleaner
        
        cleaner = SystemCleaner()
        cleanup_results = {}
        
        # 清理旧日志（保留30天）
        log_cleanup = cleaner.clean_old_logs(days=30)
        cleanup_results['logs'] = log_cleanup
        logger.info(f"日志清理: 删除 {log_cleanup['cleaned_files_count']} 个文件，释放 {log_cleanup['total_size_mb']:.2f}MB")
        
        # 清理临时文件
        temp_cleanup = cleaner.clean_temp_files()
        cleanup_results['temp_files'] = temp_cleanup
        logger.info(f"临时文件清理: 删除 {temp_cleanup['cleaned_files_count']} 个文件")
        
        # 清理旧备份（保留5个）
        backup_cleanup = cleaner.clean_old_backups(keep_count=5)
        cleanup_results['old_backups'] = backup_cleanup
        logger.info(f"旧备份清理: 删除 {backup_cleanup.get('removed_count', 0)} 个旧备份")
        
        # 推送清理结果到XCom
        context['task_instance'].xcom_push(key='cleanup_results', value=cleanup_results)
        
        return True
        
    except Exception as e:
        logger.error(f"系统清理失败: {e}")
        return False

def run_system_diagnostics(**context):
    """运行系统诊断"""
    try:
        from monitoring.ops_toolkit import SystemDiagnostics
        
        # 数据库配置
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        diagnostics = SystemDiagnostics(db_config)
        
        # 运行综合诊断
        diag_result = diagnostics.run_comprehensive_diagnosis()
        
        # 检查关键问题
        critical_issues = []
        
        # 检查Python版本
        if not diag_result['system_requirements']['python_version']['ok']:
            critical_issues.append("Python版本不兼容")
        
        # 检查模型加载
        if not diag_result['model_integrity']['model_loading']['success']:
            critical_issues.append("模型加载失败")
        
        # 检查数据库连接
        if not diag_result['database_connectivity']['connection']['success']:
            critical_issues.append("数据库连接失败")
        
        if critical_issues:
            logger.error(f"系统诊断发现关键问题: {critical_issues}")
        else:
            logger.info("系统诊断通过，所有组件正常")
        
        # 推送诊断结果到XCom
        context['task_instance'].xcom_push(key='diagnostics_result', value=diag_result)
        context['task_instance'].xcom_push(key='critical_issues', value=critical_issues)
        
        return len(critical_issues) == 0
        
    except Exception as e:
        logger.error(f"系统诊断失败: {e}")
        return False

def generate_maintenance_report(**context):
    """生成维护报告"""
    try:
        from monitoring.ops_toolkit import OpsToolkit
        
        # 数据库配置
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        ops = OpsToolkit(db_config)
        
        # 生成运维报告
        report = ops.generate_ops_report()
        
        logger.info("维护报告生成完成")
        logger.info("报告内容:")
        logger.info(report)
        
        # 推送报告到XCom
        context['task_instance'].xcom_push(key='maintenance_report', value=report)
        
        return True
        
    except Exception as e:
        logger.error(f"生成维护报告失败: {e}")
        return False

def check_model_performance(**context):
    """检查模型性能"""
    try:
        from monitoring.model_manager import ModelManager
        
        model_manager = ModelManager()
        
        # 获取最佳模型性能
        best_model_info = model_manager.get_best_model()
        
        if best_model_info:
            performance = best_model_info.get('performance', {})
            logger.info(f"当前最佳模型性能: MAPE={performance.get('mape', 'N/A')}")
            
            # 检查性能是否下降
            mape = performance.get('mape')
            if mape and mape > 30:  # MAPE > 30% 认为性能下降
                logger.warning(f"模型性能下降: MAPE {mape}% > 30%")
        else:
            logger.warning("没有找到模型性能信息")
        
        # 推送模型信息到XCom
        context['task_instance'].xcom_push(key='model_performance', value=best_model_info)
        
        return True
        
    except Exception as e:
        logger.error(f"检查模型性能失败: {e}")
        return False

def send_maintenance_summary(**context):
    """发送维护摘要"""
    try:
        # 从XCom获取各任务结果
        ti = context['task_instance']
        
        health_result = ti.xcom_pull(task_ids='daily_health_check', key='health_result')
        backup_paths = {
            'model': ti.xcom_pull(task_ids='backup_system', key='model_backup_path'),
            'database': ti.xcom_pull(task_ids='backup_system', key='db_backup_path')
        }
        cleanup_results = ti.xcom_pull(task_ids='cleanup_system', key='cleanup_results')
        critical_issues = ti.xcom_pull(task_ids='run_system_diagnostics', key='critical_issues') or []
        
        # 构建摘要消息
        message_lines = [
            "TFT系统每日维护摘要",
            "=" * 40,
            f"维护时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"系统健康: {'🟢 正常' if health_result and health_result.get('overall_healthy') else '🔴 异常'}",
            "",
            "备份状态:",
            f"  模型备份: {'✅ 完成' if backup_paths.get('model') else '❌ 失败'}",
            f"  数据库备份: {'✅ 完成' if backup_paths.get('database') and '跳过' not in str(backup_paths.get('database')) else '⏭️ 跳过'}",
            "",
            "清理结果:",
        ]
        
        if cleanup_results:
            log_cleanup = cleanup_results.get('logs', {})
            temp_cleanup = cleanup_results.get('temp_files', {})
            message_lines.extend([
                f"  日志清理: {log_cleanup.get('cleaned_files_count', 0)} 个文件",
                f"  临时文件: {temp_cleanup.get('cleaned_files_count', 0)} 个文件"
            ])
        
        message_lines.extend([
            "",
            f"关键问题: {len(critical_issues)} 个"
        ])
        
        if critical_issues:
            for issue in critical_issues:
                message_lines.append(f"  ⚠️ {issue}")
        
        message_lines.extend([
            "",
            "维护任务已完成。"
        ])
        
        message = "\n".join(message_lines)
        
        logger.info("每日维护摘要:")
        logger.info(message)
        
        # 这里可以集成邮件、Slack等通知方式
        
        return True
        
    except Exception as e:
        logger.error(f"发送维护摘要失败: {e}")
        return False

# 定义任务

# 1. 每日健康检查
task_health_check = PythonOperator(
    task_id='daily_health_check',
    python_callable=daily_health_check,
    dag=dag
)

# 2. 系统备份
task_backup = PythonOperator(
    task_id='backup_system',
    python_callable=backup_system,
    dag=dag
)

# 3. 系统清理
task_cleanup = PythonOperator(
    task_id='cleanup_system',
    python_callable=cleanup_system,
    dag=dag
)

# 4. 系统诊断
task_diagnostics = PythonOperator(
    task_id='run_system_diagnostics',
    python_callable=run_system_diagnostics,
    dag=dag
)

# 5. 模型性能检查
task_model_check = PythonOperator(
    task_id='check_model_performance',
    python_callable=check_model_performance,
    dag=dag
)

# 6. 生成维护报告
task_report = PythonOperator(
    task_id='generate_maintenance_report',
    python_callable=generate_maintenance_report,
    dag=dag
)

# 7. 发送维护摘要
task_summary = PythonOperator(
    task_id='send_maintenance_summary',
    python_callable=send_maintenance_summary,
    trigger_rule='all_done',  # 即使部分任务失败也要发送摘要
    dag=dag
)

# 8. 磁盘空间检查（Bash任务）
task_disk_check = BashOperator(
    task_id='check_disk_space',
    bash_command='df -h && echo "磁盘空间检查完成"',
    dag=dag
)

# 定义任务依赖关系

# 并行执行主要维护任务
task_health_check >> [task_backup, task_cleanup, task_diagnostics, task_model_check]

# 磁盘空间检查可以独立进行
task_disk_check

# 所有维护任务完成后生成报告
[task_backup, task_cleanup, task_diagnostics, task_model_check, task_disk_check] >> task_report

# 最后发送摘要
task_report >> task_summary