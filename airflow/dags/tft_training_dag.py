"""
TFT模型训练 Airflow DAG
负责自动化模型训练任务的调度和执行
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.sensors.filesystem import FileSensor
from airflow.models import Variable
import logging
import os
import sys
import json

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
    'retry_delay': timedelta(minutes=10),
    'execution_timeout': timedelta(hours=6),
    'email': ['admin@yourcompany.com']
}

# 创建DAG
dag = DAG(
    'tft_training_pipeline',
    default_args=default_args,
    description='TFT模型训练流水线',
    schedule_interval='0 2 * * 0',  # 每周日凌晨2点运行
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'training', 'ml']
)

def check_training_prerequisites(**context):
    """检查训练前置条件"""
    try:
        # 切换到项目目录
        os.chdir(str(tft_project_path))
        
        from data.data_loader import IAQDataLoader
        
        # 检查数据可用性
        loader = IAQDataLoader()
        data_info = loader.get_data_info()
        
        # 检查数据量是否足够
        min_records = 30000  # 最少记录数
        if data_info['total_records'] < min_records:
            error_msg = f"数据不足: {data_info['total_records']} < {min_records}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # 检查数据时效性
        latest_time = data_info['time_range']['max_time']
        time_diff = datetime.now() - latest_time
        
        if time_diff > timedelta(days=3):
            logger.warning(f"数据较旧: 最新数据时间 {latest_time}")
        
        logger.info(f"训练前置条件检查通过: {data_info['total_records']} 条记录")
        
        # 推送数据信息到XCom
        context['task_instance'].xcom_push(key='data_info', value=data_info)
        
        return True
        
    except Exception as e:
        logger.error(f"训练前置条件检查失败: {e}")
        raise

def backup_current_model(**context):
    """备份当前模型"""
    try:
        from monitoring.ops_toolkit import SystemBackup
        
        backup_tool = SystemBackup()
        
        # 备份当前模型文件
        backup_path = backup_tool.backup_models()
        logger.info(f"当前模型已备份: {backup_path}")
        
        # 推送备份路径到XCom
        context['task_instance'].xcom_push(key='backup_path', value=backup_path)
        
        return backup_path
        
    except Exception as e:
        logger.error(f"模型备份失败: {e}")
        # 备份失败不应该阻止训练
        return None

def run_model_training(**context):
    """执行模型训练"""
    try:
        # 切换到项目目录
        os.chdir(str(tft_project_path))
        
        # 激活conda环境并运行训练
        training_cmd = f"""
        source ~/anaconda3/etc/profile.d/conda.sh && \
        conda activate tft_forecast && \
        python scripts/train_model_complete.py
        """
        
        import subprocess
        result = subprocess.run(training_cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode != 0:
            error_msg = f"训练失败: {result.stderr}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        logger.info("模型训练完成")
        logger.info(f"训练输出: {result.stdout}")
        
        # 检查训练结果文件
        checkpoints_dir = str(tft_project_path / "checkpoints")
        model_file = f"{checkpoints_dir}/best_model.ckpt"
        
        if not os.path.exists(model_file):
            error_msg = f"训练模型文件未生成: {model_file}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        # 生成训练会话ID
        session_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 推送训练结果到XCom
        context['task_instance'].xcom_push(key='training_session_id', value=session_id)
        context['task_instance'].xcom_push(key='model_path', value=model_file)
        
        return session_id
        
    except Exception as e:
        logger.error(f"模型训练失败: {e}")
        raise

def evaluate_trained_model(**context):
    """评估训练好的模型"""
    try:
        # 切换到项目目录
        os.chdir(str(tft_project_path))
        
        # 获取训练会话ID
        training_session_id = context['task_instance'].xcom_pull(task_ids='run_model_training', key='training_session_id')
        
        # 运行测试评估
        from evaluation.evaluation_manager import EvaluationManager
        
        evaluator = EvaluationManager()
        results = evaluator.run_test_evaluation(session_id=training_session_id)
        
        # 检查评估结果
        overall_mape = results.get('overall_mape', 100)
        
        # 性能阈值检查
        excellent_threshold = 10.0  # 优秀
        good_threshold = 20.0       # 良好
        acceptable_threshold = 30.0  # 可接受
        
        if overall_mape < excellent_threshold:
            performance_level = "excellent"
            deployment_decision = "immediate_production"
        elif overall_mape < good_threshold:
            performance_level = "good"
            deployment_decision = "shadow_deployment"
        elif overall_mape < acceptable_threshold:
            performance_level = "acceptable"
            deployment_decision = "extended_shadow"
        else:
            performance_level = "poor"
            deployment_decision = "reject"
        
        logger.info(f"模型评估完成: MAPE {overall_mape:.2f}%, 性能等级: {performance_level}")
        
        # 推送评估结果到XCom
        context['task_instance'].xcom_push(key='evaluation_results', value=results)
        context['task_instance'].xcom_push(key='performance_level', value=performance_level)
        context['task_instance'].xcom_push(key='deployment_decision', value=deployment_decision)
        
        return results
        
    except Exception as e:
        logger.error(f"模型评估失败: {e}")
        raise

def register_model_version(**context):
    """注册模型版本"""
    try:
        from monitoring.model_manager import ModelManager
        
        # 获取训练和评估结果
        training_session_id = context['task_instance'].xcom_pull(task_ids='run_model_training', key='training_session_id')
        evaluation_results = context['task_instance'].xcom_pull(task_ids='evaluate_trained_model', key='evaluation_results')
        performance_level = context['task_instance'].xcom_pull(task_ids='evaluate_trained_model', key='performance_level')
        
        # 注册模型版本
        model_manager = ModelManager()
        version_id = f"v{training_session_id}"
        
        model_info = {
            'version': version_id,
            'training_date': datetime.now(),
            'performance_metrics': evaluation_results,
            'performance_level': performance_level,
            'model_path': str(tft_project_path / "checkpoints" / "best_model.ckpt"),
            'status': 'trained'
        }
        
        model_manager.register_model(version_id, model_info)
        logger.info(f"模型版本已注册: {version_id}")
        
        # 推送版本信息到XCom
        context['task_instance'].xcom_push(key='model_version', value=version_id)
        
        return version_id
        
    except Exception as e:
        logger.error(f"模型版本注册失败: {e}")
        raise

def decide_deployment_strategy(**context):
    """决定部署策略"""
    try:
        deployment_decision = context['task_instance'].xcom_pull(task_ids='evaluate_trained_model', key='deployment_decision')
        model_version = context['task_instance'].xcom_pull(task_ids='register_model_version', key='model_version')
        performance_level = context['task_instance'].xcom_pull(task_ids='evaluate_trained_model', key='performance_level')
        
        logger.info(f"部署决策: {deployment_decision}, 模型版本: {model_version}, 性能等级: {performance_level}")
        
        # 更新Airflow变量
        if deployment_decision == "immediate_production":
            Variable.set("tft_current_model", model_version)
            Variable.set("tft_deployment_status", "production")
            logger.info(f"模型 {model_version} 直接部署到生产环境")
            
        elif deployment_decision in ["shadow_deployment", "extended_shadow"]:
            Variable.set("tft_shadow_model", model_version)
            Variable.set("tft_deployment_status", "shadow")
            Variable.set("shadow_start_time", datetime.now().isoformat())
            logger.info(f"模型 {model_version} 部署到Shadow环境")
            
        else:  # reject
            Variable.set("tft_deployment_status", "rejected")
            logger.warning(f"模型 {model_version} 性能不达标，拒绝部署")
        
        # 推送部署决策到XCom
        context['task_instance'].xcom_push(key='deployment_strategy', value=deployment_decision)
        
        return deployment_decision
        
    except Exception as e:
        logger.error(f"部署策略决策失败: {e}")
        raise

def send_training_notification(**context):
    """发送训练通知"""
    try:
        # 获取训练结果
        model_version = context['task_instance'].xcom_pull(task_ids='register_model_version', key='model_version')
        deployment_strategy = context['task_instance'].xcom_pull(task_ids='decide_deployment_strategy', key='deployment_strategy')
        evaluation_results = context['task_instance'].xcom_pull(task_ids='evaluate_trained_model', key='evaluation_results')
        
        # 构建通知消息
        overall_mape = evaluation_results.get('overall_mape', 'N/A')
        
        message = f"""
