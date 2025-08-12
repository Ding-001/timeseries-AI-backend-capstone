"""
TFT Model Lifecycle Management DAG
Coordinates the complete process of training → shadow deployment → validation → promotion
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator
from airflow.sensors.external_task import ExternalTaskSensor
from airflow.models import Variable
import logging
import os
import sys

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
    'retries': 1,
    'retry_delay': timedelta(minutes=15),
    'execution_timeout': timedelta(hours=8),
    'email': ['admin@yourcompany.com']
}

# create DAG
dag = DAG(
    'tft_model_lifecycle',
    default_args=default_args,
    description='TFT model lifecycle management',
    schedule_interval='0 2 * * 0',  # run every Sunday at 2 AM
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'lifecycle', 'orchestration']
)


def initialize_lifecycle(**context):
    """initialize lifecycle management"""
    try:
        lifecycle_id = datetime.now().strftime('%Y%m%d_%H%M%S')

        # set lifecycle status
        Variable.set("tft_lifecycle_id", lifecycle_id)
        Variable.set("tft_lifecycle_status", "training")
        Variable.set("tft_lifecycle_start_time", datetime.now().isoformat())

        logger.info(f"Model lifecycle started: {lifecycle_id}")

        # push lifecycle ID to XCom
        context['task_instance'].xcom_push(
            key='lifecycle_id', value=lifecycle_id)

        return lifecycle_id

    except Exception as e:
        logger.error(f"Lifecycle initialization failed: {e}")
        raise


def check_training_readiness(**context):
    """check training readiness"""
    try:
        # simplified training readiness check, avoid complex monitoring module dependencies
        import psutil
        import psycopg2

        # basic system resource check
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_usage = memory.percent

        # basic database connection check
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
            cur.execute("SELECT COUNT(*) FROM iaq_wide_v2")
            record_count = cur.fetchone()[0]
            conn.close()
            db_healthy = True
        except Exception as db_e:
            logger.warning(f"Database check failed: {db_e}")
            record_count = 0
            db_healthy = False

        # evaluate training readiness
        ready = (
            record_count > 30000 and
            db_healthy and
            cpu_usage < 80 and
            memory_usage < 85
        )

        if not ready:
            logger.warning("Training readiness is suboptimal, but continuing")

        logger.info(
            f"Training readiness check completed: {'ready' if ready else 'risky'}, record count: {record_count}")

        # push readiness status to XCom
        context['task_instance'].xcom_push(key='training_ready', value=ready)

        return ready

    except Exception as e:
        logger.error(f"Training readiness check failed: {e}")
        # do not raise exception, allow training to continue
        return True


def monitor_training_progress(**context):
    """monitor training progress"""
    try:
        lifecycle_id = context['task_instance'].xcom_pull(
            task_ids='initialize_lifecycle', key='lifecycle_id')

        # here can add training progress monitoring logic
        # e.g. check training logs, monitor GPU usage, etc.

        logger.info(f"Training progress monitoring: {lifecycle_id}")

        # update status
        Variable.set("tft_lifecycle_status", "training_monitored")

        return True

    except Exception as e:
        logger.error(f"Training progress monitoring failed: {e}")
        return True  # monitoring failure should not block the process


def validate_training_completion(**context):
    """validate training completion status"""
    try:
        # check if training task completed successfully
        # here can check model files, training logs, etc.

        model_file = str(tft_project_path / "checkpoints" / "best_model.ckpt")
        training_success = os.path.exists(model_file)

        if not training_success:
            error_msg = "Training not completed: model file does not exist"
            logger.error(error_msg)
            raise Exception(error_msg)

        # check model version registration
        current_model = Variable.get("tft_current_model", "none")
        shadow_model = Variable.get("tft_shadow_model", "none")

        if shadow_model == "none":
            logger.warning(
                "No shadow model registered, possible training DAG not completed correctly")

        logger.info("Training completion validation passed")

        # push validation result to XCom
        context['task_instance'].xcom_push(
            key='training_completed', value=training_success)

        return training_success

    except Exception as e:
        logger.error(f"Training completion validation failed: {e}")
        raise


def monitor_shadow_deployment(**context):
    """monitor shadow deployment progress"""
    try:
        shadow_status = Variable.get("tft_shadow_status", "none")
        deployment_status = Variable.get("tft_deployment_status", "none")

        logger.info(
            f"Shadow deployment status: {shadow_status}, deployment status: {deployment_status}")

        # update lifecycle status
        Variable.set("tft_lifecycle_status", "shadow_deployment")

        return True

    except Exception as e:
        logger.error(f"Shadow deployment monitoring failed: {e}")
        return True


def finalize_lifecycle(**context):
    """finalize lifecycle management"""
    try:
        lifecycle_id = context['task_instance'].xcom_pull(
            task_ids='initialize_lifecycle', key='lifecycle_id')

        # get final status
        current_model = Variable.get("tft_current_model", "none")
        deployment_status = Variable.get("tft_deployment_status", "none")
        shadow_status = Variable.get("tft_shadow_status", "none")

        # generate lifecycle report
        lifecycle_report = {
            'lifecycle_id': lifecycle_id,
            'start_time': Variable.get("tft_lifecycle_start_time"),
            'end_time': datetime.now().isoformat(),
            'final_model': current_model,
            'deployment_status': deployment_status,
            'shadow_status': shadow_status,
            'success': deployment_status in ['production', 'shadow']
        }

        # update final status
        Variable.set("tft_lifecycle_status", "completed")
        Variable.set("tft_lifecycle_report", str(lifecycle_report))

        logger.info(f"Model lifecycle completed: {lifecycle_report}")

        # push report to XCom
        context['task_instance'].xcom_push(
            key='lifecycle_report', value=lifecycle_report)

        return lifecycle_report

    except Exception as e:
        logger.error(f"Lifecycle finalization failed: {e}")
        raise


def send_lifecycle_notification(**context):
    """send lifecycle completion notification"""
    try:
        lifecycle_report = context['task_instance'].xcom_pull(
            task_ids='finalize_lifecycle', key='lifecycle_report')

        # build notification message
        success = lifecycle_report['success']
        lifecycle_id = lifecycle_report['lifecycle_id']

        if success:
            message = f"""
