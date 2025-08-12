"""
health check DAG for airflow
verify basic functionality of airflow
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator


def simple_python_task():
    """simple python task"""
    import logging
    import os
    import sys

    logging.info("Python task executed successfully!")
    logging.info(f"Python version: {sys.version}")
    logging.info(f"current working directory: {os.getcwd()}")
    logging.info(f"system path: {sys.path[:3]}...")  # only show first 3 paths

    return "Python task completed"


def check_environment():
    """check environment variables and system information"""
    import os
    import platform

    info = {
        'hostname': platform.node(),
        'platform': platform.platform(),
        'python_version': platform.python_version(),
        'user': os.environ.get('USER', 'unknown'),
        'airflow_home': os.environ.get('AIRFLOW_HOME', 'not_set'),
        'working_dir': os.getcwd()
    }

    print("environment information:")
    for key, value in info.items():
        print(f"  {key}: {value}")

    return info


# DAG default arguments
default_args = {
    'owner': 'admin',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=1),
}

# create DAG
dag = DAG(
    'health_check',
    default_args=default_args,
    description='Airflow health check DAG',
    schedule_interval=None,  # manually trigger
    catchup=False,
    tags=['test', 'health-check']
)

# task 1: Bash command test
bash_task = BashOperator(
    task_id='bash_test',
    bash_command='echo "Bash task executed successfully! Time: $(date)"',
    dag=dag
)

# task 2: Python environment test
python_task = PythonOperator(
    task_id='python_test',
    python_callable=simple_python_task,
    dag=dag
)

# task 3: environment check
env_check_task = PythonOperator(
    task_id='environment_check',
    python_callable=check_environment,
    dag=dag
)

# task 4: comprehensive system information
system_info_task = BashOperator(
    task_id='system_info',
    bash_command='''
    echo "system resource information:"
    echo "  memory usage: $(free -h | head -2)"
    echo "  disk usage: $(df -h / | tail -1)"
    echo "  process count: $(ps aux | wc -l)"
    echo "  network connections: $(netstat -tan | grep LISTEN | wc -l) listening ports"
    echo "health check completed!"
    ''',
    dag=dag
)

# set task dependencies
bash_task >> python_task >> env_check_task >> system_info_task
