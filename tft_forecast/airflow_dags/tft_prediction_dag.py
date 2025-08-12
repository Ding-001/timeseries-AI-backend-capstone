"""
TFT prediction system Airflow DAG
Responsible for scheduling and executing automated prediction tasks
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.sensors.filesystem import FileSensor
from airflow.hooks.postgres_hook import PostgresHook
from airflow.models import Variable
import logging
import os
import sys
import json

# Add project path
TFT_PROJECT_PATH = Variable.get("TFT_PROJECT_PATH", default_var="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast")
sys.path.append(TFT_PROJECT_PATH)

logger = logging.getLogger(__name__)

# DAG default parameters
default_args = {
    'owner': 'tft-team',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(hours=2),
    'email': ['admin@yourcompany.com']  # configure actual email
}

# Create DAG
dag = DAG(
    'tft_prediction_pipeline',
    default_args=default_args,
    description='TFT indoor air quality prediction pipeline',
    schedule_interval=timedelta(hours=2),  # run every 2 hours
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'prediction', 'iaq', 'ml']
)

def check_system_health(**context):
    """Check system health status"""
    try:
        from monitoring.system_monitor import SystemMonitor
        
        # 数据库配置（从Airflow变量获取）
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        monitor = SystemMonitor(db_config)
        health = monitor.check_system_health()
        
        # 检查关键指标
        if not health.overall_healthy:
            error_msg = f"系统健康检查失败: {health.alerts}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # 检查资源使用率
        if health.cpu_usage > 90 or health.memory_usage > 95:
            error_msg = f"系统资源不足: CPU {health.cpu_usage}%, 内存 {health.memory_usage}%"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        logger.info(f"系统健康检查通过: CPU {health.cpu_usage}%, 内存 {health.memory_usage}%")
        
        # 将健康状态推送到XCom
        context['task_instance'].xcom_push(key='system_health', value={
            'overall_healthy': health.overall_healthy,
            'cpu_usage': health.cpu_usage,
            'memory_usage': health.memory_usage,
            'disk_usage': health.disk_usage,
            'database_status': health.database_status,
            'model_status': health.model_status
        })
        
        return True
        
    except Exception as e:
        logger.error(f"系统健康检查失败: {e}")
        raise

def check_data_availability(**context):
    """检查数据可用性"""
    try:
        from data.data_loader import IAQDataLoader
        
        loader = IAQDataLoader()
        data_info = loader.get_data_info()
        
        # 检查数据时效性
        latest_time = data_info['time_range']['max_time']
        time_diff = datetime.now() - latest_time
        
        if time_diff > timedelta(hours=6):
            error_msg = f"数据过期: 最新数据时间 {latest_time}, 距现在 {time_diff}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # 检查数据完整性
        min_records = 1000  # 最少记录数
        if data_info['total_records'] < min_records:
            error_msg = f"数据不足: 总记录数 {data_info['total_records']} < {min_records}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        logger.info(f"数据可用性检查通过: {data_info['total_records']} 条记录")
        
        # 推送数据信息到XCom
        context['task_instance'].xcom_push(key='data_info', value=data_info)
        
        return True
        
    except Exception as e:
        logger.error(f"数据可用性检查失败: {e}")
        raise

def validate_model_files(**context):
    """验证模型文件"""
    try:
        required_files = [
            "checkpoints/best_model.ckpt",
            "checkpoints/training_dataset.pkl",
            "checkpoints/validation_dataset.pkl"
        ]
        
        missing_files = []
        for file_path in required_files:
            full_path = os.path.join(TFT_PROJECT_PATH, file_path)
            if not os.path.exists(full_path):
                missing_files.append(file_path)
        
        if missing_files:
            error_msg = f"模型文件缺失: {missing_files}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # 检查文件大小（避免空文件）
        for file_path in required_files:
            full_path = os.path.join(TFT_PROJECT_PATH, file_path)
            file_size = os.path.getsize(full_path)
            if file_size < 1024:  # 小于1KB
                error_msg = f"模型文件异常小: {file_path} ({file_size} bytes)"
                logger.error(error_msg)
                raise Exception(error_msg)
        
        logger.info("模型文件验证通过")
        return True
        
    except Exception as e:
        logger.error(f"模型文件验证失败: {e}")
        raise

def run_prediction(**context):
    """执行预测"""
    try:
        # 切换到项目目录
        os.chdir(TFT_PROJECT_PATH)
        
        from prediction.predictor import TFTPredictor
        
        # 创建预测器
        predictor = TFTPredictor()
        
        # 执行预测
        success = predictor.predict_and_save()
        
        if not success:
            error_msg = "预测执行失败"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        logger.info("预测执行成功")
        
        # 推送预测结果信息到XCom
        context['task_instance'].xcom_push(key='prediction_success', value=True)
        
        return True
        
    except Exception as e:
        logger.error(f"预测执行失败: {e}")
        raise

def validate_prediction_quality(**context):
    """验证预测质量"""
    try:
        from prediction.quality_checker import PredictionQualityChecker, BusinessRules
        from prediction.db_writer import PredictionDBWriter
        
        # 创建业务规则
        business_rules = BusinessRules(
            co2_range=(300, 1500),
            temperature_range=(16, 32),
            humidity_range=(25, 75),
            occupancy_range=(0, 8),
            comfort_co2_threshold=800
        )
        
        # 获取最新预测数据
        db_writer = PredictionDBWriter()
        latest_predictions = db_writer.get_latest_predictions(limit=1000)
        
        if latest_predictions.empty:
            error_msg = "没有找到预测数据进行质量检查"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # 执行质量检查
        quality_checker = PredictionQualityChecker(business_rules)
        quality_result = quality_checker.check_prediction_quality(latest_predictions)
        
        # 检查质量分数
        min_quality_score = float(Variable.get("MIN_QUALITY_SCORE", "70.0"))
        if quality_result.confidence_score < min_quality_score:
            error_msg = f"预测质量不达标: {quality_result.confidence_score} < {min_quality_score}"
            logger.warning(error_msg)
            # 注意：这里使用warning而不是error，允许流程继续，但会记录问题
        
        logger.info(f"预测质量检查完成: 得分 {quality_result.confidence_score}")
        
        # 推送质量信息到XCom
        context['task_instance'].xcom_push(key='quality_score', value=quality_result.confidence_score)
        context['task_instance'].xcom_push(key='quality_passed', value=quality_result.passed)
        
        return True
        
    except Exception as e:
        logger.error(f"预测质量验证失败: {e}")
        raise

def check_and_alert(**context):
    """检查系统状态并发送警报"""
    try:
        from monitoring.alert_manager import AlertManager
        from monitoring.system_monitor import SystemMonitor
        
        # 数据库配置
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        # 创建监控器和警报管理器
        system_monitor = SystemMonitor(db_config)
        alert_manager = AlertManager()
        
        # 执行监控和警报检查
        result = alert_manager.monitor_and_alert(system_monitor)
        
        # 如果有严重警报，发送通知
        triggered_alerts = result.get('triggered_alerts', [])
        critical_alerts = [a for a in triggered_alerts if a['level'] == 'critical']
        
        if critical_alerts:
            logger.warning(f"发现 {len(critical_alerts)} 个严重警报")
            # 这里可以集成更多的通知机制
        
        logger.info(f"监控检查完成，触发 {len(triggered_alerts)} 个警报")
        
        # 推送警报信息到XCom
        context['task_instance'].xcom_push(key='alerts_count', value=len(triggered_alerts))
        context['task_instance'].xcom_push(key='critical_alerts_count', value=len(critical_alerts))
        
        return True
        
    except Exception as e:
        logger.error(f"监控和警报检查失败: {e}")
        raise

def cleanup_old_data(**context):
    """清理旧数据"""
    try:
        from monitoring.ops_toolkit import OpsToolkit
        
        # 数据库配置
        db_config = {
            'host': Variable.get("DB_HOST", "localhost"),
            'port': int(Variable.get("DB_PORT", "5433")),
            'database': Variable.get("DB_NAME", "app"),
            'user': Variable.get("DB_USER", "postgres"),
            'password': Variable.get("DB_PASSWORD", "changethis")
        }
        
        ops = OpsToolkit(db_config)
        
        # 执行轻量级维护（不包括完整清理）
        result = ops.maintenance_routine(full_cleanup=False)
        
        if not result['success']:
            logger.warning(f"维护任务部分失败: {result.get('error', '未知错误')}")
        
        logger.info("数据清理完成")
        
        # 推送清理结果到XCom
        context['task_instance'].xcom_push(key='cleanup_result', value=result)
        
        return True
        
    except Exception as e:
        logger.error(f"数据清理失败: {e}")
        # 清理失败不应该阻止整个流程
        return True

def send_success_notification(**context):
    """发送成功通知"""
    try:
        # 从XCom获取任务结果
        ti = context['task_instance']
        
        system_health = ti.xcom_pull(task_ids='check_system_health', key='system_health')
        quality_score = ti.xcom_pull(task_ids='validate_prediction_quality', key='quality_score')
        alerts_count = ti.xcom_pull(task_ids='check_and_alert', key='alerts_count')
        
        # 构建通知消息
        message = f"""
