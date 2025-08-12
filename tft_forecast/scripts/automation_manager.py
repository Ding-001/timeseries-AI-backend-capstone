#!/usr/bin/env python3
"""
自动化管理脚本
集成预测、质量检查、漂移检测和模型管理
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from datetime import datetime, timedelta
import logging
import json

from prediction.prediction_pipeline import PredictionPipeline
from prediction.quality_checker import BusinessRules
from monitoring.model_manager import ModelManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AutomationManager:
    """自动化管理器"""
    
    def __init__(self, config_path: str = "config/prediction_pipeline_config.json"):
        self.config = self._load_config(config_path)
        self.model_manager = ModelManager()
        
        # 创建预测管道
        business_rules = BusinessRules(**self.config.get('business_rules', {}))
        self.pipeline = PredictionPipeline(
            model_path=self.config['model_path'],
            db_config=self.config['db_config'],
            business_rules=business_rules,
            quality_threshold=self.config['quality_threshold']
        )
    
    def _load_config(self, config_path: str) -> dict:
        """加载配置"""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            # 返回默认配置
            return {
                "model_path": "checkpoints/best_model.ckpt",
                "quality_threshold": 70.0,
                "business_rules": {},
                "db_config": {},
                "prediction_settings": {"save_to_db": True, "save_to_file": True}
            }
    
    def run_daily_automation(self) -> dict:
        """运行日常自动化任务"""
        logger.info("开始执行日常自动化任务")
        
        results = {
            'timestamp': datetime.now(),
            'tasks': {},
            'overall_success': True
        }
        
        # 1. 执行预测
        try:
            logger.info("1. 执行预测任务")
            tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
            next_week = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
            
            prediction_result = self.pipeline.run_prediction_with_quality_check(
                start_date=tomorrow,
                end_date=next_week,
                save_to_db=self.config['prediction_settings']['save_to_db'],
                save_to_file=self.config['prediction_settings']['save_to_file']
            )
            
            results['tasks']['prediction'] = {
                'success': prediction_result['prediction_successful'],
                'quality_passed': prediction_result['quality_check_passed'],
                'confidence_score': prediction_result.get('quality_result', {}).get('confidence_score', 0)
            }
            
            if not prediction_result['prediction_successful']:
                results['overall_success'] = False
                
        except Exception as e:
            logger.error(f"预测任务失败: {e}")
            results['tasks']['prediction'] = {'success': False, 'error': str(e)}
            results['overall_success'] = False
        
        # 2. 模型性能监控
        try:
            logger.info("2. 检查模型性能")
            models = self.model_manager.list_models()
            if models:
                best_model = self.model_manager.get_best_model()
                results['tasks']['model_monitoring'] = {
                    'success': True,
                    'total_models': len(models),
                    'best_model_version': best_model['version'] if best_model else None,
                    'best_model_mape': best_model['metrics'].get('overall_mape', 0) if best_model else 0
                }
            else:
                results['tasks']['model_monitoring'] = {
                    'success': False,
                    'message': '没有找到已注册的模型'
                }
        except Exception as e:
            logger.error(f"模型监控失败: {e}")
            results['tasks']['model_monitoring'] = {'success': False, 'error': str(e)}
        
        # 3. 系统健康检查
        try:
            logger.info("3. 系统健康检查")
            health_status = self._check_system_health()
            results['tasks']['health_check'] = health_status
            
            if not health_status['overall_healthy']:
                results['overall_success'] = False
                
        except Exception as e:
            logger.error(f"健康检查失败: {e}")
            results['tasks']['health_check'] = {'success': False, 'error': str(e)}
            results['overall_success'] = False
        
        # 保存结果
        self._save_automation_results(results)
        
        logger.info(f"日常自动化任务完成，总体状态: {'成功' if results['overall_success'] else '失败'}")
        return results
    
    def _check_system_health(self) -> dict:
        """检查系统健康状态"""
        health = {
            'overall_healthy': True,
            'checks': {}
        }
        
        # 检查必要文件
        required_files = [
            self.config['model_path'],
            'checkpoints/training_dataset.pkl',
            'checkpoints/validation_dataset.pkl'
        ]
        
        missing_files = []
        for file_path in required_files:
            if not os.path.exists(file_path):
                missing_files.append(file_path)
        
        health['checks']['files'] = {
            'status': len(missing_files) == 0,
            'missing_files': missing_files
        }
        
        if missing_files:
            health['overall_healthy'] = False
        
        # 检查目录权限
        required_dirs = ['prediction_results', 'quality_reports', 'checkpoints']
        permission_issues = []
        
        for dir_path in required_dirs:
            if not os.path.exists(dir_path):
                try:
                    os.makedirs(dir_path, exist_ok=True)
                except Exception:
                    permission_issues.append(dir_path)
            elif not os.access(dir_path, os.W_OK):
                permission_issues.append(dir_path)
        
        health['checks']['permissions'] = {
            'status': len(permission_issues) == 0,
            'permission_issues': permission_issues
        }
        
        if permission_issues:
            health['overall_healthy'] = False
        
        return health
    
    def _save_automation_results(self, results: dict) -> None:
        """保存自动化结果"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # 创建结果目录
            results_dir = "automation_results"
            os.makedirs(results_dir, exist_ok=True)
            
            # 保存详细结果
            results_file = f"{results_dir}/automation_results_{timestamp}.json"
            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"自动化结果已保存到: {results_file}")
            
        except Exception as e:
            logger.error(f"保存自动化结果失败: {e}")

def main():
    """主函数"""
    try:
        # 创建自动化管理器
        automation = AutomationManager()
        
        # 运行日常自动化
        results = automation.run_daily_automation()
        
        # 输出摘要
        print("\n" + "="*60)
        print("自动化任务执行摘要")
        print("="*60)
        
        for task_name, task_result in results['tasks'].items():
            status = "SUCCESS" if task_result.get('success', False) else "FAILED"
            print(f"{status} {task_name}: {task_result.get('success', False)}")
        
        print(f"\nOverall status: {'SUCCESS' if results['overall_success'] else 'FAILED'}")
        
    except Exception as e:
        logger.error(f"自动化管理器执行失败: {e}")
        print(f"Automation execution failed: {e}")

if __name__ == "__main__":
    main()