#!/usr/bin/env python3
"""
简化版ETL测试DAG - 用于验证Airflow部署
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python_operator import PythonOperator
from airflow.operators.bash_operator import BashOperator
from airflow.utils.dates import days_ago

# 默认参数
default_args = {
    'owner': 'etl_team',
    'depends_on_past': False,
    'start_date': days_ago(1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# 创建DAG
dag = DAG(
    'test_etl_pipeline',
    default_args=default_args,
    description='测试ETL流水线 - 验证Airflow部署',
    schedule_interval=timedelta(hours=24),  # 每天运行一次
    catchup=False,
    tags=['test', 'etl', 'validation']
)

def test_python_task(**context):
    """测试Python任务"""
    import logging
    logger = logging.getLogger(__name__)
    
    logger.info("🧪 Python任务测试开始")
    logger.info(f"DAG运行ID: {context['dag_run'].run_id}")
    logger.info(f"执行时间: {context['execution_date']}")
    logger.info("✅ Python任务测试成功")
    
    return "success"

def validate_etl_environment(**context):
    """验证ETL环境"""
    import logging
    import os
    import sys
    
    logger = logging.getLogger(__name__)
    
    try:
        # 检查ETL路径
        etl_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL"
        if os.path.exists(etl_path):
            logger.info(f"✅ ETL路径存在: {etl_path}")
        else:
            logger.error(f"❌ ETL路径不存在: {etl_path}")
            return False
        
        # 检查关键文件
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
                logger.info(f"✅ 关键文件存在: {file_path}")
            else:
                logger.warning(f"⚠️ 关键文件缺失: {file_path}")
        
        logger.info("✅ ETL环境验证完成")
        return True
        
    except Exception as e:
        logger.error(f"❌ ETL环境验证失败: {e}")
        return False

def check_database_connection(**context):
    """检查数据库连接"""
    import logging
    
    logger = logging.getLogger(__name__)
    
    try:
        # 尝试导入数据库配置
        sys.path.append("/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL")
        from config.database import engine
        from sqlalchemy import text
        
        # 测试数据库连接
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            if result.fetchone():
                logger.info("✅ 数据库连接正常")
                
                # 检查关键表
                tables_to_check = ['iaq_fact_v2', 'iaq_wide_v2']
                for table in tables_to_check:
                    count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = count_result.fetchone()[0]
                    logger.info(f"✅ 表 {table}: {count:,} 条记录")
                
                return True
            else:
                logger.error("❌ 数据库连接测试失败")
                return False
        
    except Exception as e:
        logger.error(f"❌ 数据库连接检查失败: {e}")
        return False

# 定义任务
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
    bash_command='echo "🎉 Bash任务测试成功！当前时间: $(date)"',
    dag=dag
)

# 设置任务依赖关系
test_python_task_op >> validate_environment_task >> check_db_task >> test_bash_task