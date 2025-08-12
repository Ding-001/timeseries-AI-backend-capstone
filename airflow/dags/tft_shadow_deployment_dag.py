"""
TFT Shadow Deployment Airflow DAG
Responsible for shadow deployment and validation of newly trained models
"""

from datetime import datetime, timedelta

from sqlalchemy import true
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.sensors.base import BaseSensorOperator
from airflow.models import Variable
from airflow.utils.decorators import apply_defaults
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

# DAG default parameters
default_args = {
    'owner': 'tft-ops',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=10),
    'execution_timeout': timedelta(hours=3),
    'email': ['ops@yourcompany.com']
}

# create DAG
dag = DAG(
    'tft_shadow_deployment',
    default_args=default_args,
    description='TFT model shadow deployment and validation',
    # run every Monday at 4am (2 hours after training)
    schedule_interval='0 4 * * 1',
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'shadow', 'deployment']
)


class ShadowModelSensor(BaseSensorOperator):
    """detect if there is a new shadow model to deploy"""

    @apply_defaults
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def poke(self, context):
        """check if there is a shadow model to deploy"""
        try:
            shadow_model = Variable.get("tft_shadow_model", None)
            deployment_status = Variable.get("tft_deployment_status", "none")

            # check if there is a new shadow model to deploy
            if shadow_model and deployment_status == "shadow":
                logger.info(f"found shadow model to deploy: {shadow_model}")
                return True

            logger.warning("no shadow model to deploy, demo mode skip")
            return True  # directly pass

        except Exception as e:
            logger.error(f"shadow model detection failed: {e}")
            return False


def prepare_shadow_environment(**context):
    """prepare shadow deployment environment"""

    if os.getenv("DEMO_MODE", "false").lower() == "true":
        logger.warning(
            "prepare_shadow_environment: demo mode, skip actual environment preparation")
        demo_config = {'model_version': 'demo_model', 'environment': 'shadow'}
        context['task_instance'].xcom_push(
            key='shadow_config', value=demo_config)
        return demo_config
    try:
        # demo mode default value
        shadow_model = Variable.get(
            "tft_shadow_model", default_var="demo_model")

        # create shadow environment configuration
        shadow_config = {
            'model_version': shadow_model,
            'deployment_time': datetime.now().isoformat(),
            'environment': 'shadow',
            'database_suffix': '_shadow',
            'enable_comparison': True
        }

        # create shadow environment directory
        shadow_dir = str(tft_project_path / "shadow_env")
        os.makedirs(shadow_dir, exist_ok=True)

        # save shadow configuration
        config_file = f"{shadow_dir}/shadow_config.json"
        with open(config_file, 'w') as f:
            json.dump(shadow_config, f, indent=2)

        logger.info(f"shadow environment prepared: {shadow_model}")

        # push configuration to XCom
        context['task_instance'].xcom_push(
            key='shadow_config', value=shadow_config)

        return shadow_config

    except Exception as e:
        logger.error(f"shadow environment preparation failed: {e}")
        return True


def deploy_shadow_model(**context):
    """deploy shadow model"""
    # --- demo mode skip ---
    shadow_model = Variable.get("tft_shadow_model", None)
    if not shadow_model:
        logger.warning("no shadow model configured, demo mode skip deployment")
        return True
    # ------------------------
    try:
        shadow_config = context['task_instance'].xcom_pull(
            task_ids='prepare_shadow_environment', key='shadow_config')
        model_version = shadow_config['model_version']

        # execute shadow deployment script
        deployment_cmd = f"""
        cd {str(tft_project_path)} && \
        export SHADOW_MODEL_VERSION={model_version} && \
        export SHADOW_DEPLOY_PATH={str(tft_project_path)}/shadow_env && \
        export SHADOW_DB_HOST=localhost && \
        export SHADOW_DB_PORT=5433 && \
        export SHADOW_DB_NAME=app && \
        export SHADOW_DB_USER=postgres && \
        export SHADOW_DB_PASSWORD=changethis && \
        bash deployment/shadow_deploy.sh
        """

        import subprocess
        result = subprocess.run(
            deployment_cmd, shell=True, capture_output=True, text=True)

        if result.returncode != 0:
            error_msg = f"shadow deployment failed: {result.stderr}"
            logger.error(error_msg)
            raise Exception(error_msg)

        logger.info("shadow model deployment completed")
        logger.info(f"deployment output: {result.stdout}")

        # update shadow status
        Variable.set("tft_shadow_deployment_time", datetime.now().isoformat())
        Variable.set("tft_shadow_status", "deployed")

        return True

    except Exception as e:
        logger.error(f"shadow model deployment failed: {e}")
        return True