TFT model lifecycle completed

Lifecycle ID: {lifecycle_id}
Start time: {lifecycle_report['start_time']}
End time: {lifecycle_report['end_time']}
Final model: {lifecycle_report['final_model']}
Deployment status: {lifecycle_report['deployment_status']}

Model lifecycle management completed successfully.
            """.strip()
        else:
            message = f"""
TFT model lifecycle abnormal

Lifecycle ID: {lifecycle_id}
Status: not completed successfully
Final status: {lifecycle_report['deployment_status']}

Please check the training and deployment process.
            """.strip()

        logger.info("Model lifecycle management completed")
        logger.info(message)

        return True

    except Exception as e:
        logger.error(f"Sending lifecycle notification failed: {e}")
        return True

# define tasks


# 1. initialize lifecycle
task_initialize = PythonOperator(
    task_id='initialize_lifecycle',
    python_callable=initialize_lifecycle,
    dag=dag
)

# 2. check training readiness
task_check_readiness = PythonOperator(
    task_id='check_training_readiness',
    python_callable=check_training_readiness,
    dag=dag
)

# 3. trigger training DAG
task_trigger_training = TriggerDagRunOperator(
    task_id='trigger_training_dag',
    trigger_dag_id='tft_training_pipeline',
    wait_for_completion=True,
    poke_interval=300,  # check every 5 minutes
    dag=dag
)

# 4. monitor training progress
task_monitor_training = PythonOperator(
    task_id='monitor_training_progress',
    python_callable=monitor_training_progress,
    dag=dag
)

# 5. validate training completion
task_validate_training = PythonOperator(
    task_id='validate_training_completion',
    python_callable=validate_training_completion,
    dag=dag
)

# 6. trigger shadow deployment DAG
task_trigger_shadow = TriggerDagRunOperator(
    task_id='trigger_shadow_deployment',
    trigger_dag_id='tft_shadow_deployment',
    wait_for_completion=True,
    poke_interval=300,
    dag=dag
)

# 7. monitor shadow deployment
task_monitor_shadow = PythonOperator(
    task_id='monitor_shadow_deployment',
    python_callable=monitor_shadow_deployment,
    dag=dag
)

# 8. finalize lifecycle
task_finalize = PythonOperator(
    task_id='finalize_lifecycle',
    python_callable=finalize_lifecycle,
    dag=dag
)

# 9. send notification
task_send_notification = PythonOperator(
    task_id='send_lifecycle_notification',
    python_callable=send_lifecycle_notification,
    trigger_rule='all_done',
    dag=dag
)

# define task dependencies

# linear flow: initialize → check readiness → trigger training
task_initialize >> task_check_readiness >> task_trigger_training

# validation and shadow deployment after training completion
task_trigger_training >> [task_monitor_training, task_validate_training]

# trigger shadow deployment after validation
task_validate_training >> task_trigger_shadow

# monitor and finalize after shadow deployment
task_trigger_shadow >> task_monitor_shadow >> task_finalize

# send notification after all tasks
task_finalize >> task_send_notification