TFT模型训练完成通知

模型版本: {model_version}
训练时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
性能指标: MAPE {overall_mape}%
部署策略: {deployment_strategy}

详细评估结果:
{json.dumps(evaluation_results, indent=2, ensure_ascii=False)}

请检查训练结果并确认部署计划。
        """.strip()
        
        logger.info("TFT模型训练流水线完成")
        logger.info(message)
        
        # 这里可以集成邮件、Slack等通知方式
        
        return True
        
    except Exception as e:
        logger.error(f"发送训练通知失败: {e}")
        return True  # 通知失败不应该影响流程

# 定义任务

# 1. 检查训练前置条件
task_check_prerequisites = PythonOperator(
    task_id='check_training_prerequisites',
    python_callable=check_training_prerequisites,
    dag=dag
)

# 2. 备份当前模型
task_backup_model = PythonOperator(
    task_id='backup_current_model',
    python_callable=backup_current_model,
    dag=dag
)

# 3. 执行模型训练
task_train_model = PythonOperator(
    task_id='run_model_training',
    python_callable=run_model_training,
    dag=dag
)

# 4. 评估训练好的模型
task_evaluate_model = PythonOperator(
    task_id='evaluate_trained_model',
    python_callable=evaluate_trained_model,
    dag=dag
)

# 5. 注册模型版本
task_register_model = PythonOperator(
    task_id='register_model_version',
    python_callable=register_model_version,
    dag=dag
)

# 6. 决定部署策略
task_decide_deployment = PythonOperator(
    task_id='decide_deployment_strategy',
    python_callable=decide_deployment_strategy,
    dag=dag
)

# 7. 发送训练通知
task_send_notification = PythonOperator(
    task_id='send_training_notification',
    python_callable=send_training_notification,
    trigger_rule='all_done',
    dag=dag
)

# 8. 清理训练环境（可选）
task_cleanup = BashOperator(
    task_id='cleanup_training_environment',
    bash_command=f'cd {str(tft_project_path)} && find . -name "*.tmp" -delete && echo "Training environment cleaned"',
    dag=dag
)

# 定义任务依赖关系

# 并行执行前置检查和备份
[task_check_prerequisites, task_backup_model] >> task_train_model

# 训练完成后的评估流程
task_train_model >> task_evaluate_model >> task_register_model >> task_decide_deployment

# 所有任务完成后发送通知和清理
[task_decide_deployment, task_cleanup] >> task_send_notification

# 清理任务可以与决策任务并行
task_register_model >> task_cleanup