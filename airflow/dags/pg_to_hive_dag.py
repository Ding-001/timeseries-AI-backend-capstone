"""
Airflow DAG: PostgreSQL 到 Hive 增量数据同步
调度: 每月1号凌晨2点执行
功能: 同步IAQ历史数据到Hadoop
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago

default_args = {
    'owner': 'data-team',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
    'start_date': days_ago(1),
}

dag = DAG(
    'pg_to_hive_sync',
    default_args=default_args,
    description='IAQ数据增量同步到Hadoop',
    schedule_interval='0 2 1 * *',  # 每月1号凌晨2点
    catchup=False,
    max_active_runs=1,
    tags=['data-sync', 'hadoop', 'iaq']
)

def log_sync_start(**context):
    """记录同步开始"""
    import logging
    logging.info(f"开始数据同步任务: {context['ds']}")
    return f"sync_start_{context['ds']}"

def log_sync_end(**context):
    """记录同步结束"""
    import logging
    logging.info(f"数据同步任务完成: {context['ds']}")
    return f"sync_end_{context['ds']}"

# 任务定义
start_task = PythonOperator(
    task_id='log_sync_start',
    python_callable=log_sync_start,
    dag=dag,
)

# 同步事实表
sync_fact_table = BashOperator(
    task_id='sync_iaq_fact_table',
    bash_command="""
    cd /opt/airflow/dags/scripts && \
    python3 -c "import subprocess, os; print('Installing dependencies...'); subprocess.run(['pip3', 'install', '--quiet', 'psycopg2-binary'], check=False)" && \
    python3 airflow_sync.py iaq_fact_v2
    """,
    dag=dag,
    retries=2,
    retry_delay=timedelta(minutes=10),
)

# 同步宽表
sync_wide_table = BashOperator(
    task_id='sync_iaq_wide_table',
    bash_command="""
    cd /opt/airflow/dags/scripts && \
    python3 -c "import subprocess, os; print('Installing dependencies...'); subprocess.run(['pip3', 'install', '--quiet', 'psycopg2-binary'], check=False)" && \
    python3 airflow_sync.py iaq_wide_v2
    """,
    dag=dag,
    retries=2,
    retry_delay=timedelta(minutes=10),
)

# 同步预测表
sync_predictions_table = BashOperator(
    task_id='sync_iaq_predictions_table',
    bash_command="""
    cd /opt/airflow/dags/scripts && \
    python3 airflow_sync.py iaq_predictions_v2
    """,
    dag=dag,
    retries=2,
    retry_delay=timedelta(minutes=10),
)

# 数据质量检查
data_quality_check = BashOperator(
    task_id='data_quality_check',
    bash_command="""
    echo "执行数据质量检查..."
    echo "检查事实表数据量..."
    docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) as fact_count FROM iaq_fact_archive WHERE year=2024 AND month=12;" 2>/dev/null | grep -E '^[0-9]+$' | tail -1 || echo "0"
    
    echo "检查宽表数据量..."
    docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) as wide_count FROM iaq_wide_archive WHERE year=2024 AND month=12;" 2>/dev/null | grep -E '^[0-9]+$' | tail -1 || echo "0"
    
    echo "检查预测表数据量..."
    docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) as pred_count FROM iaq_predictions_archive WHERE year=2024 AND month=12;" 2>/dev/null | grep -E '^[0-9]+$' | tail -1 || echo "0"
    
    echo "数据质量检查完成"
    """,
    dag=dag,
)

# 清理旧的PG数据 (可选，谨慎使用)
cleanup_old_data = BashOperator(
    task_id='cleanup_old_pg_data',
    bash_command="""
    echo "清理PostgreSQL中超过1年的数据..."
    # 这里只是示例，实际使用需要谨慎
    # psql -h host.docker.internal -U postgres -d iaq_db -c "
    # DELETE FROM iaq_fact_v2 WHERE created_at < NOW() - INTERVAL '365 days';
    # DELETE FROM iaq_wide_v2 WHERE created_at < NOW() - INTERVAL '365 days';
    # "
    echo "PG数据清理已跳过，需要手动执行"
    """,
    dag=dag,
)

end_task = PythonOperator(
    task_id='log_sync_end',
    python_callable=log_sync_end,
    dag=dag,
)

# 定义任务依赖关系  
start_task >> [sync_fact_table, sync_wide_table, sync_predictions_table] >> data_quality_check >> cleanup_old_data >> end_task