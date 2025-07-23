"""
Airflow健康检查DAG
用于验证Airflow基础功能是否正常工作
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

def simple_python_task():
    """简单的Python任务"""
    import logging
    import os
    import sys
    
    logging.info("🎉 Python任务执行成功!")
    logging.info(f"Python版本: {sys.version}")
    logging.info(f"当前工作目录: {os.getcwd()}")
    logging.info(f"系统路径: {sys.path[:3]}...")  # 只显示前3个路径
    
    return "Python任务完成"

def check_environment():
    """检查环境变量和系统信息"""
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
    
    print("🔍 环境信息:")
    for key, value in info.items():
        print(f"  {key}: {value}")
    
    return info

# DAG默认参数
default_args = {
    'owner': 'admin',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=1),
}

# 创建DAG
dag = DAG(
    'health_check',
    default_args=default_args,
    description='Airflow健康检查DAG',
    schedule_interval=None,  # 手动触发
    catchup=False,
    tags=['test', 'health-check']
)

# 任务1: Bash命令测试
bash_task = BashOperator(
    task_id='bash_test',
    bash_command='echo "✅ Bash任务执行成功! 时间: $(date)"',
    dag=dag
)

# 任务2: Python环境测试
python_task = PythonOperator(
    task_id='python_test',
    python_callable=simple_python_task,
    dag=dag
)

# 任务3: 环境检查
env_check_task = PythonOperator(
    task_id='environment_check',
    python_callable=check_environment,
    dag=dag
)

# 任务4: 综合系统信息
system_info_task = BashOperator(
    task_id='system_info',
    bash_command='''
    echo "📊 系统资源信息:"
    echo "  内存使用: $(free -h | head -2)"
    echo "  磁盘使用: $(df -h / | tail -1)"
    echo "  进程数量: $(ps aux | wc -l)"
    echo "  网络连接: $(netstat -tan | grep LISTEN | wc -l) 个监听端口"
    echo "🎯 健康检查完成!"
    ''',
    dag=dag
)

# 设置任务依赖关系
bash_task >> python_task >> env_check_task >> system_info_task