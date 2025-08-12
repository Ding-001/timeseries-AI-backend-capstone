"""
simplest test DAG
for quick verification of Airflow core functionality
"""

from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator


def hello_world():
    """simplest Hello World task"""
    print("Hello World from Airflow!")
    print("task executed successfully")
    return "success"


def add_numbers():
    """simple math calculation task"""
    result = 2 + 3
    print(f"calculation result: 2 + 3 = {result}")
    return result


# create simplest DAG
simple_dag = DAG(
    'simple_test',
    description='simplest test DAG',
    schedule_interval=None,  # manual trigger
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=['test', 'simple']
)

# task 1: Hello World
hello_task = PythonOperator(
    task_id='hello_world',
    python_callable=hello_world,
    dag=simple_dag
)

# task 2: simple calculation
math_task = PythonOperator(
    task_id='math_calculation',
    python_callable=add_numbers,
    dag=simple_dag
)

# set dependencies
hello_task >> math_task
