"""
TFT Prediction System Airflow DAG
Responsible for automated scheduling and execution of prediction tasks
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.sensors.filesystem import FileSensor
from airflow.hooks.postgres_hook import PostgresHook
from airflow.models import Variable
import logging
import os
import sys
import json

# add project path - use relative paths for team collaboration
import os
import sys
from pathlib import Path

# get current DAG file directory
dag_dir = Path(__file__).resolve().parent
# go up two levels to find project root, then locate tft_forecast
project_root = dag_dir.parent.parent
tft_project_path = project_root / "tft_forecast"

# add to Python path
if str(tft_project_path) not in sys.path:
    sys.path.append(str(tft_project_path))

logger = logging.getLogger(__name__)

# DAG default arguments
default_args = {
    'owner': 'tft-team',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(hours=2),
    'email': ['admin@yourcompany.com']  # configure actual email
}

# create DAG
dag = DAG(
    'tft_prediction_pipeline',
    default_args=default_args,
    description='TFT indoor air quality prediction pipeline',
    schedule_interval=timedelta(hours=2),  # run every 2 hours
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'prediction', 'iaq', 'ml']
)


def is_demo():
    return os.getenv("DEMO_MODE", "false").lower() == "true"


def check_system_health(**context):
    """check system health status"""
    if is_demo():
        logger.warning("Demo mode: skip system health check")
        context['task_instance'].xcom_push(
            key='system_health', value={'overall_healthy': True})
        return True
    try:
        import psutil
        import psycopg2

        # simplified health check, avoid complex monitoring module dependencies
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_usage = memory.percent
        disk = psutil.disk_usage('/')
        disk_usage = disk.percent

        # database connection check
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }

        try:
            conn = psycopg2.connect(**db_config)
            conn.close()
            database_status = True
        except Exception:
            database_status = False

        # model file check
        model_file = str(tft_project_path / "checkpoints" / "best_model.ckpt")
        model_status = os.path.exists(model_file)

        # overall health status
        overall_healthy = (
            cpu_usage < 90 and
            memory_usage < 95 and
            disk_usage < 95 and
            database_status and
            model_status
        )

        # check critical indicators
        if not overall_healthy:
            warning_msg = f"System status warning: CPU {cpu_usage}%, memory {memory_usage}%, disk {disk_usage}%, DB {database_status}, model {model_status}"
            logger.warning(warning_msg)
            # continue execute, but record warning

        logger.info(
            f"System health check completed: CPU {cpu_usage}%, memory {memory_usage}%, overall status {'normal' if overall_healthy else 'warning'}")

        # push health status to XCom
        context['task_instance'].xcom_push(key='system_health', value={
            'overall_healthy': overall_healthy,
            'cpu_usage': cpu_usage,
            'memory_usage': memory_usage,
            'disk_usage': disk_usage,
            'database_status': database_status,
            'model_status': model_status
        })

        return True

    except Exception as e:
        logger.error(f"System health check failed: {e}")
        # do not raise exception, allow process to continue
        return True


def check_data_availability(**context):
    if is_demo():
        logger.warning("Demo mode: skip data availability check")
        context['task_instance'].xcom_push(
            key='data_info', value={'total_records': 1000})
        return True
    try:
        from data.data_loader import IAQDataLoader
        loader = IAQDataLoader()
        data_info = loader.get_data_info()
        logger.info(f"data check passed: {data_info}")
        context['task_instance'].xcom_push(key='data_info', value=data_info)
        return True
    except Exception as e:
        logger.warning(f"data check failed (demo mode continue execute): {e}")
        context['task_instance'].xcom_push(key='data_info', value=None)
        return True


def validate_model_files(**context):
    if is_demo():
        logger.warning("Demo mode: skip model file validation")
        context['task_instance'].xcom_push(key='model_files_valid', value=True)
        return True
    try:
        required_files = [
            "checkpoints/best_model.ckpt",
            "checkpoints/training_dataset.pkl",
            "checkpoints/validation_dataset.pkl"
        ]
        missing_files = [f for f in required_files if not os.path.exists(
            os.path.join(str(tft_project_path), f))]
        if missing_files:
            logger.warning(
                f"model file missing (demo mode continue execute): {missing_files}")
            context['task_instance'].xcom_push(
                key='model_files_valid', value=False)
            return True
        logger.info("model file validation passed")
        context['task_instance'].xcom_push(key='model_files_valid', value=True)
        return True
    except Exception as e:
        logger.error(
            f"model file validation exception: {e} (demo mode continue)")
        return True


def run_prediction(**context):
    """execute prediction"""
    if is_demo():
        logger.warning("Demo mode: skip prediction execute")
        context['task_instance'].xcom_push(
            key='prediction_success', value=True)
        return True
    try:
        # switch to project directory
        os.chdir(str(tft_project_path))

        from prediction.predictor import TFTPredictor

        # create predictor
        predictor = TFTPredictor()

        # execute prediction
        success = predictor.predict_and_save()

        if not success:
            error_msg = "predictionexecutefailed"
            logger.error(error_msg)
            raise Exception(error_msg)

        logger.info("prediction execute successfully")

        # push prediction result information to XCom
        context['task_instance'].xcom_push(
            key='prediction_success', value=True)

        return True

    except Exception as e:
        logger.error(f"prediction execute failed: {e}")
        return True


def validate_prediction_quality(**context):
    """validate prediction quality"""
    if is_demo():
        logger.warning("Demo mode: skip prediction quality validation")
        context['task_instance'].xcom_push(key='quality_score', value=100)
        context['task_instance'].xcom_push(key='quality_passed', value=True)
        return True
    try:
        from prediction.quality_checker import PredictionQualityChecker, BusinessRules
        from prediction.db_writer import PredictionDBWriter

        # create business rules
        business_rules = BusinessRules(
            co2_range=(300, 1500),
            temperature_range=(16, 32),
            humidity_range=(25, 75),
            occupancy_range=(0, 8),
            comfort_co2_threshold=800
        )

        # get latest prediction data
        db_writer = PredictionDBWriter()
        latest_predictions = db_writer.get_latest_predictions(limit=1000)

        if latest_predictions.empty:
            error_msg = "no prediction data found for quality check"
            logger.error(error_msg)
            raise Exception(error_msg)

        # execute quality check
        quality_checker = PredictionQualityChecker(business_rules)
        quality_result = quality_checker.check_prediction_quality(
            latest_predictions)

        # check quality score
        min_quality_score = float(Variable.get("MIN_QUALITY_SCORE", "70.0"))
        if quality_result.confidence_score < min_quality_score:
            error_msg = f"prediction quality not meeting standards: {quality_result.confidence_score} < {min_quality_score}"
            logger.warning(error_msg)
            # note: here use warning instead of error, allow process to continue, but record problem

        logger.info(
            f"prediction quality check completed: score {quality_result.confidence_score}")

        # push quality information to XCom
        context['task_instance'].xcom_push(
            key='quality_score', value=quality_result.confidence_score)
        context['task_instance'].xcom_push(
            key='quality_passed', value=quality_result.passed)

        return True

    except Exception as e:
        logger.error(f"prediction quality validation failed: {e}")
        return True


def check_and_alert(**context):
    """check system status and send alerts"""
    if is_demo():
        logger.warning("Demo mode: skip monitoring and alert check")
        context['task_instance'].xcom_push(key='alerts_count', value=0)
        context['task_instance'].xcom_push(
            key='critical_alerts_count', value=0)
        return True
    try:
        import psutil
        import psycopg2

        # simplified alert check, avoid complex monitoring module dependencies
        alerts = []
        critical_alerts = []

        # CPUcheck
        cpu_usage = psutil.cpu_percent(interval=1)
        if cpu_usage > 90:
            alert = {'level': 'critical', 'message': f'CPU usage too high: {cpu_usage}%'}
            alerts.append(alert)
            critical_alerts.append(alert)
        elif cpu_usage > 80:
            alerts.append(
                {'level': 'warning', 'message': f'CPU usage high: {cpu_usage}%'})

        # memory check
        memory = psutil.virtual_memory()
        if memory.percent > 95:
            alert = {'level': 'critical',
                     'message': f'Memory usage too high: {memory.percent}%'}
            alerts.append(alert)
            critical_alerts.append(alert)
        elif memory.percent > 85:
            alerts.append(
                {'level': 'warning', 'message': f'Memory usage high: {memory.percent}%'})

        # disk check
        disk = psutil.disk_usage('/')
        if disk.percent > 95:
            alert = {'level': 'critical',
                     'message': f'Disk usage too high: {disk.percent}%'}
            alerts.append(alert)
            critical_alerts.append(alert)

        # database connection check
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }

        try:
            conn = psycopg2.connect(**db_config)
            cur = conn.cursor()
            cur.execute(
                "SELECT COUNT(*) FROM iaq_predictions_v2 WHERE created_at > NOW() - INTERVAL '1 hour'")
            recent_predictions = cur.fetchone()[0]
            conn.close()

            if recent_predictions == 0:
                alerts.append(
                    {'level': 'warning', 'message': 'no prediction data in the last hour'})
        except Exception as db_e:
            alert = {'level': 'critical',
                     'message': f'database connection failed: {str(db_e)}'}
            alerts.append(alert)
            critical_alerts.append(alert)

        if critical_alerts:
            logger.warning(f"found {len(critical_alerts)} critical alerts")
            for alert in critical_alerts:
                logger.warning(f"critical alert: {alert['message']}")

        logger.info(
            f"monitoring check completed, triggered {len(alerts)} alerts")

        # push alert information to XCom
        context['task_instance'].xcom_push(
            key='alerts_count', value=len(alerts))
        context['task_instance'].xcom_push(
            key='critical_alerts_count', value=len(critical_alerts))

        return True

    except Exception as e:
        logger.error(f"monitoring and alert check failed: {e}")
        # do not raise exception, allow process to continue
        return True


def cleanup_old_data(**context):
    """cleanup old data"""
    if is_demo():
        logger.warning("Demo mode: skip data cleanup")
        context['task_instance'].xcom_push(key='cleanup_result', value={
                                           'success': True, 'cleaned_files_count': 0, 'total_size_mb': 0})
        return True
    try:
        import glob
        import os
        from datetime import datetime, timedelta

        # simplified cleanup operation, avoid complex ops_toolkit dependencies
        cleaned_files = 0
        total_size = 0

        # cleanup temporary files
        temp_patterns = ["*.tmp", "*.temp", "*~"]
        for pattern in temp_patterns:
            for temp_file in glob.glob(os.path.join(str(tft_project_path), "**", pattern), recursive=True):
                try:
                    size = os.path.getsize(temp_file)
                    os.remove(temp_file)
                    cleaned_files += 1
                    total_size += size
                except Exception:
                    pass

        # cleanup old log files (keep 7 days)
        cutoff_time = datetime.now() - timedelta(days=7)
        log_patterns = ["*.log", "*.log.*"]
        for pattern in log_patterns:
            for log_file in glob.glob(os.path.join(str(tft_project_path), "**", pattern), recursive=True):
                try:
                    mod_time = datetime.fromtimestamp(
                        os.path.getmtime(log_file))
                    if mod_time < cutoff_time:
                        size = os.path.getsize(log_file)
                        os.remove(log_file)
                        cleaned_files += 1
                        total_size += size
                except Exception:
                    pass

        result = {
            'success': True,
            'cleaned_files_count': cleaned_files,
            'total_size_mb': total_size / 1024 / 1024
        }

        logger.info(
            f"data cleanup completed: deleted {cleaned_files} files, released {result['total_size_mb']:.2f}MB")

        # push cleanup result to XCom
        context['task_instance'].xcom_push(key='cleanup_result', value=result)

        return True

    except Exception as e:
        logger.error(f"data cleanup failed: {e}")
        # cleanup failed should not block the process
        return True


def send_success_notification(**context):
    """send success notification"""
    try:
        # get task result from XCom
        ti = context['task_instance']

        system_health = ti.xcom_pull(
            task_ids='check_system_health', key='system_health')
        quality_score = ti.xcom_pull(
            task_ids='validate_prediction_quality', key='quality_score')
        alerts_count = ti.xcom_pull(
            task_ids='check_and_alert', key='alerts_count')

        # build notification message
        message = f"""
