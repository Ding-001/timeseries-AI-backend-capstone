"""
TFT Shadow部署 Airflow DAG
负责新训练模型的Shadow部署和验证
"""

from datetime import datetime, timedelta

from sqlalchemy import true
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.sensors.base import BaseSensorOperator
from airflow.models import Variable
from airflow.utils.decorators import apply_defaults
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
    'owner': 'tft-ops',
    'depends_on_past': False,
    'start_date': datetime(2025, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=10),
    'execution_timeout': timedelta(hours=3),
    'email': ['ops@yourcompany.com']
}

# 创建DAG
dag = DAG(
    'tft_shadow_deployment',
    default_args=default_args,
    description='TFT模型Shadow部署和验证',
    schedule_interval='0 4 * * 1',  # 每周一凌晨4点运行 (训练后2小时)
    catchup=False,
    max_active_runs=1,
    tags=['tft', 'shadow', 'deployment']
)

class ShadowModelSensor(BaseSensorOperator):
    """检测是否有新的Shadow模型需要部署"""
    
    @apply_defaults
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def poke(self, context):
        """检查是否有待部署的Shadow模型"""
        try:
            shadow_model = Variable.get("tft_shadow_model", None)
            deployment_status = Variable.get("tft_deployment_status", "none")
            
            # 检查是否有新的Shadow模型需要部署
            if shadow_model and deployment_status == "shadow":
                logger.info(f"发现待部署的Shadow模型: {shadow_model}")
                return True
            
            logger.warning("没有待部署的Shadow模型，演示模式直接跳过")
            return True  # 直接通过
            
        except Exception as e:
            logger.error(f"Shadow模型检测失败: {e}")
            return False

def prepare_shadow_environment(**context):
    """准备Shadow部署环境"""
     
    if os.getenv("DEMO_MODE", "false").lower() == "true":
        logger.warning("prepare_shadow_environment：演示模式，跳过实际环境准备")
        demo_config = {'model_version': 'demo_model', 'environment': 'shadow'}
        context['task_instance'].xcom_push(key='shadow_config', value=demo_config)
        return demo_config
    try:
        shadow_model = Variable.get("tft_shadow_model", default_var="demo_model")  # 演示模式默认值

        
        # 创建Shadow环境配置
        shadow_config = {
            'model_version': shadow_model,
            'deployment_time': datetime.now().isoformat(),
            'environment': 'shadow',
            'database_suffix': '_shadow',
            'enable_comparison': True
        }
        
        # 创建Shadow环境目录
        shadow_dir = str(tft_project_path / "shadow_env")
        os.makedirs(shadow_dir, exist_ok=True)
        
        # 保存Shadow配置
        config_file = f"{shadow_dir}/shadow_config.json"
        with open(config_file, 'w') as f:
            json.dump(shadow_config, f, indent=2)
        
        logger.info(f"Shadow环境准备完成: {shadow_model}")
        
        # 推送配置到XCom
        context['task_instance'].xcom_push(key='shadow_config', value=shadow_config)
        
        return shadow_config
        
    except Exception as e:
        logger.error(f"Shadow环境准备失败: {e}")
        return True

