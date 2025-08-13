"""
TFT system daily maintenance Airflow DAG
Responsible for regular system maintenance and health checks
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

# Add project path
TFT_PROJECT_PATH = Variable.get("TFT_PROJECT_PATH", default_var="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast")
sys.path.append(TFT_PROJECT_PATH)

logger = logging.getLogger(__name__)

# DAG default parameters
default_args = {
    'owner': 'tft-ops',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=10),
    'execution_timeout': timedelta(hours=1),
    'email': ['ops@yourcompany.com']  # configure actual email
}

# Create DAG
dag = DAG(
    'tft_daily_maintenance',
    default_args=default_args,
    description='TFT system daily maintenance tasks',
    schedule_interval='0 2 * * *',  # Run at 2 AM daily
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'maintenance', 'ops']
)

def daily_health_check(**context):
    """Daily health check"""
    try:
        from monitoring.ops_toolkit import OpsToolkit
        
        # Database configuration
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        ops = OpsToolkit(db_config)
        
        # Execute health check
        health_result = ops.health_check()
        
        # Check key indicators
        if not health_result['overall_healthy']:
            logger.error(f"System health check failed: {health_result}")
            # Don't throw exception, allow maintenance tasks to continue
        
        logger.info(f"Daily health check completed: system status {'Normal' if health_result['overall_healthy'] else 'Abnormal'}")
        
        # Push result to XCom
        context['task_instance'].xcom_push(key='health_result', value=health_result)
        
        return health_result['overall_healthy']
        
    except Exception as e:
        logger.error(f"Daily health check failed: {e}")
        return False

def backup_system(**context):
    """System backup"""
    try:
        from monitoring.ops_toolkit import SystemBackup
        
        # Database configuration
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        backup_tool = SystemBackup()
        
        # Backup model files
        model_backup_path = backup_tool.backup_models()
        logger.info(f"Model backup completed: {model_backup_path}")
        
        # Backup database (weekdays only)
        weekday = datetime.now().weekday()
        if weekday < 5:  # Monday to Friday
            db_backup_path = backup_tool.backup_database(db_config)
            logger.info(f"Database backup completed: {db_backup_path}")
        else:
            db_backup_path = "Weekend database backup skipped"
            logger.info("Weekend database backup skipped")
        
        # Push backup paths to XCom
        context['task_instance'].xcom_push(key='model_backup_path', value=model_backup_path)
        context['task_instance'].xcom_push(key='db_backup_path', value=db_backup_path)
        
        return True
        
    except Exception as e:
        logger.error(f"System backup failed: {e}")
        return False

def cleanup_system(**context):
    """System cleanup"""
    try:
        from monitoring.ops_toolkit import SystemCleaner
        
        cleaner = SystemCleaner()
        cleanup_results = {}
        
        # clean old logs (keep 30 days)
        log_cleanup = cleaner.clean_old_logs(days=30)
        cleanup_results['logs'] = log_cleanup
        logger.info(f"Log cleanup: deleted {log_cleanup['cleaned_files_count']} files, released {log_cleanup['total_size_mb']:.2f}MB")
        
        # clean temp files
        temp_cleanup = cleaner.clean_temp_files()
        cleanup_results['temp_files'] = temp_cleanup
        logger.info(f"Temp file cleanup: deleted {temp_cleanup['cleaned_files_count']} files")
        
        # clean old backups (keep 5)
        backup_cleanup = cleaner.clean_old_backups(keep_count=5)
        cleanup_results['old_backups'] = backup_cleanup
        logger.info(f"Old backup cleanup: deleted {backup_cleanup.get('removed_count', 0)} old backups")
        
        # push cleanup results to XCom
        context['task_instance'].xcom_push(key='cleanup_results', value=cleanup_results)
        
        return True
        
    except Exception as e:
        logger.error(f"System cleanup failed: {e}")
        return False

def run_system_diagnostics(**context):
    """Run system diagnostics"""
    try:
        from monitoring.ops_toolkit import SystemDiagnostics
        
        # Database configuration
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        diagnostics = SystemDiagnostics(db_config)
        
        # run comprehensive diagnosis
        diag_result = diagnostics.run_comprehensive_diagnosis()
        
        # check critical issues
        critical_issues = []
        
        # check python version
        if not diag_result['system_requirements']['python_version']['ok']:
            critical_issues.append("Python version not compatible")
        
        # check model loading
        if not diag_result['model_integrity']['model_loading']['success']:
            critical_issues.append("Model loading failed")
        
        # check database connection
        if not diag_result['database_connectivity']['connection']['success']:
            critical_issues.append("Database connection failed")
        
        if critical_issues:
            logger.error(f"System diagnostics found critical issues: {critical_issues}")
        else:
            logger.info("System diagnostics passed, all components are normal")
        
        # push diagnostics results to XCom
        context['task_instance'].xcom_push(key='diagnostics_result', value=diag_result)
        context['task_instance'].xcom_push(key='critical_issues', value=critical_issues)
        
        return len(critical_issues) == 0
        
    except Exception as e:
        logger.error(f"System diagnostics failed: {e}")
        return False

def generate_maintenance_report(**context):
    """Generate maintenance report"""
    try:
        from monitoring.ops_toolkit import OpsToolkit
        
        # Database configuration
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        ops = OpsToolkit(db_config)
        
        # generate maintenance report
        report = ops.generate_ops_report()
        
        logger.info("Maintenance report generated")
        logger.info("Report content:")
        logger.info(report)
        
        # push report to XCom
        context['task_instance'].xcom_push(key='maintenance_report', value=report)
        
        return True
        
    except Exception as e:
        logger.error(f"Generate maintenance report failed: {e}")
        return False

def check_model_performance(**context):
    """Check model performance"""
    try:
        from monitoring.model_manager import ModelManager
        
        model_manager = ModelManager()
        
        # get best model performance
        best_model_info = model_manager.get_best_model()
        
        if best_model_info:
            performance = best_model_info.get('performance', {})
            logger.info(f"Current best model performance: MAPE={performance.get('mape', 'N/A')}")
            
            # check if performance is down
            mape = performance.get('mape')
            if mape and mape > 30:  # MAPE > 30% is considered performance down
                logger.warning(f"Model performance down: MAPE {mape}% > 30%")
        else:
            logger.warning("No model performance information found")
        
        # push model information to XCom
        context['task_instance'].xcom_push(key='model_performance', value=best_model_info)
        
        return True
        
    except Exception as e:
        logger.error(f"Check model performance failed: {e}")
        return False

def send_maintenance_summary(**context):
    """Send maintenance summary"""
    try:
        # get results from XCom
        ti = context['task_instance']
        
        health_result = ti.xcom_pull(task_ids='daily_health_check', key='health_result')
        backup_paths = {
            'model': ti.xcom_pull(task_ids='backup_system', key='model_backup_path'),
            'database': ti.xcom_pull(task_ids='backup_system', key='db_backup_path')
        }
        cleanup_results = ti.xcom_pull(task_ids='cleanup_system', key='cleanup_results')
        critical_issues = ti.xcom_pull(task_ids='run_system_diagnostics', key='critical_issues') or []
        
        # build summary message
        message_lines = [
            "TFT system daily maintenance summary",
            "=" * 40,
            f"Maintenance time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"System health: {' Normal' if health_result and health_result.get('overall_healthy') else ' Abnormal'}",
            "",
            "Backup status:",
            f"  Model backup: {'Completed' if backup_paths.get('model') else 'Failed'}",
            f"  Database backup: {'Completed' if backup_paths.get('database') and 'skipped' not in str(backup_paths.get('database')).lower() else 'Skipped'}",
            "",
            "Cleanup results:",
        ]
        
        if cleanup_results:
            log_cleanup = cleanup_results.get('logs', {})
            temp_cleanup = cleanup_results.get('temp_files', {})
            message_lines.extend([
                f"  Log cleanup: {log_cleanup.get('cleaned_files_count', 0)} files",
                f"  Temp file cleanup: {temp_cleanup.get('cleaned_files_count', 0)} files"
            ])
        
        message_lines.extend([
            "",
            f"Critical issues: {len(critical_issues)}"
        ])
        
        if critical_issues:
            for issue in critical_issues:
                message_lines.append(f"  WARNING {issue}")
        
        message_lines.extend([
            "",
            "Maintenance tasks completed."
        ])
        
        message = "\n".join(message_lines)
        
        logger.info("Daily maintenance summary:")
        logger.info(message)
        
        # here can integrate email, Slack, etc.
        
        return True
        
    except Exception as e:
        logger.error(f"Send maintenance summary failed: {e}")
        return False

# define tasks

# 1. daily health check
task_health_check = PythonOperator(
    task_id='daily_health_check',
    python_callable=daily_health_check,
    dag=dag
)

# 2. system backup
task_backup = PythonOperator(
    task_id='backup_system',
    python_callable=backup_system,
    dag=dag
)

# 3. system cleanup
task_cleanup = PythonOperator(
    task_id='cleanup_system',
    python_callable=cleanup_system,
    dag=dag
)

# 4. system diagnostics
task_diagnostics = PythonOperator(
    task_id='run_system_diagnostics',
    python_callable=run_system_diagnostics,
    dag=dag
)

# 5. model performance check
task_model_check = PythonOperator(
    task_id='check_model_performance',
    python_callable=check_model_performance,
    dag=dag
)

# 6. generate maintenance report
task_report = PythonOperator(
    task_id='generate_maintenance_report',
    python_callable=generate_maintenance_report,
    dag=dag
)

# 7. send maintenance summary
task_summary = PythonOperator(
    task_id='send_maintenance_summary',
    python_callable=send_maintenance_summary,
    trigger_rule='all_done',  # even if some tasks fail, send summary
    dag=dag
)

# 8. disk space check (Bash task)
task_disk_check = BashOperator(
    task_id='check_disk_space',
    bash_command='df -h && echo "Disk space check completed"',
    dag=dag
)

# define task dependencies

# run main maintenance tasks in parallel
task_health_check >> [task_backup, task_cleanup, task_diagnostics, task_model_check]

# disk space check can be done independently
task_disk_check

# after all maintenance tasks are completed, generate report
[task_backup, task_cleanup, task_diagnostics, task_model_check, task_disk_check] >> task_report

# finally send summary
task_report >> task_summary