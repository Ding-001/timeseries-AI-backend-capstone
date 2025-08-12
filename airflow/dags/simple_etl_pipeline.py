#!/usr/bin/env python3
"""
simplified ETL pipeline - avoid complex dependencies
"""
import os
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
    'simple_etl_pipeline',
    default_args=default_args,
    description='simplified ETL pipeline - basic version',
    schedule_interval=timedelta(hours=2),  # run every 2 hours
    catchup=False,
    tags=['etl', 'simple', 'production']
)


def check_environment(**context):
    """check environment and paths"""
    import logging
    logger = logging.getLogger(__name__)

    logger.info("check environment configuration...")

    # check project root directory
    project_root = "/opt/airflow"  # change to Airflow default working directory

    if os.path.exists(project_root):
        logger.info(f"project root directory exists: {project_root}")

        # list directory contents
        items = os.listdir(project_root)
        logger.info(f"project directory contents: {items}")

        # check ETL directory
        etl_dir = os.path.join(project_root, "ETL")
        if os.path.exists(etl_dir):
            logger.info(f"ETL directory exists: {etl_dir}")
        else:
            logger.warning(f"ETL directory does not exist: {etl_dir}")

        # check data directory
        data_dir = os.path.join(project_root, "data")
        if os.path.exists(data_dir):
            logger.info(f"data directory exists: {data_dir}")
        else:
            logger.warning(f"data directory does not exist: {data_dir}")

    else:
        logger.error(f"project root directory does not exist: {project_root}")
        raise Exception("project root directory does not exist")

    logger.info("environment check completed")
    return True


def simulate_data_processing(**context):
    """simulate data processing process"""
    import logging
    import time

    logger = logging.getLogger(__name__)

    logger.info("start data processing...")

    # simulate data processing steps
    steps = [
        "read source data",
        "data cleaning",
        "data transformation",
        "data validation",
        "data storage"
    ]

    for i, step in enumerate(steps, 1):
        logger.info(f"step {i}/{len(steps)}: {step}")
        time.sleep(2)  # simulate processing time

    logger.info("data processing completed")
    return True


def generate_report(**context):
    """generate execution report"""
    import logging
    from datetime import datetime

    logger = logging.getLogger(__name__)

    # get execution context
    dag_run = context.get('dag_run')
    execution_date = context.get('execution_date')

    report = f"""
    ETL execution report
    
    execution time: {execution_date}
    DAG run ID: {dag_run.run_id if dag_run else 'N/A'}
    execution status: success
    
    processing statistics:
    - environment check: passed
    - data processing: completed
    - report generation: completed
    
    generation time: {datetime.now()}
    """

    logger.info(report)
    logger.info("report generated successfully")
    return True


# define tasks
check_env_task = PythonOperator(
    task_id='check_environment',
    python_callable=check_environment,
    dag=dag
)

process_data_task = PythonOperator(
    task_id='simulate_data_processing',
    python_callable=simulate_data_processing,
    dag=dag
)

generate_report_task = PythonOperator(
    task_id='generate_report',
    python_callable=generate_report,
    dag=dag
)

# define task dependencies
check_env_task >> process_data_task >> generate_report_task
