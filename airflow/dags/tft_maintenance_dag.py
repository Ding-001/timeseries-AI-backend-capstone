"""
TFT system daily maintenance Airflow DAG
responsible for system maintenance and health check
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

# add project path - use relative path to ensure team collaboration
import os
import sys
from pathlib import Path

# get current DAG file directory
dag_dir = Path(__file__).resolve().parent
# find project root directory, then locate tft_forecast
project_root = dag_dir.parent.parent
tft_project_path = project_root / "tft_forecast"

# add to Python path
if str(tft_project_path) not in sys.path:
    sys.path.append(str(tft_project_path))

logger = logging.getLogger(__name__)

# DAG default arguments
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

# create DAG
dag = DAG(
    'tft_daily_maintenance',
    default_args=default_args,
    description='TFT system daily maintenance tasks',
    schedule_interval='0 2 * * *',  # run every day at 2am
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'maintenance', 'ops']
)


def daily_health_check(**context):
    """daily health check"""
    try:
        from monitoring.ops_toolkit import OpsToolkit

        # database configuration
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }

        ops = OpsToolkit(db_config)

        # execute health check
        health_result = ops.health_check()

        # check key metrics
        if not health_result['overall_healthy']:
            logger.error(f"system health check failed: {health_result}")
            # do not raise exception, allow maintenance tasks to continue

        logger.info(
            f"daily health check completed: system status {'normal' if health_result['overall_healthy'] else 'abnormal'}")

        # push result to XCom
        context['task_instance'].xcom_push(
            key='health_result', value=health_result)

        return health_result['overall_healthy']

    except Exception as e:
        logger.error(f"daily health check failed: {e}")
        return False


def backup_system(**context):
    """system backup"""
    try:
        from monitoring.ops_toolkit import SystemBackup

        # database configuration
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }

        backup_tool = SystemBackup()

        # backup model files
        model_backup_path = backup_tool.backup_models()
        logger.info(f"model backup completed: {model_backup_path}")

        # backup database (only on weekdays)
        weekday = datetime.now().weekday()
        if weekday < 5:  # Monday to Friday
            db_backup_path = backup_tool.backup_database(db_config)
            logger.info(f"database backup completed: {db_backup_path}")
        else:
            db_backup_path = "weekend skip database backup"
            logger.info("weekend skip database backup")

        # push backup path to XCom
        context['task_instance'].xcom_push(
            key='model_backup_path', value=model_backup_path)
        context['task_instance'].xcom_push(
            key='db_backup_path', value=db_backup_path)

        return True

    except Exception as e:
        logger.error(f"system backup failed: {e}")
        return False


def cleanup_system(**context):
    """system cleanup"""
    try:
        from monitoring.ops_toolkit import SystemCleaner

        cleaner = SystemCleaner()
        cleanup_results = {}

        # clean old logs (keep 30 days)
        log_cleanup = cleaner.clean_old_logs(days=30)
        cleanup_results['logs'] = log_cleanup
        logger.info(
            f"log cleanup: delete {log_cleanup['cleaned_files_count']} files, release {log_cleanup['total_size_mb']:.2f}MB")

        # clean temporary files
        temp_cleanup = cleaner.clean_temp_files()
        cleanup_results['temp_files'] = temp_cleanup
        logger.info(
            f"temporary file cleanup: delete {temp_cleanup['cleaned_files_count']} files")

        # clean old backups (keep 5)
        backup_cleanup = cleaner.clean_old_backups(keep_count=5)
        cleanup_results['old_backups'] = backup_cleanup
        logger.info(
            f"old backup cleanup: delete {backup_cleanup.get('removed_count', 0)} old backups")

        # push cleanup result to XCom
        context['task_instance'].xcom_push(
            key='cleanup_results', value=cleanup_results)

        return True

    except Exception as e:
        logger.error(f"system cleanup failed: {e}")
        return False


def run_system_diagnostics(**context):
    """run system diagnostics"""
    try:
        from monitoring.ops_toolkit import SystemDiagnostics

        # database configuration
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

        # check key issues
        critical_issues = []

        # check Python version
        if not diag_result['system_requirements']['python_version']['ok']:
            critical_issues.append("Python version incompatible")

        # check model loading
        if not diag_result['model_integrity']['model_loading']['success']:
            critical_issues.append("model loading failed")

        # check database connection
        if not diag_result['database_connectivity']['connection']['success']:
            critical_issues.append("database connection failed")

        if critical_issues:
            logger.error(
                f"system diagnostics found key issues: {critical_issues}")
        else:
            logger.info("system diagnostics passed, all components normal")

        # push diagnostics result to XCom
        context['task_instance'].xcom_push(
            key='diagnostics_result', value=diag_result)
        context['task_instance'].xcom_push(
            key='critical_issues', value=critical_issues)

        return len(critical_issues) == 0

    except Exception as e:
        logger.error(f"system diagnostics failed: {e}")
        return False


def generate_maintenance_report(**context):
    """generate maintenance report"""
    try:
        from monitoring.ops_toolkit import OpsToolkit

        # database configuration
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

        logger.info("maintenance report generated")
        logger.info("report content:")
        logger.info(report)

        # push report to XCom
        context['task_instance'].xcom_push(
            key='maintenance_report', value=report)

        return True

    except Exception as e:
        logger.error(f"generate maintenance report failed: {e}")
        return False


def check_model_performance(**context):
    """check model performance"""
    try:
        from monitoring.model_manager import ModelManager

        model_manager = ModelManager()

        # get best model performance
        best_model_info = model_manager.get_best_model()

        if best_model_info:
            performance = best_model_info.get('performance', {})
            logger.info(
                f"current best model performance: MAPE={performance.get('mape', 'N/A')}")

            # check performance
            mape = performance.get('mape')
            if mape and mape > 30:  # MAPE > 30% is considered performance decrease
                logger.warning(
                    f"model performance decreased: MAPE {mape}% > 30%")
        else:
            logger.warning("no model performance information found")

        # push model information to XCom
        context['task_instance'].xcom_push(
            key='model_performance', value=best_model_info)

        return True

    except Exception as e:
        logger.error(f"check model performance failed: {e}")
        return False


def send_maintenance_summary(**context):
    """send maintenance summary"""
    try:
        # get results from XCom
        ti = context['task_instance']

        health_result = ti.xcom_pull(
            task_ids='daily_health_check', key='health_result')
        backup_paths = {
            'model': ti.xcom_pull(task_ids='backup_system', key='model_backup_path'),
            'database': ti.xcom_pull(task_ids='backup_system', key='db_backup_path')
        }
        cleanup_results = ti.xcom_pull(
            task_ids='cleanup_system', key='cleanup_results')
        critical_issues = ti.xcom_pull(
            task_ids='run_system_diagnostics', key='critical_issues') or []

        # construct summary message
        message_lines = [
            "TFT System Daily Maintenance Summary",
            "=" * 40,
            f"Maintenance Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"System Health: {'Normal' if health_result and health_result.get('overall_healthy') else 'Abnormal'}",
            "",
            "Backup Status:",
            f"  Model Backup: {'Completed' if backup_paths.get('model') else 'Failed'}",
            f"  Database Backup: {'Completed' if backup_paths.get('database') and 'skipped' not in str(backup_paths.get('database')) else 'Skipped'}",
            "",
            "Cleanup Results:",
        ]

        if cleanup_results:
            log_cleanup = cleanup_results.get('logs', {})
            temp_cleanup = cleanup_results.get('temp_files', {})
            message_lines.extend([
                f"  Log Cleanup: {log_cleanup.get('cleaned_files_count', 0)} files",
                f"  Temp Files: {temp_cleanup.get('cleaned_files_count', 0)} files"
            ])

        message_lines.extend([
            "",
            f"Critical Issues: {len(critical_issues)} found"
        ])

        if critical_issues:
            for issue in critical_issues:
                message_lines.append(f"  Warning: {issue}")

        message_lines.extend([
            "",
            "maintenance tasks completed."
        ])

        message = "\n".join(message_lines)

        logger.info("daily maintenance summary:")
        logger.info(message)

        # here can integrate email, Slack, etc. notification

        return True

    except Exception as e:
        logger.error(f"send maintenance summary failed: {e}")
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

# parallel execution of main maintenance tasks
task_health_check >> [task_backup, task_cleanup,
                      task_diagnostics, task_model_check]

# disk space check can be done independently
task_disk_check

# generate report after all maintenance tasks
[task_backup, task_cleanup, task_diagnostics,
    task_model_check, task_disk_check] >> task_report

# send summary at the end
task_report >> task_summary