TFT预测流水线执行成功

执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
系统健康: {'正常' if system_health.get('overall_healthy') else '异常'}
预测质量: {quality_score:.1f}/100
触发警报: {alerts_count} 个

流水线已成功完成所有任务。
        """.strip()
        
        logger.info("预测流水线执行成功")
        logger.info(message)
        
        # 这里可以集成邮件、Slack等通知方式
        # 例如：send_email(message) 或 send_slack_message(message)
        
        return True
        
    except Exception as e:
        logger.error(f"发送成功通知失败: {e}")
        return True  # 通知失败不应该影响流程

# 定义任务

# 1. 系统健康检查
task_check_health = PythonOperator(
    task_id='check_system_health',
    python_callable=check_system_health,
    dag=dag
)

# 2. 数据可用性检查
task_check_data = PythonOperator(
    task_id='check_data_availability',
    python_callable=check_data_availability,
    dag=dag
)

# 3. 模型文件验证
task_validate_models = PythonOperator(
    task_id='validate_model_files',
    python_callable=validate_model_files,
    dag=dag
)

# 4. 执行预测
task_run_prediction = PythonOperator(
    task_id='run_prediction',
    python_callable=run_prediction,
    dag=dag
)

# 5. 预测质量验证
task_validate_quality = PythonOperator(
    task_id='validate_prediction_quality',
    python_callable=validate_prediction_quality,
    dag=dag
)

# 6. 监控和警报
task_check_alerts = PythonOperator(
    task_id='check_and_alert',
    python_callable=check_and_alert,
    dag=dag
)

# 7. 清理旧数据
task_cleanup = PythonOperator(
    task_id='cleanup_old_data',
    python_callable=cleanup_old_data,
    dag=dag
)

# 8. 发送成功通知
task_notify_success = PythonOperator(
    task_id='send_success_notification',
    python_callable=send_success_notification,
    trigger_rule='all_success',
    dag=dag
)

# 9. 备用任务：Bash命令执行预测（如果Python任务失败）
task_backup_prediction = BashOperator(
    task_id='backup_prediction_bash',
    bash_command=f'cd {TFT_PROJECT_PATH} && python -m prediction.predictor',
    dag=dag
)

# 定义任务依赖关系
# 并行执行初始检查
[task_check_health, task_check_data, task_validate_models] >> task_run_prediction

# 预测完成后的后续任务
task_run_prediction >> [task_validate_quality, task_check_alerts]

# 质量验证和警报检查完成后进行清理
[task_validate_quality, task_check_alerts] >> task_cleanup

# 所有任务完成后发送通知
task_cleanup >> task_notify_success

# 如果主预测任务失败，尝试备用方案
task_run_prediction >> task_backup_prediction
task_backup_prediction >> task_validate_quality