"""
TFT Model Training Airflow DAG
Responsible for automated scheduling and execution of model training tasks
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.sensors.filesystem import FileSensor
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
    'retries': 1,
    'retry_delay': timedelta(minutes=10),
    'execution_timeout': timedelta(hours=6),
    'email': ['admin@yourcompany.com']
}

# create DAG
dag = DAG(
    'tft_training_pipeline',
    default_args=default_args,
    description='TFT model training pipeline',
    schedule_interval='0 2 * * 0',  # run every Sunday at 2 AM
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'training', 'ml']
)


def check_training_prerequisites(**context):
    """check training prerequisites"""
    try:
        # switch to project directory
        os.chdir(str(tft_project_path))

        from data.data_loader import IAQDataLoader

        # check data availability
        loader = IAQDataLoader()
        data_info = loader.get_data_info()

        # check if data volume is sufficient
        min_records = 30000  # minimum records required
        if data_info['total_records'] < min_records:
            error_msg = f"Insufficient data: {data_info['total_records']} < {min_records}"
            logger.error(error_msg)
            raise Exception(error_msg)

        # check data freshness
        latest_time = data_info['time_range']['max_time']
        time_diff = datetime.now() - latest_time

        if time_diff > timedelta(days=3):
            logger.warning(f"Data is stale: latest data time {latest_time}")

        logger.info(
            f"Training prerequisites check passed: {data_info['total_records']} records")

        # push data info to XCom
        context['task_instance'].xcom_push(key='data_info', value=data_info)

        return True

    except Exception as e:
        logger.error(f"Training prerequisites check failed: {e}")
        raise


def backup_current_model(**context):
    """backup current model"""
    try:
        from monitoring.ops_toolkit import SystemBackup

        backup_tool = SystemBackup()

        # backup current model files
        backup_path = backup_tool.backup_models()
        logger.info(f"Current model backed up: {backup_path}")

        # push backup path to XCom
        context['task_instance'].xcom_push(
            key='backup_path', value=backup_path)

        return backup_path

    except Exception as e:
        logger.error(f"Model backup failed: {e}")
        # backup failure should not block training
        return None


def run_model_training(**context):
    """execute model training"""
    try:
        # switch to project directory
        os.chdir(str(tft_project_path))

        # activate conda environment and run training
        training_cmd = f"""
        source ~/anaconda3/etc/profile.d/conda.sh && \
        conda activate tft_forecast && \
        python scripts/train_model_complete.py
        """

        import subprocess
        result = subprocess.run(training_cmd, shell=True,
                                capture_output=True, text=True)

        if result.returncode != 0:
            error_msg = f"Training failed: {result.stderr}"
            logger.error(error_msg)
            raise Exception(error_msg)

        logger.info("Model training completed")
        logger.info(f"Training output: {result.stdout}")

        # check training result files
        checkpoints_dir = str(tft_project_path / "checkpoints")
        model_file = f"{checkpoints_dir}/best_model.ckpt"

        if not os.path.exists(model_file):
            error_msg = f"Training model file not generated: {model_file}"
            logger.error(error_msg)
            raise Exception(error_msg)

        # generate training session ID
        session_id = datetime.now().strftime('%Y%m%d_%H%M%S')

        # push training results to XCom
        context['task_instance'].xcom_push(
            key='training_session_id', value=session_id)
        context['task_instance'].xcom_push(key='model_path', value=model_file)

        return session_id

    except Exception as e:
        logger.error(f"Model training failed: {e}")
        raise


def evaluate_trained_model(**context):
    """evaluate trained model"""
    try:
        # switch to project directory
        os.chdir(str(tft_project_path))

        # get training session ID
        training_session_id = context['task_instance'].xcom_pull(
            task_ids='run_model_training', key='training_session_id')

        # run test evaluation
        from evaluation.evaluation_manager import EvaluationManager

        evaluator = EvaluationManager()
        results = evaluator.run_test_evaluation(session_id=training_session_id)

        # check evaluation results
        overall_mape = results.get('overall_mape', 100)

        # performance threshold check
        excellent_threshold = 10.0  # excellent
        good_threshold = 20.0       # good
        acceptable_threshold = 30.0  # acceptable

        if overall_mape < excellent_threshold:
            performance_level = "excellent"
            deployment_decision = "immediate_production"
        elif overall_mape < good_threshold:
            performance_level = "good"
            deployment_decision = "shadow_deployment"
        elif overall_mape < acceptable_threshold:
            performance_level = "acceptable"
            deployment_decision = "extended_shadow"
        else:
            performance_level = "poor"
            deployment_decision = "reject"

        logger.info(
            f"Model evaluation completed: MAPE {overall_mape:.2f}%, performance level: {performance_level}")

        # push evaluation results to XCom
        context['task_instance'].xcom_push(
            key='evaluation_results', value=results)
        context['task_instance'].xcom_push(
            key='performance_level', value=performance_level)
        context['task_instance'].xcom_push(
            key='deployment_decision', value=deployment_decision)

        return results

    except Exception as e:
        logger.error(f"Model evaluation failed: {e}")
        raise


def register_model_version(**context):
    """register model version"""
    try:
        from monitoring.model_manager import ModelManager

        # get training and evaluation results
        training_session_id = context['task_instance'].xcom_pull(
            task_ids='run_model_training', key='training_session_id')
        evaluation_results = context['task_instance'].xcom_pull(
            task_ids='evaluate_trained_model', key='evaluation_results')
        performance_level = context['task_instance'].xcom_pull(
            task_ids='evaluate_trained_model', key='performance_level')

        # register model version
        model_manager = ModelManager()
        version_id = f"v{training_session_id}"

        model_info = {
            'version': version_id,
            'training_date': datetime.now(),
            'performance_metrics': evaluation_results,
            'performance_level': performance_level,
            'model_path': str(tft_project_path / "checkpoints" / "best_model.ckpt"),
            'status': 'trained'
        }

        model_manager.register_model(version_id, model_info)
        logger.info(f"Model version registered: {version_id}")

        # push version info to XCom
        context['task_instance'].xcom_push(
            key='model_version', value=version_id)

        return version_id

    except Exception as e:
        logger.error(f"Model version registration failed: {e}")
        raise


def decide_deployment_strategy(**context):
    """decide deployment strategy"""
    try:
        deployment_decision = context['task_instance'].xcom_pull(
            task_ids='evaluate_trained_model', key='deployment_decision')
        model_version = context['task_instance'].xcom_pull(
            task_ids='register_model_version', key='model_version')
        performance_level = context['task_instance'].xcom_pull(
            task_ids='evaluate_trained_model', key='performance_level')

        logger.info(
            f"Deployment decision: {deployment_decision}, Model version: {model_version}, Performance level: {performance_level}")

        # update airflow variables
        if deployment_decision == "immediate_production":
            Variable.set("tft_current_model", model_version)
            Variable.set("tft_deployment_status", "production")
            logger.info(
                f"Model {model_version} deployed to production environment")

        elif deployment_decision in ["shadow_deployment", "extended_shadow"]:
            Variable.set("tft_shadow_model", model_version)
            Variable.set("tft_deployment_status", "shadow")
            Variable.set("shadow_start_time", datetime.now().isoformat())
            logger.info(
                f"Model {model_version} deployed to shadow environment")

        else:  # reject
            Variable.set("tft_deployment_status", "rejected")
            logger.warning(
                f"Model {model_version} performance not met, rejected deployment")

        # push deployment decision to XCom
        context['task_instance'].xcom_push(
            key='deployment_strategy', value=deployment_decision)

        return deployment_decision

    except Exception as e:
        logger.error(f"Deployment strategy decision failed: {e}")
        raise


def send_training_notification(**context):
    """send training notification"""
    try:
        # get training results
        model_version = context['task_instance'].xcom_pull(
            task_ids='register_model_version', key='model_version')
        deployment_strategy = context['task_instance'].xcom_pull(
            task_ids='decide_deployment_strategy', key='deployment_strategy')
        evaluation_results = context['task_instance'].xcom_pull(
            task_ids='evaluate_trained_model', key='evaluation_results')

        # build notification message
        overall_mape = evaluation_results.get('overall_mape', 'N/A')

        message = f"""
