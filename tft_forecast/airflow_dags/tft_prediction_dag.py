"""
TFT prediction system Airflow DAG
Responsible for scheduling and executing automated prediction tasks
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

# Add project path
TFT_PROJECT_PATH = Variable.get("TFT_PROJECT_PATH", default_var="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast")
sys.path.append(TFT_PROJECT_PATH)

logger = logging.getLogger(__name__)

# DAG default parameters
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

# Create DAG
dag = DAG(
    'tft_prediction_pipeline',
    default_args=default_args,
    description='TFT indoor air quality prediction pipeline',
    schedule_interval=timedelta(hours=2),  # run every 2 hours
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'prediction', 'iaq', 'ml']
)

def check_system_health(**context):
    """Check system health status"""
    try:
        from monitoring.system_monitor import SystemMonitor
        
        # Database configuration (from Airflow variables)
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        monitor = SystemMonitor(db_config)
        health = monitor.check_system_health()
        
        # Check key metrics
        if not health.overall_healthy:
            error_msg = f"System health check failed: {health.alerts}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Check resource usage
        if health.cpu_usage > 90 or health.memory_usage > 95:
            error_msg = f"Insufficient system resources: CPU {health.cpu_usage}%, Memory {health.memory_usage}%"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        logger.info(f"System health check passed: CPU {health.cpu_usage}%, Memory {health.memory_usage}%")
        
        # Push health status to XCom
        context['task_instance'].xcom_push(key='system_health', value={
            'overall_healthy': health.overall_healthy,
            'cpu_usage': health.cpu_usage,
            'memory_usage': health.memory_usage,
            'disk_usage': health.disk_usage,
            'database_status': health.database_status,
            'model_status': health.model_status
        })
        
        return True
        
    except Exception as e:
        logger.error(f"System health check failed: {e}")
        raise

def check_data_availability(**context):
    """Check data availability"""
    try:
        from data.data_loader import IAQDataLoader
        
        loader = IAQDataLoader()
        data_info = loader.get_data_info()
        
        # Check data timeliness
        latest_time = data_info['time_range']['max_time']
        time_diff = datetime.now() - latest_time
        
        if time_diff > timedelta(hours=6):
            error_msg = f"Data expired: Latest data time {latest_time}, time difference {time_diff}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Check data completeness
        min_records = 1000  # Minimum record count
        if data_info['total_records'] < min_records:
            error_msg = f"Insufficient data: Total records {data_info['total_records']} < {min_records}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        logger.info(f"Data availability check passed: {data_info['total_records']} records")
        
        # Push data info to XCom
        context['task_instance'].xcom_push(key='data_info', value=data_info)
        
        return True
        
    except Exception as e:
        logger.error(f"Data availability check failed: {e}")
        raise

def validate_model_files(**context):
    """Validate model files"""
    try:
        required_files = [
            "checkpoints/best_model.ckpt",
            "checkpoints/training_dataset.pkl",
            "checkpoints/validation_dataset.pkl"
        ]
        
        missing_files = []
        for file_path in required_files:
            full_path = os.path.join(TFT_PROJECT_PATH, file_path)
            if not os.path.exists(full_path):
                missing_files.append(file_path)
        
        if missing_files:
            error_msg = f"Model files missing: {missing_files}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Check file size (avoid empty files)
        for file_path in required_files:
            full_path = os.path.join(TFT_PROJECT_PATH, file_path)
            file_size = os.path.getsize(full_path)
            if file_size < 1024:  # Less than 1KB
                error_msg = f"Model file abnormally small: {file_path} ({file_size} bytes)"
                logger.error(error_msg)
                raise Exception(error_msg)
        
        logger.info("Model file validation passed")
        return True
        
    except Exception as e:
        logger.error(f"Model file validation failed: {e}")
        raise

def run_prediction(**context):
    """Execute prediction"""
    try:
        # Switch to project directory
        os.chdir(TFT_PROJECT_PATH)
        
        from prediction.predictor import TFTPredictor
        
        # Create predictor
        predictor = TFTPredictor()
        
        # Execute prediction
        success = predictor.predict_and_save()
        
        if not success:
            error_msg = "Prediction execution failed"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        logger.info("Prediction execution successful")
        
        # Push prediction result info to XCom
        context['task_instance'].xcom_push(key='prediction_success', value=True)
        
        return True
        
    except Exception as e:
        logger.error(f"Prediction execution failed: {e}")
        raise

def validate_prediction_quality(**context):
    """Validate prediction quality"""
    try:
        from prediction.quality_checker import PredictionQualityChecker, BusinessRules
        from prediction.db_writer import PredictionDBWriter
        
        # Create business rules
        business_rules = BusinessRules(
            co2_range=(300, 1500),
            temperature_range=(16, 32),
            humidity_range=(25, 75),
            occupancy_range=(0, 8),
            comfort_co2_threshold=800
        )
        
        # Get latest prediction data
        db_writer = PredictionDBWriter()
        latest_predictions = db_writer.get_latest_predictions(limit=1000)
        
        if latest_predictions.empty:
            error_msg = "No prediction data found for quality check"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # Execute quality check
        quality_checker = PredictionQualityChecker(business_rules)
        quality_result = quality_checker.check_prediction_quality(latest_predictions)
        
        # Check quality score
        min_quality_score = float(Variable.get("MIN_QUALITY_SCORE", "70.0"))
        if quality_result.confidence_score < min_quality_score:
            error_msg = f"Prediction quality below standard: {quality_result.confidence_score} < {min_quality_score}"
            logger.warning(error_msg)
            # Note: Using warning instead of error, allowing process to continue while logging the issue
        
        logger.info(f"Prediction quality check completed: score {quality_result.confidence_score}")
        
        # Push quality info to XCom
        context['task_instance'].xcom_push(key='quality_score', value=quality_result.confidence_score)
        context['task_instance'].xcom_push(key='quality_passed', value=quality_result.passed)
        
        return True
        
    except Exception as e:
        logger.error(f"Prediction quality validation failed: {e}")
        raise

def check_and_alert(**context):
    """Check system status and send alerts"""
    try:
        from monitoring.alert_manager import AlertManager
        from monitoring.system_monitor import SystemMonitor
        
        # Database configuration
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        # Create monitor and alert manager
        system_monitor = SystemMonitor(db_config)
        alert_manager = AlertManager()
        
        # Execute monitoring and alert check
        result = alert_manager.monitor_and_alert(system_monitor)
        
        # If there are critical alerts, send notifications
        triggered_alerts = result.get('triggered_alerts', [])
        critical_alerts = [a for a in triggered_alerts if a['level'] == 'critical']
        
        if critical_alerts:
            logger.warning(f"Found {len(critical_alerts)} critical alerts")
            # Additional notification mechanisms can be integrated here
        
        logger.info(f"Monitoring check completed, triggered {len(triggered_alerts)} alerts")
        
        # Push alert info to XCom
        context['task_instance'].xcom_push(key='alerts_count', value=len(triggered_alerts))
        context['task_instance'].xcom_push(key='critical_alerts_count', value=len(critical_alerts))
        
        return True
        
    except Exception as e:
        logger.error(f"Monitoring and alert check failed: {e}")
        raise

def cleanup_old_data(**context):
    """Clean up old data"""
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
        
        # Execute lightweight maintenance (excluding complete cleanup)
        result = ops.maintenance_routine(full_cleanup=False)
        
        if not result['success']:
            logger.warning(f"Maintenance task partially failed: {result.get('error', 'Unknown error')}")
        
        logger.info("Data cleanup completed")
        
        # Push cleanup result to XCom
        context['task_instance'].xcom_push(key='cleanup_result', value=result)
        
        return True
        
    except Exception as e:
        logger.error(f"Data cleanup failed: {e}")
        # Cleanup failure should not block the entire process
        return True

def send_success_notification(**context):
    """Send success notification"""
    try:
        # Get task results from XCom
        ti = context['task_instance']
        
        system_health = ti.xcom_pull(task_ids='check_system_health', key='system_health')
        quality_score = ti.xcom_pull(task_ids='validate_prediction_quality', key='quality_score')
        alerts_count = ti.xcom_pull(task_ids='check_and_alert', key='alerts_count')
        
        # Build notification message
        message = f"""
