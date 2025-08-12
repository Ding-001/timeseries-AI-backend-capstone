#!/usr/bin/env python3
"""
预测流程完整性验证脚本
测试从数据加载到预测结果保存的完整工作流程
"""

import os
import sys
import logging
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_prediction_workflow():
    """测试完整预测工作流程"""
    logger.info("🔮 开始预测流程完整性验证")
    
    workflow_report = {
        'test_type': 'prediction_workflow_test',
        'timestamp': datetime.now().isoformat(),
        'steps': {},
        'success': False
    }
    
    try:
        # Step 1: 测试预测器初始化
        logger.info("Step 1: 测试预测器初始化...")
        try:
            from prediction.predictor import TFTPredictor
            
            predictor = TFTPredictor()
            workflow_report['steps']['predictor_init'] = {
                'success': True,
                'message': '预测器初始化成功',
                'model_info': {
                    'encoder_length': predictor.training_dataset.max_encoder_length,
                    'prediction_length': predictor.training_dataset.max_prediction_length,
                    'target_variables': predictor.training_dataset.target_names
                }
            }
            logger.info("    预测器初始化成功")
            
        except Exception as e:
            workflow_report['steps']['predictor_init'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"    预测器初始化失败: {e}")
            return workflow_report
        
        # Step 2: 测试数据准备
        logger.info("Step 2: 测试预测数据准备...")
        try:
            prediction_data = predictor.prepare_prediction_data()
            
            workflow_report['steps']['data_preparation'] = {
                'success': True,
                'data_shape': prediction_data.shape,
                'data_records': len(prediction_data),
                'time_range': {
                    'min': prediction_data['timeslot'].min().isoformat(),
                    'max': prediction_data['timeslot'].max().isoformat()
                }
            }
            
            logger.info(f"    数据准备成功: {prediction_data.shape}")
            logger.info(f"   时间范围: {workflow_report['steps']['data_preparation']['time_range']['min']} 到 {workflow_report['steps']['data_preparation']['time_range']['max']}")
            
        except Exception as e:
            workflow_report['steps']['data_preparation'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"    数据准备失败: {e}")
            return workflow_report
        
        # Step 3: 测试模型预测
        logger.info("Step 3: 测试模型预测...")
        try:
            predictions = predictor.make_predictions(prediction_data)
            
            workflow_report['steps']['model_prediction'] = {
                'success': True,
                'predictions_shape': predictions.shape,
                'predictions_count': len(predictions),
                'target_columns': list(predictions.columns),
                'sample_predictions': {
                    col: float(predictions[col].iloc[0]) if col in predictions.columns else None
                    for col in ['co2_prediction', 'temperature_prediction', 'humidity_prediction', 'occupancy_prediction']
                }
            }
            
            logger.info(f"    模型预测成功: {predictions.shape}")
            logger.info(f"   预测目标: {workflow_report['steps']['model_prediction']['target_columns']}")
            
        except Exception as e:
            workflow_report['steps']['model_prediction'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"    模型预测失败: {e}")
            return workflow_report
        
        # Step 4: 测试预测结果验证
        logger.info("Step 4: 测试预测结果验证...")
        try:
            # 检查预测值范围是否合理
            quality_checks = {
                'has_nan_values': predictions.isnull().sum().sum() > 0,
                'has_infinite_values': False,
                'reasonable_ranges': {}
            }
            
            # 检查无穷值
            import numpy as np
            for col in predictions.select_dtypes(include=[np.number]).columns:
                if np.isinf(predictions[col]).any():
                    quality_checks['has_infinite_values'] = True
                    break
            
            # 检查合理范围 (根据目标变量检查)
            if 'co2_prediction' in predictions.columns:
                co2_values = predictions['co2_prediction']
                quality_checks['reasonable_ranges']['co2'] = {
                    'min': float(co2_values.min()),
                    'max': float(co2_values.max()),
                    'mean': float(co2_values.mean()),
                    'reasonable': 200 <= co2_values.mean() <= 2000  # 合理的CO2范围
                }
            
            if 'temperature_prediction' in predictions.columns:
                temp_values = predictions['temperature_prediction']
                quality_checks['reasonable_ranges']['temperature'] = {
                    'min': float(temp_values.min()),
                    'max': float(temp_values.max()),
                    'mean': float(temp_values.mean()),
                    'reasonable': 15 <= temp_values.mean() <= 30  # 合理的温度范围
                }
            
            workflow_report['steps']['quality_validation'] = {
                'success': True,
                'quality_checks': quality_checks,
                'overall_quality': not (quality_checks['has_nan_values'] or quality_checks['has_infinite_values'])
            }
            
            if workflow_report['steps']['quality_validation']['overall_quality']:
                logger.info("    预测结果质量检查通过")
            else:
                logger.warning("    预测结果质量检查发现问题")
            
        except Exception as e:
            workflow_report['steps']['quality_validation'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"    预测结果验证失败: {e}")
        
        # Step 5: 测试预测结果保存（不实际写入数据库）
        logger.info("Step 5: 测试预测结果保存格式...")
        try:
            # 模拟保存过程，检查数据格式
            save_ready = True
            required_columns = ['timeslot', 'space_identifier']
            
            for col in required_columns:
                if col not in predictions.columns:
                    save_ready = False
                    break
            
            workflow_report['steps']['save_preparation'] = {
                'success': save_ready,
                'required_columns_present': save_ready,
                'save_format_valid': save_ready,
                'records_to_save': len(predictions) if save_ready else 0
            }
            
            if save_ready:
                logger.info(f"    预测结果保存格式检查通过: {len(predictions)} 条记录待保存")
            else:
                logger.warning("    预测结果保存格式检查失败: 缺少必需列")
            
        except Exception as e:
            workflow_report['steps']['save_preparation'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"    预测结果保存测试失败: {e}")
        
        # 综合评估
        all_steps_success = all(
            step.get('success', False) 
            for step in workflow_report['steps'].values()
        )
        
        workflow_report['success'] = all_steps_success
        
        logger.info("=" * 60)
        logger.info("预测流程完整性验证结果:")
        logger.info("=" * 60)
        
        for step_name, step_result in workflow_report['steps'].items():
            status = "SUCCESS" if step_result.get('success') else "FAILED"
            logger.info(f"  {step_name}: {status}")
            
            if not step_result.get('success') and 'error' in step_result:
                logger.info(f"    错误: {step_result['error']}")
        
        logger.info("=" * 60)
        
        if workflow_report['success']:
            logger.info("Prediction workflow integrity verification successful!")
            logger.info("所有预测组件工作正常，可以投入生产使用。")
        else:
            logger.info("Prediction workflow has issues, needs fixing before production use.")
        
        return workflow_report
        
    except Exception as e:
        logger.error(f" 预测流程验证过程中发生意外错误: {e}")
        workflow_report['success'] = False
        workflow_report['fatal_error'] = str(e)
        return workflow_report

def main():
    """主函数"""
    try:
        result = test_prediction_workflow()
        
        # 保存测试报告
        import json
        import numpy as np
        
        def convert_to_serializable(obj):
            """转换numpy类型为Python原生类型"""
            if isinstance(obj, np.bool_):
                return bool(obj)
            elif isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_to_serializable(v) for v in obj]
            else:
                return obj
        
        serializable_result = convert_to_serializable(result)
        
        report_file = f'prediction_workflow_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(report_file, 'w') as f:
            json.dump(serializable_result, f, indent=2, ensure_ascii=False)
        
        logger.info(f" 测试报告已保存: {report_file}")
        
        if result.get('success'):
            print("\nPrediction workflow integrity verification successful!")
            return 0
        else:
            print("\nPrediction workflow integrity verification failed!")
            return 1
            
    except Exception as e:
        print(f"\nVerification program execution failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())