TFT model training completed notification

Model version: {model_version}
Training time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Performance metrics: MAPE {overall_mape}%
Deployment strategy: {deployment_strategy}

Detailed evaluation results:
{json.dumps(evaluation_results, indent=2, ensure_ascii=False)}

Please check the training results and confirm the deployment plan.
        """.strip()

        logger.info("TFT model training pipeline completed")
        logger.info(message)

        # can integrate email, Slack, etc. notification methods

        return True

    except Exception as e:
        logger.error(f"Sending training notification failed: {e}")
        return True  # notification failure should not block the pipeline

# define tasks


# 1. check training prerequisites
task_check_prerequisites = PythonOperator(
    task_id='check_training_prerequisites',
    python_callable=check_training_prerequisites,
    dag=dag
)

# 2. backup current model
task_backup_model = PythonOperator(
    task_id='backup_current_model',
    python_callable=backup_current_model,
    dag=dag
)

# 3. execute model training
task_train_model = PythonOperator(
    task_id='run_model_training',
    python_callable=run_model_training,
    dag=dag
)

# 4. evaluate trained model
task_evaluate_model = PythonOperator(
    task_id='evaluate_trained_model',
    python_callable=evaluate_trained_model,
    dag=dag
)

# 5. register model version
task_register_model = PythonOperator(
    task_id='register_model_version',
    python_callable=register_model_version,
    dag=dag
)

# 6. decide deployment strategy
task_decide_deployment = PythonOperator(
    task_id='decide_deployment_strategy',
    python_callable=decide_deployment_strategy,
    dag=dag
)

# 7. send training notification
task_send_notification = PythonOperator(
    task_id='send_training_notification',
    python_callable=send_training_notification,
    trigger_rule='all_done',
    dag=dag
)

# 8. clean up training environment (optional)
task_cleanup = BashOperator(
    task_id='cleanup_training_environment',
    bash_command=f'cd {str(tft_project_path)} && find . -name "*.tmp" -delete && echo "Training environment cleaned"',
    dag=dag
)

# define task dependencies

# parallel execution of prerequisites and backup
[task_check_prerequisites, task_backup_model] >> task_train_model

# evaluation process after training
task_train_model >> task_evaluate_model >> task_register_model >> task_decide_deployment

# send notification and cleanup after all tasks
[task_decide_deployment, task_cleanup] >> task_send_notification

# cleanup task can run in parallel with decision task
task_register_model >> task_cleanup
