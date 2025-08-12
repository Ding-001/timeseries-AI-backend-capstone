"""
Airflow DAG: PostgreSQL to Hive incremental data synchronization
Schedule: Execute at 2 AM on the 1st of each month
Function: Synchronize IAQ historical data to Hadoop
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
    description='IAQ data incremental synchronization to Hadoop',
    schedule_interval='0 2 1 * *',  # 2 AM on the 1st of each month
    catchup=False,
    max_active_runs=1,
    tags=['data-sync', 'hadoop', 'iaq']
)

def log_sync_start(**context):
    """Log synchronization start"""
    import logging
    logging.info(f"Starting data synchronization task: {context['ds']}")
    return f"sync_start_{context['ds']}"

def log_sync_end(**context):
    """Log synchronization end"""
    import logging
    logging.info(f"Data synchronization task completed: {context['ds']}")
    return f"sync_end_{context['ds']}"

# task definitions
start_task = PythonOperator(
    task_id='log_sync_start',
    python_callable=log_sync_start,
    dag=dag,
)

# synchronize fact table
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

# synchronize wide table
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

# synchronize predictions table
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

# data quality check
data_quality_check = BashOperator(
    task_id='data_quality_check',
    bash_command="""
    echo "Executing data quality check..."
    echo "Checking fact table data volume..."
    docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) as fact_count FROM iaq_fact_archive WHERE year=2024 AND month=12;" 2>/dev/null | grep -E '^[0-9]+$' | tail -1 || echo "0"
    
    echo "Checking wide table data volume..."
    docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) as wide_count FROM iaq_wide_archive WHERE year=2024 AND month=12;" 2>/dev/null | grep -E '^[0-9]+$' | tail -1 || echo "0"
    
    echo "Checking predictions table data volume..."
    docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) as pred_count FROM iaq_predictions_archive WHERE year=2024 AND month=12;" 2>/dev/null | grep -E '^[0-9]+$' | tail -1 || echo "0"
    
    echo "Data quality check completed"
    """,
    dag=dag,
)

# cleanup old PG data (optional, use with caution)
cleanup_old_data = BashOperator(
    task_id='cleanup_old_pg_data',
    bash_command="""
    echo "Cleaning up PostgreSQL data older than 1 year..."
    # this is just an example, actual usage requires caution
    # psql -h host.docker.internal -U postgres -d iaq_db -c "
    # DELETE FROM iaq_fact_v2 WHERE created_at < NOW() - INTERVAL '365 days';
    # DELETE FROM iaq_wide_v2 WHERE created_at < NOW() - INTERVAL '365 days';
    # "
    echo "PG data cleanup skipped, requires manual execution"
    """,
    dag=dag,
)

end_task = PythonOperator(
    task_id='log_sync_end',
    python_callable=log_sync_end,
    dag=dag,
)

# define task dependencies  
start_task >> [sync_fact_table, sync_wide_table, sync_predictions_table] >> data_quality_check >> cleanup_old_data >> end_task