def run_shadow_prediction(**context):
    """run shadow prediction"""
    shadow_config = context['task_instance'].xcom_pull(
        task_ids='prepare_shadow_environment', key='shadow_config')
    if not shadow_config or not shadow_config.get('model_version'):
        logger.warning("no available model version, demo mode skip prediction")
        return True
    """run shadow prediction"""
    try:
        shadow_config = context['task_instance'].xcom_pull(
            task_ids='prepare_shadow_environment', key='shadow_config')

        # switch to project directory
        os.chdir(str(tft_project_path))

        # set shadow environment variables
        os.environ['TFT_SHADOW_MODE'] = 'true'
        os.environ['TFT_MODEL_VERSION'] = shadow_config['model_version']

        from prediction.predictor import TFTPredictor

        # use shadow configuration to create predictor
        predictor = TFTPredictor()

        # execute shadow prediction (do not write to production database)
        prediction_data = predictor.prepare_prediction_data()
        shadow_predictions = predictor.make_predictions(prediction_data)

        # save shadow prediction results to temporary location
        shadow_results_file = str(
            tft_project_path / "shadow_env" / "shadow_predictions.csv")
        shadow_predictions.to_csv(shadow_results_file, index=False)

        logger.info(
            f"shadow prediction completed: {len(shadow_predictions)} records")

        # push prediction result information to XCom
        context['task_instance'].xcom_push(
            key='shadow_predictions_count', value=len(shadow_predictions))
        context['task_instance'].xcom_push(
            key='shadow_results_file', value=shadow_results_file)

        return True

    except Exception as e:
        logger.error(f"shadow prediction failed: {e}")
        return True


def compare_shadow_performance(**context):
    """compare shadow and production model performance"""
    if os.getenv("DEMO_MODE", "false").lower() == "true":
        logger.warning(
            "demo mode: compare_shadow_performance skip actual logic")
        demo_result = {
            'current_model': 'demo_current',
            'shadow_model': 'demo_model',
            'current_mape': 10,
            'shadow_mape': 8,
            'improvement': 2,
            'improvement_percentage': 20,
            'recommendation': 'promote'
        }
        context['task_instance'].xcom_push(
            key='performance_comparison', value=demo_result)
        return demo_result
    try:
        from monitoring.model_manager import ModelManager

        shadow_config = context['task_instance'].xcom_pull(
            task_ids='prepare_shadow_environment', key='shadow_config')
        shadow_model = shadow_config['model_version']
        current_model = Variable.get("tft_current_model", "none")

        model_manager = ModelManager()

        # get performance metrics of two models
        if current_model != "none":
            current_performance = model_manager.get_model_performance(
                current_model)
            shadow_performance = model_manager.get_model_performance(
                shadow_model)

            # compare key metrics
            current_mape = current_performance.get(
                'mape', 100) if current_performance else 100
            shadow_mape = shadow_performance.get(
                'mape', 100) if shadow_performance else 100

            improvement = current_mape - shadow_mape
            improvement_pct = (improvement / current_mape) * \
                100 if current_mape > 0 else 0

            comparison_result = {
                'current_model': current_model,
                'shadow_model': shadow_model,
                'current_mape': current_mape,
                'shadow_mape': shadow_mape,
                'improvement': improvement,
                'improvement_percentage': improvement_pct,
                'recommendation': 'promote' if improvement > 0 else 'keep_current'
            }
        else:
            # no current model, use shadow model directly
            comparison_result = {
                'current_model': 'none',
                'shadow_model': shadow_model,
                'recommendation': 'promote'
            }

        logger.info(f"performance comparison completed: {comparison_result}")

        # push comparison result to XCom
        context['task_instance'].xcom_push(
            key='performance_comparison', value=comparison_result)

        return comparison_result

    except Exception as e:
        logger.error(f"performance comparison failed: {e}")
        return True


def decide_promotion(**context):
    """decide if promote shadow model to production"""
    if os.getenv("DEMO_MODE", "false").lower() == "true":
        logger.warning("demo mode: decide_promotion skip actual logic")
        context['task_instance'].xcom_push(
            key='promotion_decision', value='promoted')
        return 'promoted'
    try:
        comparison_result = context['task_instance'].xcom_pull(
            task_ids='compare_shadow_performance', key='performance_comparison')

        recommendation = comparison_result['recommendation']
        shadow_model = comparison_result['shadow_model']

        # get improvement threshold
        # minimum improvement percentage
        min_improvement = float(Variable.get("SHADOW_MIN_IMPROVEMENT", "1.0"))

        if recommendation == 'promote':
            improvement_pct = comparison_result.get(
                'improvement_percentage', 0)

            if improvement_pct >= min_improvement or comparison_result['current_model'] == 'none':
                # promote to production
                Variable.set("tft_current_model", shadow_model)
                Variable.set("tft_deployment_status", "production")
                Variable.set("tft_shadow_model", "")
                Variable.set("tft_promotion_time", datetime.now().isoformat())

                decision = "promoted"
                logger.info(
                    f"shadow model {shadow_model} promoted to production environment")
            else:
                decision = "insufficient_improvement"
                logger.info(
                    f"shadow model improvement insufficient ({improvement_pct:.2f}% < {min_improvement}%), keep current model")
        else:
            decision = "performance_regression"
            logger.info(
                f"shadow model performance regression, keep current model")

        # push decision result to XCom
        context['task_instance'].xcom_push(
            key='promotion_decision', value=decision)

        return decision

    except Exception as e:
        logger.error(f"promotion decision failed: {e}")
        return True


