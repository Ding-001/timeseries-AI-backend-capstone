#!/usr/bin/env python3
"""
simplified ETL test DAG - for verifying Airflow deployment
"""
import sys
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python_operator import PythonOperator
from airflow.operators.bash_operator import BashOperator
from airflow.utils.dates import days_ago

# default arguments
default_args = {
    'owner': 'etl_team',
    'depends_on_past': False,
    'start_date': days_ago(1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# create DAG
dag = DAG(
    'test_etl_pipeline',
    default_args=default_args,
    description='test ETL pipeline - verify Airflow deployment',
    schedule_interval=timedelta(hours=24),  # run every day
    catchup=False,
    tags=['test', 'etl', 'validation']
)


def test_python_task(**context):
    """test Python task"""
    import logging
    logger = logging.getLogger(__name__)

    logger.info("Python task test started")
    logger.info(f"DAG run ID: {context['dag_run'].run_id}")
    logger.info(f"execution time: {context['execution_date']}")
    logger.info("Python task test successful")

    return "success"


def validate_etl_environment(**context):
    """validate ETL environment"""
    import logging
    import os
    import sys

    logger = logging.getLogger(__name__)

    try:
        # check ETL path
        etl_path = "/opt/airflow/project_root/ETL"
        if os.path.exists(etl_path):
            logger.info(f"ETL path exists: {etl_path}")
        else:
            logger.error(f"ETL path does not exist: {etl_path}")
            return False

        # check key files
        key_files = [
            "config/settings.py",
            "config/database.py",
            "models.py",
            "extract/kafka_consumer_v2.py",
            "transform/fact_to_wide.py"
        ]

        for file_path in key_files:
            full_path = os.path.join(etl_path, file_path)
            if os.path.exists(full_path):
                logger.info(f"key file exists: {file_path}")
            else:
                logger.warning(f"key file missing: {file_path}")

        logger.info("ETL environment validation completed")
        return True

    except Exception as e:
        logger.error(f"ETL environment validation failed: {e}")
        return False


def check_database_connection(**context):
    """check database connection"""
    import logging

    logger = logging.getLogger(__name__)

    try:
        # try to import database configuration
        sys.path.append("/opt/airflow/project_root/ETL")
        from config.database import engine
        from sqlalchemy import text

        # test database connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            if result.fetchone():
                logger.info("database connection successful")

                # check key tables
                tables_to_check = ['iaq_fact_v2', 'iaq_wide_v2']
                for table in tables_to_check:
                    count_result = conn.execute(
                        text(f"SELECT COUNT(*) FROM {table}"))
                    count = count_result.fetchone()[0]
                    logger.info(f"table {table}: {count:,} records")

                return True
            else:
                logger.error("database connection test failed")
                return False

    except Exception as e:
        logger.error(f"database connection check failed: {e}")
        return False


# define tasks
test_python_task_op = PythonOperator(
    task_id='test_python_task',
    python_callable=test_python_task,
    dag=dag
)

validate_environment_task = PythonOperator(
    task_id='validate_etl_environment',
    python_callable=validate_etl_environment,
    dag=dag
)

check_db_task = PythonOperator(
    task_id='check_database_connection',
    python_callable=check_database_connection,
    dag=dag
)

test_bash_task = BashOperator(
    task_id='test_bash_task',
    bash_command='echo "Bash task test successful! Current time: $(date)"',
    dag=dag
)

# define task dependencies
test_python_task_op >> validate_environment_task >> check_db_task >> test_bash_task