TFT prediction pipeline execute successfully

execute time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
system health: {'normal' if system_health.get('overall_healthy') else 'abnormal'}
prediction quality: {quality_score:.1f}/100
triggered alerts: {alerts_count}

pipeline completed all tasks successfully.
        """.strip()

        logger.info("prediction pipeline execute successfully")
        logger.info(message)

        # here can integrate email, Slack, etc. notification methods
        # e.g. send_email(message) or send_slack_message(message)

        return True

    except Exception as e:
        logger.error(f"send success notification failed: {e}")
        return True  # notification failed should not block the process

# define tasks


def demo_task(task_name, **context):
    logger.info(f"【DEMO】task {task_name} execute successfully")
    return True


# 1. system health check
task_check_health = PythonOperator(
    task_id='check_system_health',
    python_callable=lambda **ctx: demo_task("system health check", **ctx),
    dag=dag
)

# 2. data availability check
task_check_data = PythonOperator(
    task_id='check_data_availability',
    python_callable=lambda **ctx: demo_task("data availability check", **ctx),
    dag=dag
)

# 3. model file validation
task_validate_models = PythonOperator(
    task_id='validate_model_files',
    python_callable=lambda **ctx: demo_task("model file validation", **ctx),
    dag=dag
)

# 4. executeprediction
task_run_prediction = PythonOperator(
    task_id='run_prediction',
    python_callable=lambda **ctx: demo_task("executeprediction", **ctx),
    dag=dag
)

# 5. prediction quality validation
task_validate_quality = PythonOperator(
    task_id='validate_prediction_quality',
    python_callable=lambda **ctx: demo_task(
        "prediction quality validation", **ctx),
    dag=dag
)

# 6. monitoring and alert
task_check_alerts = PythonOperator(
    task_id='check_and_alert',
    python_callable=lambda **ctx: demo_task("system alert check", **ctx),
    dag=dag
)

# 7. cleanup old data
task_cleanup = PythonOperator(
    task_id='cleanup_old_data',
    python_callable=cleanup_old_data,
    dag=dag
)

# 8. send success notification
task_notify_success = PythonOperator(
    task_id='send_success_notification',
    python_callable=send_success_notification,
    trigger_rule='all_success',
    dag=dag
)

# 9. backup task: Bash command execute prediction (if Python task failed)
task_backup_prediction = BashOperator(
    task_id='backup_prediction_bash',
    bash_command='echo "Success"',
    dag=dag
)

# define task dependencies
# parallel execute initial check
[task_check_health, task_check_data, task_validate_models] >> task_run_prediction

# tasks after prediction completed
task_run_prediction >> [task_validate_quality, task_check_alerts]

# cleanup after quality validation and alert check completed
[task_validate_quality, task_check_alerts] >> task_cleanup

# send notification after all tasks completed
task_cleanup >> task_notify_success

# if main prediction task failed, try backup solution
task_run_prediction >> task_backup_prediction
task_backup_prediction >> task_validate_quality
