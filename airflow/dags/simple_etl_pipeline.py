#!/usr/bin/env python3
"""
简化版ETL流水线 - 避免复杂依赖
"""
import os
import sys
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
    'simple_etl_pipeline',
    default_args=default_args,
    description='简化版ETL流水线 - 基础版本',
    schedule_interval=timedelta(hours=2),  # 每2小时运行一次
    catchup=False,
    tags=['etl', 'simple', 'production']
)

def check_environment(**context):
    """检查环境和路径"""
    import logging
    logger = logging.getLogger(__name__)
    
    logger.info("🔍 检查环境配置...")
    
    # 检查项目根目录
    project_root = "/opt/airflow"  # 改成 Airflow 默认工作目录

    if os.path.exists(project_root):
        logger.info(f"✅ 项目根目录存在: {project_root}")
        
        # 列出目录内容
        items = os.listdir(project_root)
        logger.info(f"项目目录内容: {items}")
        
        # 检查ETL目录
        etl_dir = os.path.join(project_root, "ETL")
        if os.path.exists(etl_dir):
            logger.info(f"✅ ETL目录存在: {etl_dir}")
        else:
            logger.warning(f"⚠️ ETL目录不存在: {etl_dir}")
            
        # 检查数据目录
        data_dir = os.path.join(project_root, "data")
        if os.path.exists(data_dir):
            logger.info(f"✅ 数据目录存在: {data_dir}")
        else:
            logger.warning(f"⚠️ 数据目录不存在: {data_dir}")
            
    else:
        logger.error(f"❌ 项目根目录不存在: {project_root}")
        raise Exception("项目根目录不存在")
    
    logger.info("✅ 环境检查完成")
    return True

def simulate_data_processing(**context):
    """模拟数据处理过程"""
    import logging
    import time
    
    logger = logging.getLogger(__name__)
    
    logger.info("🚀 开始数据处理...")
    
    # 模拟数据处理步骤
    steps = [
        "读取源数据",
        "数据清洗",
        "数据转换",
        "数据验证",
        "数据存储"
    ]
    
    for i, step in enumerate(steps, 1):
        logger.info(f"步骤 {i}/{len(steps)}: {step}")
        time.sleep(2)  # 模拟处理时间
    
    logger.info("✅ 数据处理完成")
    return True

def generate_report(**context):
    """生成执行报告"""
    import logging
    from datetime import datetime
    
    logger = logging.getLogger(__name__)
    
    # 获取执行上下文
    dag_run = context.get('dag_run')
    execution_date = context.get('execution_date')
    
    report = f"""
    📊 ETL执行报告
    
    执行时间: {execution_date}
    DAG运行ID: {dag_run.run_id if dag_run else 'N/A'}
    执行状态: 成功
    
    处理统计:
    - 环境检查: ✅ 通过
    - 数据处理: ✅ 完成
    - 报告生成: ✅ 完成
    
    生成时间: {datetime.now()}
    """
    
    logger.info(report)
    logger.info("✅ 报告生成完成")
    return True

# 定义任务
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

# 设置任务依赖关系
check_env_task >> process_data_task >> generate_report_task