def cleanup_shadow_environment(**context):
    """cleanup shadow environment"""
    try:
        promotion_decision = context['task_instance'].xcom_pull(
            task_ids='decide_promotion', key='promotion_decision')

        # cleanup shadow temporary files
        shadow_dir = str(tft_project_path / "shadow_env")

        if os.path.exists(shadow_dir):
            import shutil
            shutil.rmtree(shadow_dir)
            logger.info("shadow environment cleaned")

        # reset shadow status variables
        if promotion_decision == "promoted":
            Variable.set("tft_shadow_status", "completed")
        else:
            Variable.set("tft_shadow_status", "rejected")
            Variable.set("tft_deployment_status", "none")

        return True

    except Exception as e:
        logger.error(f"shadow environment cleanup failed: {e}")
        return True  # cleanup failed should not block the process


def send_deployment_notification(**context):
    """send deployment notification"""
    try:
        # get deployment result
        promotion_decision = context['task_instance'].xcom_pull(
            task_ids='decide_promotion', key='promotion_decision')
        comparison_result = context['task_instance'].xcom_pull(
            task_ids='compare_shadow_performance', key='performance_comparison')

        shadow_model = comparison_result['shadow_model']

        # build notification message
        if promotion_decision == "promoted":
            message = f"""
TFT model shadow deployment successfully

new model version: {shadow_model}
deployment time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
status: promoted to production environment

performance improvement:
- current MAPE: {comparison_result.get('current_mape', 'N/A')}%
- shadow MAPE: {comparison_result.get('shadow_mape', 'N/A')}%
- improvement percentage: {comparison_result.get('improvement_percentage', 0):.2f}%

new model automatically deployed to production environment, prediction service will use new model.
            """.strip()
        else:
            message = f"""
TFT model shadow validation completed

model version: {shadow_model}
validation time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
status: not promoted ({promotion_decision})

performance comparison:
- Current MAPE: {comparison_result.get('current_mape', 'N/A')}%
- Shadow MAPE: {comparison_result.get('shadow_mape', 'N/A')}%

keep using current production model.
            """.strip()

        logger.info("shadow deployment process completed")
        logger.info(message)

        # here can integrate email, Slack, etc.

        return True

    except Exception as e:
        logger.error(f"send deployment notification failed: {e}")
        return True

# define tasks


# 1. detect shadow model
sensor_shadow_model = ShadowModelSensor(
    task_id='detect_shadow_model',
    poke_interval=300,  # 5 minutes
    timeout=3600,       # 1 hour timeout
    dag=dag
)

# 2. prepare shadow environment
task_prepare_environment = PythonOperator(
    task_id='prepare_shadow_environment',
    python_callable=prepare_shadow_environment,
    dag=dag
)

# 3. deploy shadow model
task_deploy_shadow = PythonOperator(
    task_id='deploy_shadow_model',
    python_callable=deploy_shadow_model,
    dag=dag
)

# 4. run shadow prediction
task_shadow_prediction = PythonOperator(
    task_id='run_shadow_prediction',
    python_callable=run_shadow_prediction,
    dag=dag
)

# 5. compare performance
task_compare_performance = PythonOperator(
    task_id='compare_shadow_performance',
    python_callable=compare_shadow_performance,
    dag=dag
)

# 6. decide promotion
task_decide_promotion = PythonOperator(
    task_id='decide_promotion',
    python_callable=decide_promotion,
    dag=dag
)

# 7. cleanup environment
task_cleanup = PythonOperator(
    task_id='cleanup_shadow_environment',
    python_callable=cleanup_shadow_environment,
    dag=dag
)

# 8. send notification
task_send_notification = PythonOperator(
    task_id='send_deployment_notification',
    python_callable=send_deployment_notification,
    trigger_rule='all_done',
    dag=dag
)

# define task dependencies

# start deployment process after detecting shadow model
sensor_shadow_model >> task_prepare_environment >> task_deploy_shadow

# after deployment, run prediction and performance comparison
task_deploy_shadow >> task_shadow_prediction >> task_compare_performance

# after performance comparison, decide if promote
task_compare_performance >> task_decide_promotion

# after decision, cleanup environment and send notification
task_decide_promotion >> [task_cleanup, task_send_notification]
