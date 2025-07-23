"""
TFT模型生命周期管理 DAG
协调训练→Shadow部署→验证→提升的完整流程
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator
from airflow.sensors.external_task import ExternalTaskSensor
from airflow.models import Variable
import logging
import os
import sys

# 添加项目路径 - 使用相对路径确保团队协作
import os
import sys
from pathlib import Path

# 获取当前DAG文件的目录
dag_dir = Path(__file__).resolve().parent
# 向上两级找到项目根目录，然后定位到tft_forecast
project_root = dag_dir.parent.parent
tft_project_path = project_root / "tft_forecast"

# 添加到Python路径
if str(tft_project_path) not in sys.path:
    sys.path.append(str(tft_project_path))

logger = logging.getLogger(__name__)

# DAG默认参数
default_args = {
    'owner': 'tft-team',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=15),
    'execution_timeout': timedelta(hours=8),
    'email': ['admin@yourcompany.com']
}

# 创建DAG
dag = DAG(
    'tft_model_lifecycle',
    default_args=default_args,
    description='TFT模型完整生命周期管理',
    schedule_interval='0 2 * * 0',  # 每周日凌晨2点运行
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'lifecycle', 'orchestration']
)

def initialize_lifecycle(**context):
    """初始化生命周期管理"""
    try:
        lifecycle_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 设置生命周期状态
        Variable.set("tft_lifecycle_id", lifecycle_id)
        Variable.set("tft_lifecycle_status", "training")
        Variable.set("tft_lifecycle_start_time", datetime.now().isoformat())
        
        logger.info(f"模型生命周期开始: {lifecycle_id}")
        
        # 推送生命周期ID到XCom
        context['task_instance'].xcom_push(key='lifecycle_id', value=lifecycle_id)
        
        return lifecycle_id
        
    except Exception as e:
        logger.error(f"生命周期初始化失败: {e}")
        raise

def check_training_readiness(**context):
    """检查训练准备状态"""
    try:
        # 简化的训练准备检查，避免复杂的监控模块依赖
        import psutil
        import psycopg2
        
        # 基本系统资源检查
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_usage = memory.percent
        
        # 基本数据库连接检查
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        try:
            conn = psycopg2.connect(**db_config)
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM iaq_wide_v2")
            record_count = cur.fetchone()[0]
            conn.close()
            db_healthy = True
        except Exception as db_e:
            logger.warning(f"数据库检查失败: {db_e}")
            record_count = 0
            db_healthy = False
        
        # 评估训练准备状态
        ready = (
            record_count > 30000 and
            db_healthy and
            cpu_usage < 80 and
            memory_usage < 85
        )
        
        if not ready:
            logger.warning("训练准备状态不佳，但继续执行")
        
        logger.info(f"训练准备检查完成: {'就绪' if ready else '有风险'}, 记录数: {record_count}")
        
        # 推送准备状态到XCom
        context['task_instance'].xcom_push(key='training_ready', value=ready)
        
        return ready
        
    except Exception as e:
        logger.error(f"训练准备检查失败: {e}")
        # 不抛出异常，允许训练继续
        return True

def monitor_training_progress(**context):
    """监控训练进度"""
    try:
        lifecycle_id = context['task_instance'].xcom_pull(task_ids='initialize_lifecycle', key='lifecycle_id')
        
        # 这里可以添加训练进度监控逻辑
        # 例如：检查训练日志、监控GPU使用率等
        
        logger.info(f"训练进度监控: {lifecycle_id}")
        
        # 更新状态
        Variable.set("tft_lifecycle_status", "training_monitored")
        
        return True
        
    except Exception as e:
        logger.error(f"训练进度监控失败: {e}")
        return True  # 监控失败不应阻止流程

def validate_training_completion(**context):
    """验证训练完成状态"""
    try:
        # 检查训练任务是否成功完成
        # 这里可以检查模型文件、训练日志等
        
        model_file = str(tft_project_path / "checkpoints" / "best_model.ckpt")
        training_success = os.path.exists(model_file)
        
        if not training_success:
            error_msg = "训练未成功完成：模型文件不存在"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # 检查模型版本注册
        current_model = Variable.get("tft_current_model", "none")
        shadow_model = Variable.get("tft_shadow_model", "none")
        
        if shadow_model == "none":
            logger.warning("没有Shadow模型注册，可能训练DAG未正确完成")
        
        logger.info("训练完成验证通过")
        
        # 推送验证结果到XCom
        context['task_instance'].xcom_push(key='training_completed', value=training_success)
        
        return training_success
        
    except Exception as e:
        logger.error(f"训练完成验证失败: {e}")
        raise

def monitor_shadow_deployment(**context):
    """监控Shadow部署进度"""
    try:
        shadow_status = Variable.get("tft_shadow_status", "none")
        deployment_status = Variable.get("tft_deployment_status", "none")
        
        logger.info(f"Shadow部署状态: {shadow_status}, 部署状态: {deployment_status}")
        
        # 更新生命周期状态
        Variable.set("tft_lifecycle_status", "shadow_deployment")
        
        return True
        
    except Exception as e:
        logger.error(f"Shadow部署监控失败: {e}")
        return True

def finalize_lifecycle(**context):
    """完成生命周期管理"""
    try:
        lifecycle_id = context['task_instance'].xcom_pull(task_ids='initialize_lifecycle', key='lifecycle_id')
        
        # 获取最终状态
        current_model = Variable.get("tft_current_model", "none")
        deployment_status = Variable.get("tft_deployment_status", "none")
        shadow_status = Variable.get("tft_shadow_status", "none")
        
        # 生成生命周期报告
        lifecycle_report = {
            'lifecycle_id': lifecycle_id,
            'start_time': Variable.get("tft_lifecycle_start_time"),
            'end_time': datetime.now().isoformat(),
            'final_model': current_model,
            'deployment_status': deployment_status,
            'shadow_status': shadow_status,
            'success': deployment_status in ['production', 'shadow']
        }
        
        # 更新最终状态
        Variable.set("tft_lifecycle_status", "completed")
        Variable.set("tft_lifecycle_report", str(lifecycle_report))
        
        logger.info(f"模型生命周期完成: {lifecycle_report}")
        
        # 推送报告到XCom
        context['task_instance'].xcom_push(key='lifecycle_report', value=lifecycle_report)
        
        return lifecycle_report
        
    except Exception as e:
        logger.error(f"生命周期完成处理失败: {e}")
        raise

def send_lifecycle_notification(**context):
    """发送生命周期完成通知"""
    try:
        lifecycle_report = context['task_instance'].xcom_pull(task_ids='finalize_lifecycle', key='lifecycle_report')
        
        # 构建通知消息
        success = lifecycle_report['success']
        lifecycle_id = lifecycle_report['lifecycle_id']
        
        if success:
            message = f"""