TFT prediction pipeline executed successfully

Execution time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
System health: {'Normal' if system_health.get('overall_healthy') else 'Abnormal'}
Prediction quality: {quality_score:.1f}/100
Triggered alerts: {alerts_count}

Pipeline has successfully completed all tasks.
        """.strip()
        
        logger.info("Prediction pipeline executed successfully")
        logger.info(message)
        
        # Email, Slack and other notification methods can be integrated here
        # For example: send_email(message) or send_slack_message(message)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send success notification: {e}")
        return True  # Notification failure should not affect the process

# Define tasks

# 1. System health check
task_check_health = PythonOperator(
    task_id='check_system_health',
    python_callable=check_system_health,
    dag=dag
)

# 2. Data availability check
task_check_data = PythonOperator(
    task_id='check_data_availability',
    python_callable=check_data_availability,
    dag=dag
)

# 3. Model file validation
task_validate_models = PythonOperator(
    task_id='validate_model_files',
    python_callable=validate_model_files,
    dag=dag
)

# 4. Execute prediction
task_run_prediction = PythonOperator(
    task_id='run_prediction',
    python_callable=run_prediction,
    dag=dag
)

# 5. Prediction quality validation
task_validate_quality = PythonOperator(
    task_id='validate_prediction_quality',
    python_callable=validate_prediction_quality,
    dag=dag
)

# 6. Monitoring and alerts
task_check_alerts = PythonOperator(
    task_id='check_and_alert',
    python_callable=check_and_alert,
    dag=dag
)

# 7. Clean up old data
task_cleanup = PythonOperator(
    task_id='cleanup_old_data',
    python_callable=cleanup_old_data,
    dag=dag
)

# 8. Send success notification
task_notify_success = PythonOperator(
    task_id='send_success_notification',
    python_callable=send_success_notification,
    trigger_rule='all_success',
    dag=dag
)

# 9. Backup task: Bash command execute prediction (if Python task fails)
task_backup_prediction = BashOperator(
    task_id='backup_prediction_bash',
    bash_command=f'cd {TFT_PROJECT_PATH} && python -m prediction.predictor',
    dag=dag
)

# Define task dependencies
# Execute initial checks in parallel
[task_check_health, task_check_data, task_validate_models] >> task_run_prediction

# Follow-up tasks after prediction completion
task_run_prediction >> [task_validate_quality, task_check_alerts]

# Perform cleanup after quality validation and alert check completion
[task_validate_quality, task_check_alerts] >> task_cleanup

# Send notification after all tasks are completed
task_cleanup >> task_notify_success

# If main prediction task fails, try backup solution
task_run_prediction >> task_backup_prediction
task_backup_prediction >> task_validate_quality