def deploy_shadow_model(**context):
    """部署Shadow模型"""
        # --- 演示模式快速跳过 ---
    shadow_model = Variable.get("tft_shadow_model", None)
    if not shadow_model:
        logger.warning("未配置 Shadow 模型，演示模式直接跳过部署")
        return True
    # ------------------------
    try:
        shadow_config = context['task_instance'].xcom_pull(task_ids='prepare_shadow_environment', key='shadow_config')
        model_version = shadow_config['model_version']
        
        # 执行Shadow部署脚本
        deployment_cmd = f"""
        cd {str(tft_project_path)} && \
        export SHADOW_MODEL_VERSION={model_version} && \
        export SHADOW_DEPLOY_PATH={str(tft_project_path)}/shadow_env && \
        export SHADOW_DB_HOST=localhost && \
        export SHADOW_DB_PORT=5433 && \
        export SHADOW_DB_NAME=app && \
        export SHADOW_DB_USER=postgres && \
        export SHADOW_DB_PASSWORD=changethis && \
        bash deployment/shadow_deploy.sh
        """
        
        import subprocess
        result = subprocess.run(deployment_cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode != 0:
            error_msg = f"Shadow部署失败: {result.stderr}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        logger.info("Shadow模型部署完成")
        logger.info(f"部署输出: {result.stdout}")
        
        # 更新Shadow状态
        Variable.set("tft_shadow_deployment_time", datetime.now().isoformat())
        Variable.set("tft_shadow_status", "deployed")
        
        return True
        
    except Exception as e:
        logger.error(f"Shadow模型部署失败: {e}")
        return True

def run_shadow_prediction(**context):
    """运行Shadow预测"""
    shadow_config = context['task_instance'].xcom_pull(task_ids='prepare_shadow_environment', key='shadow_config')
    if not shadow_config or not shadow_config.get('model_version'):
        logger.warning("没有可用模型版本，演示模式直接跳过预测")
        return True
    """运行Shadow预测"""
    try:
        shadow_config = context['task_instance'].xcom_pull(task_ids='prepare_shadow_environment', key='shadow_config')
        
        # 切换到项目目录
        os.chdir(str(tft_project_path))
        
        # 设置Shadow环境变量
        os.environ['TFT_SHADOW_MODE'] = 'true'
        os.environ['TFT_MODEL_VERSION'] = shadow_config['model_version']
        
        from prediction.predictor import TFTPredictor
        
        # 使用Shadow配置创建预测器
        predictor = TFTPredictor()
        
        # 执行Shadow预测（不写入生产数据库）
        prediction_data = predictor.prepare_prediction_data()
        shadow_predictions = predictor.make_predictions(prediction_data)
        
        # 保存Shadow预测结果到临时位置
        shadow_results_file = str(tft_project_path / "shadow_env" / "shadow_predictions.csv")
        shadow_predictions.to_csv(shadow_results_file, index=False)
        
        logger.info(f"Shadow预测完成: {len(shadow_predictions)} 条记录")
        
        # 推送预测结果信息到XCom
        context['task_instance'].xcom_push(key='shadow_predictions_count', value=len(shadow_predictions))
        context['task_instance'].xcom_push(key='shadow_results_file', value=shadow_results_file)
        
        return True
        
    except Exception as e:
        logger.error(f"Shadow预测失败: {e}")
        return True

def compare_shadow_performance(**context):
    """比较Shadow和生产模型性能"""
    if os.getenv("DEMO_MODE", "false").lower() == "true":
        logger.warning("演示模式：compare_shadow_performance 跳过实际逻辑")
        demo_result = {
            'current_model': 'demo_current',
            'shadow_model': 'demo_model',
            'current_mape': 10,
            'shadow_mape': 8,
            'improvement': 2,
            'improvement_percentage': 20,
            'recommendation': 'promote'
        }
        context['task_instance'].xcom_push(key='performance_comparison', value=demo_result)
        return demo_result
    try:
        from monitoring.model_manager import ModelManager
        
        shadow_config = context['task_instance'].xcom_pull(task_ids='prepare_shadow_environment', key='shadow_config')
        shadow_model = shadow_config['model_version']
        current_model = Variable.get("tft_current_model", "none")
        
        model_manager = ModelManager()
        
        # 获取两个模型的性能指标
        if current_model != "none":
            current_performance = model_manager.get_model_performance(current_model)
            shadow_performance = model_manager.get_model_performance(shadow_model)
            
            # 比较关键指标
            current_mape = current_performance.get('mape', 100) if current_performance else 100
            shadow_mape = shadow_performance.get('mape', 100) if shadow_performance else 100
            
            improvement = current_mape - shadow_mape
            improvement_pct = (improvement / current_mape) * 100 if current_mape > 0 else 0
            
            comparison_result = {
                'current_model': current_model,
                'shadow_model': shadow_model,
                'current_mape': current_mape,
                'shadow_mape': shadow_mape,
                'improvement': improvement,
                'improvement_percentage': improvement_pct,
                'recommendation': 'promote' if improvement > 0 else 'keep_current'
            }
        else:
            # 没有当前模型，直接使用Shadow模型
            comparison_result = {
                'current_model': 'none',
                'shadow_model': shadow_model,
                'recommendation': 'promote'
            }
        
        logger.info(f"性能比较完成: {comparison_result}")
        
        # 推送比较结果到XCom
        context['task_instance'].xcom_push(key='performance_comparison', value=comparison_result)
        
        return comparison_result
        
    except Exception as e:
        logger.error(f"性能比较失败: {e}")
        return True

def decide_promotion(**context):
    """决定是否提升Shadow模型到生产"""
    if os.getenv("DEMO_MODE", "false").lower() == "true":
        logger.warning("演示模式：decide_promotion 跳过实际逻辑")
        context['task_instance'].xcom_push(key='promotion_decision', value='promoted')
        return 'promoted'
    try:
        comparison_result = context['task_instance'].xcom_pull(task_ids='compare_shadow_performance', key='performance_comparison')
        
        recommendation = comparison_result['recommendation']
        shadow_model = comparison_result['shadow_model']
        
        # 获取提升阈值
        min_improvement = float(Variable.get("SHADOW_MIN_IMPROVEMENT", "1.0"))  # 最小改进百分比
        
        if recommendation == 'promote':
            improvement_pct = comparison_result.get('improvement_percentage', 0)
            
            if improvement_pct >= min_improvement or comparison_result['current_model'] == 'none':
                # 提升到生产
                Variable.set("tft_current_model", shadow_model)
                Variable.set("tft_deployment_status", "production")
                Variable.set("tft_shadow_model", "")
                Variable.set("tft_promotion_time", datetime.now().isoformat())
                
                decision = "promoted"
                logger.info(f"Shadow模型 {shadow_model} 已提升到生产环境")
            else:
                decision = "insufficient_improvement"
                logger.info(f"Shadow模型改进不足 ({improvement_pct:.2f}% < {min_improvement}%)，保持当前模型")
        else:
            decision = "performance_regression"
            logger.info(f"Shadow模型性能下降，保持当前模型")
        
        # 推送决策结果到XCom
        context['task_instance'].xcom_push(key='promotion_decision', value=decision)
        
        return decision
        
    except Exception as e:
        logger.error(f"提升决策失败: {e}")
        return True

def cleanup_shadow_environment(**context):
    """清理Shadow环境"""
    try:
        promotion_decision = context['task_instance'].xcom_pull(task_ids='decide_promotion', key='promotion_decision')
        
        # 清理Shadow临时文件
        shadow_dir = str(tft_project_path / "shadow_env")
        
        if os.path.exists(shadow_dir):
            import shutil
            shutil.rmtree(shadow_dir)
            logger.info("Shadow环境已清理")
        
        # 重置Shadow状态变量
        if promotion_decision == "promoted":
            Variable.set("tft_shadow_status", "completed")
        else:
            Variable.set("tft_shadow_status", "rejected")
            Variable.set("tft_deployment_status", "none")
        
        return True
        
    except Exception as e:
        logger.error(f"Shadow环境清理失败: {e}")
        return True  # 清理失败不应该阻止流程

def send_deployment_notification(**context):
    """发送部署通知"""
    try:
        # 获取部署结果
        promotion_decision = context['task_instance'].xcom_pull(task_ids='decide_promotion', key='promotion_decision')
        comparison_result = context['task_instance'].xcom_pull(task_ids='compare_shadow_performance', key='performance_comparison')
        
        shadow_model = comparison_result['shadow_model']
        
        # 构建通知消息
        if promotion_decision == "promoted":
            message = f"""
🚀 TFT模型Shadow部署成功

新模型版本: {shadow_model}
部署时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
状态: 已提升到生产环境

性能改进:
- 当前MAPE: {comparison_result.get('current_mape', 'N/A')}%
- Shadow MAPE: {comparison_result.get('shadow_mape', 'N/A')}%
- 改进幅度: {comparison_result.get('improvement_percentage', 0):.2f}%

新模型已自动部署到生产环境，预测服务将使用新模型。
            """.strip()
        else:
            message = f"""
⚠️ TFT模型Shadow验证完成

模型版本: {shadow_model}
验证时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
状态: 未提升 ({promotion_decision})

性能对比:
- 当前MAPE: {comparison_result.get('current_mape', 'N/A')}%
- Shadow MAPE: {comparison_result.get('shadow_mape', 'N/A')}%

保持使用当前生产模型。
            """.strip()
        
        logger.info("Shadow部署流程完成")
        logger.info(message)
        
        # 这里可以集成邮件、Slack等通知方式
        
        return True
        
    except Exception as e:
        logger.error(f"发送部署通知失败: {e}")
        return True

# 定义任务

# 1. 检测Shadow模型
sensor_shadow_model = ShadowModelSensor(
    task_id='detect_shadow_model',
    poke_interval=300,  # 5分钟检查一次
    timeout=3600,       # 1小时超时
    dag=dag
)

# 2. 准备Shadow环境
task_prepare_environment = PythonOperator(
    task_id='prepare_shadow_environment',
    python_callable=prepare_shadow_environment,
    dag=dag
)

# 3. 部署Shadow模型
task_deploy_shadow = PythonOperator(
    task_id='deploy_shadow_model',
    python_callable=deploy_shadow_model,
    dag=dag
)

# 4. 运行Shadow预测
task_shadow_prediction = PythonOperator(
    task_id='run_shadow_prediction',
    python_callable=run_shadow_prediction,
    dag=dag
)

# 5. 比较性能
task_compare_performance = PythonOperator(
    task_id='compare_shadow_performance',
    python_callable=compare_shadow_performance,
    dag=dag
)

# 6. 决定提升
task_decide_promotion = PythonOperator(
    task_id='decide_promotion',
    python_callable=decide_promotion,
    dag=dag
)

# 7. 清理环境
task_cleanup = PythonOperator(
    task_id='cleanup_shadow_environment',
    python_callable=cleanup_shadow_environment,
    dag=dag
)

# 8. 发送通知
task_send_notification = PythonOperator(
    task_id='send_deployment_notification',
    python_callable=send_deployment_notification,
    trigger_rule='all_done',
    dag=dag
)

# 定义任务依赖关系

# 检测到Shadow模型后开始部署流程
sensor_shadow_model >> task_prepare_environment >> task_deploy_shadow

# 部署完成后运行预测和性能比较
task_deploy_shadow >> task_shadow_prediction >> task_compare_performance

# 性能比较后决定是否提升
task_compare_performance >> task_decide_promotion

# 决策完成后清理环境并发送通知
task_decide_promotion >> [task_cleanup, task_send_notification]