"""
最简单的测试DAG
用于快速验证Airflow核心功能
"""

from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator

def hello_world():
    """最简单的Hello World任务"""
    print("🌍 Hello World from Airflow!")
    print("✅ 任务执行成功")
    return "success"

def add_numbers():
    """简单的数学计算任务"""
    result = 2 + 3
    print(f"🔢 计算结果: 2 + 3 = {result}")
    return result

# 创建最简单的DAG
simple_dag = DAG(
    'simple_test',
    description='最简单的测试DAG',
    schedule_interval=None,  # 手动触发
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=['test', 'simple']
)

# 任务1: Hello World
hello_task = PythonOperator(
    task_id='hello_world',
    python_callable=hello_world,
    dag=simple_dag
)

# 任务2: 简单计算
math_task = PythonOperator(
    task_id='math_calculation',
    python_callable=add_numbers,
    dag=simple_dag
)

# 设置依赖
hello_task >> math_task