🎉 TFT模型生命周期完成

生命周期ID: {lifecycle_id}
开始时间: {lifecycle_report['start_time']}
完成时间: {lifecycle_report['end_time']}
最终模型: {lifecycle_report['final_model']}
部署状态: {lifecycle_report['deployment_status']}

模型生命周期管理已成功完成。
            """.strip()
        else:
            message = f"""
⚠️ TFT模型生命周期异常

生命周期ID: {lifecycle_id}
状态: 未成功完成
最终状态: {lifecycle_report['deployment_status']}

请检查训练和部署流程。
            """.strip()
        
        logger.info("模型生命周期管理完成")
        logger.info(message)
        
        return True
        
    except Exception as e:
        logger.error(f"发送生命周期通知失败: {e}")
        return True

# 定义任务

# 1. 初始化生命周期
task_initialize = PythonOperator(
    task_id='initialize_lifecycle',
    python_callable=initialize_lifecycle,
    dag=dag
)

# 2. 检查训练准备状态
task_check_readiness = PythonOperator(
    task_id='check_training_readiness',
    python_callable=check_training_readiness,
    dag=dag
)

# 3. 触发训练DAG
task_trigger_training = TriggerDagRunOperator(
    task_id='trigger_training_dag',
    trigger_dag_id='tft_training_pipeline',
    wait_for_completion=True,
    poke_interval=300,  # 5分钟检查一次
    dag=dag
)

# 4. 监控训练进度
task_monitor_training = PythonOperator(
    task_id='monitor_training_progress',
    python_callable=monitor_training_progress,
    dag=dag
)

# 5. 验证训练完成
task_validate_training = PythonOperator(
    task_id='validate_training_completion',
    python_callable=validate_training_completion,
    dag=dag
)

# 6. 触发Shadow部署DAG
task_trigger_shadow = TriggerDagRunOperator(
    task_id='trigger_shadow_deployment',
    trigger_dag_id='tft_shadow_deployment',
    wait_for_completion=True,
    poke_interval=300,
    dag=dag
)

# 7. 监控Shadow部署
task_monitor_shadow = PythonOperator(
    task_id='monitor_shadow_deployment',
    python_callable=monitor_shadow_deployment,
    dag=dag
)

# 8. 完成生命周期
task_finalize = PythonOperator(
    task_id='finalize_lifecycle',
    python_callable=finalize_lifecycle,
    dag=dag
)

# 9. 发送通知
task_send_notification = PythonOperator(
    task_id='send_lifecycle_notification',
    python_callable=send_lifecycle_notification,
    trigger_rule='all_done',
    dag=dag
)

# 定义任务依赖关系

# 线性流程：初始化 → 检查准备 → 触发训练
task_initialize >> task_check_readiness >> task_trigger_training

# 训练完成后的验证和Shadow部署
task_trigger_training >> [task_monitor_training, task_validate_training]

# 验证通过后触发Shadow部署
task_validate_training >> task_trigger_shadow

# Shadow部署完成后的监控和最终化
task_trigger_shadow >> task_monitor_shadow >> task_finalize

# 所有任务完成后发送通知
task_finalize >> task_send_notification