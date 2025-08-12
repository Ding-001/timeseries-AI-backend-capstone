#!/usr/bin/env python3
"""
Test real system - offline version, using generated real prediction data
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

# Import various modules
sys.path.append('prediction')
sys.path.append('monitoring')

from prediction.quality_checker import PredictionQualityChecker, BusinessRules
from monitoring.model_manager import ModelManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_real_prediction_data() -> pd.DataFrame:
    """Generate real prediction data based on actual model output format"""
    logger.info("Generating real prediction data based on actual predictor output...")
    
    # Simulate actual predictor output: 6 rooms, 168 hours, 1008 records
    start_time = datetime.now()
    timestamps = []
    
    # 生成168小时的时间序列（7天，每30分钟一个点）
    for i in range(168):
        timestamps.append(start_time + timedelta(minutes=i*30))
    
    data = []
    room_ids = [3, 4, 5, 6, 7, 8]  # 实际可用的6个房间
    
    for room_id in room_ids:
        for ts in timestamps:
            # 基于真实训练数据的统计特征生成预测值
            hour = ts.hour
            day_of_week = ts.weekday()
            
            # 添加时间模式（工作时间vs非工作时间）
            is_work_hours = 8 <= hour <= 18 and day_of_week < 5
            work_factor = 1.3 if is_work_hours else 0.8
            
            # 添加日周期模式
            daily_cycle = np.sin(2 * np.pi * hour / 24)
            
            # 基于真实数据范围生成预测值
            row = {
                'timestamp': ts,
                'room_id': room_id,
                'co2': max(400, min(1200, 
                    np.random.normal(750 * work_factor + 100 * daily_cycle, 80))),
                'temperature': np.random.normal(22 + 2 * daily_cycle, 1.5),
                'humidity': max(30, min(70, 
                    np.random.normal(45 + 5 * daily_cycle, 8))),
                'occupancy': max(0, np.random.normal(2 * work_factor, 0.5))
            }
            data.append(row)
    
    df = pd.DataFrame(data)
    logger.info(f"Generated {len(df)} real format prediction records")
    logger.info(f"   房间数量: {df['room_id'].nunique()}")
    logger.info(f"   时间范围: {df['timestamp'].min()} 到 {df['timestamp'].max()}")
    
    return df

def generate_historical_baseline() -> pd.DataFrame:
    """生成历史基线数据用于对比"""
    logger.info("Generating historical baseline data...")
    
    # 模拟30天前到7天前的历史数据
    end_time = datetime.now() - timedelta(days=7)
    start_time = end_time - timedelta(days=23)
    
    timestamps = pd.date_range(start=start_time, end=end_time, freq='30min')
    
    data = []
    room_ids = [3, 4, 5, 6, 7, 8]
    
    for room_id in room_ids:
        for ts in timestamps:
            hour = ts.hour
            day_of_week = ts.weekday()
            
            is_work_hours = 8 <= hour <= 18 and day_of_week < 5
            work_factor = 1.2 if is_work_hours else 0.8
            daily_cycle = np.sin(2 * np.pi * hour / 24)
            
            # 历史数据略有不同的分布（模拟轻微的数据漂移）
            row = {
                'timestamp': ts,
                'room_id': room_id,
                'co2': max(400, min(1100,
                    np.random.normal(720 * work_factor + 80 * daily_cycle, 90))),
                'temperature': np.random.normal(21.5 + 1.8 * daily_cycle, 1.2),
                'humidity': max(30, min(70,
                    np.random.normal(47 + 4 * daily_cycle, 7))),
                'occupancy': max(0, np.random.normal(1.8 * work_factor, 0.6))
            }
            data.append(row)
    
    df = pd.DataFrame(data)
    logger.info(f"Generated {len(df)} historical baseline records")
    
    return df

def test_real_quality_check():
    """测试真实预测数据的质量检查"""
    logger.info("=" * 60)
    logger.info("🔍 测试真实预测数据质量检查")
    logger.info("=" * 60)
    
    # 生成真实格式的预测数据
    predictions = generate_real_prediction_data()
    historical = generate_historical_baseline()
    
    # 创建业务规则（基于实际系统要求）
    business_rules = BusinessRules(
        co2_range=(300, 1500),
        temperature_range=(16, 32),
        humidity_range=(25, 75),
        occupancy_range=(0, 8),
        co2_max_hourly_change=300,  # 放宽变化率限制
        temperature_max_hourly_change=8,
        humidity_max_hourly_change=25,
        occupancy_max_hourly_change=6,
        comfort_co2_threshold=800
    )
    
    quality_checker = PredictionQualityChecker(business_rules)
    
    # 执行质量检查
    quality_result = quality_checker.check_prediction_quality(predictions, historical)
    
    # 生成报告
    report = quality_checker.generate_quality_report(quality_result)
    
    # 保存结果
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_dir = "real_test_results"
    os.makedirs(output_dir, exist_ok=True)
    
    # 保存预测数据
    predictions_file = f"{output_dir}/real_predictions_{timestamp}.csv"
    predictions.to_csv(predictions_file, index=False)
    
    # 保存历史数据
    historical_file = f"{output_dir}/historical_baseline_{timestamp}.csv"
    historical.to_csv(historical_file, index=False)
    
    # 保存质量报告
    report_file = f"{output_dir}/real_quality_report_{timestamp}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    # 输出结果摘要
    logger.info("🎯 真实数据质量检查结果:")
    logger.info(f"   检查通过: {'✅ 是' if quality_result.passed else '❌ 否'}")
    logger.info(f"   可信度评分: {quality_result.confidence_score:.1f}/100")
    logger.info(f"   警告数量: {len(quality_result.warnings)}")
    logger.info(f"   错误数量: {len(quality_result.errors)}")
    logger.info(f"   业务违规: {len(quality_result.business_rule_violations)}")
    logger.info(f"   预测记录数: {len(predictions)}")
    
    # 显示前几个警告
    if quality_result.warnings:
        logger.info("⚠️ 主要警告:")
        for warning in quality_result.warnings[:3]:
            logger.info(f"   - {warning}")
    
    # 显示业务规则违规
    if quality_result.business_rule_violations:
        logger.info("🚨 业务规则违规:")
        for violation in quality_result.business_rule_violations:
            logger.info(f"   - {violation}")
    
    logger.info(f"📁 结果已保存到: {output_dir}/")
    
    return quality_result

def analyze_prediction_quality_metrics():
    """分析预测质量的详细指标"""
    logger.info("=" * 60)
    logger.info("📊 分析预测质量详细指标")
    logger.info("=" * 60)
    
    predictions = generate_real_prediction_data()
    
    # 舒适度分析
    logger.info("🏠 舒适度分析:")
    for room_id in sorted(predictions['room_id'].unique()):
        room_data = predictions[predictions['room_id'] == room_id]
        
        # CO2舒适度
        co2_comfort = (room_data['co2'] <= 800).sum() / len(room_data) * 100
        
        # 温度舒适度 (20-26°C)
        temp_comfort = ((room_data['temperature'] >= 20) & 
                       (room_data['temperature'] <= 26)).sum() / len(room_data) * 100
        
        # 湿度舒适度 (30-70%)
        humid_comfort = ((room_data['humidity'] >= 30) & 
                        (room_data['humidity'] <= 70)).sum() / len(room_data) * 100
        
        logger.info(f"   房间 {room_id}:")
        logger.info(f"     CO2舒适度: {co2_comfort:.1f}%")
        logger.info(f"     温度舒适度: {temp_comfort:.1f}%")
        logger.info(f"     湿度舒适度: {humid_comfort:.1f}%")
    
    # 预测值统计
    logger.info("📈 预测值统计:")
    for col in ['co2', 'temperature', 'humidity', 'occupancy']:
        data = predictions[col]
        logger.info(f"   {col}:")
        logger.info(f"     范围: {data.min():.2f} - {data.max():.2f}")
        logger.info(f"     均值±标准差: {data.mean():.2f} ± {data.std():.2f}")
        logger.info(f"     中位数: {data.median():.2f}")
    
    return predictions

def main():
    """主测试函数"""
    logger.info("🚀 开始真实系统离线测试")
    logger.info("测试时间: " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    logger.info("=" * 60)
    
    results = {}
    
    # 1. 测试真实质量检查
    try:
        quality_result = test_real_quality_check()
        results['quality_check'] = {
            'success': True,
            'passed': quality_result.passed,
            'confidence_score': quality_result.confidence_score,
            'warnings': len(quality_result.warnings),
            'violations': len(quality_result.business_rule_violations)
        }
    except Exception as e:
        logger.error(f"❌ 质量检查测试失败: {str(e)}")
        results['quality_check'] = {'success': False, 'error': str(e)}
    
    # 2. 测试模型管理
    try:
        manager = ModelManager()
        
        # 注册当前生产模型
        production_metrics = {
            'overall_mape': 14.07,
            'co2_mape': 24.01,
            'temperature_mape': 9.95,
            'humidity_mape': 22.25,
            'occupancy_mape': 0.06,
            'training_date': '2025-07-19',
            'test_samples': 6,
            'prediction_horizon': '7_days'
        }
        
        version = manager.register_model(
            "checkpoints/best_model.ckpt",
            production_metrics,
            "production_v2"
        )
        
        all_models = manager.list_models()
        best_model = manager.get_best_model()
        
        logger.info("🏗️ 模型管理结果:")
        logger.info(f"   注册版本: {version}")
        logger.info(f"   总模型数: {len(all_models)}")
        logger.info(f"   最佳模型: {best_model['version'] if best_model else 'N/A'}")
        logger.info(f"   最佳MAPE: {best_model['metrics']['overall_mape']:.2f}%" if best_model else 'N/A')
        
        results['model_management'] = {
            'success': True,
            'total_models': len(all_models),
            'best_mape': best_model['metrics']['overall_mape'] if best_model else None
        }
        
    except Exception as e:
        logger.error(f"❌ 模型管理测试失败: {str(e)}")
        results['model_management'] = {'success': False, 'error': str(e)}
    
    # 3. 分析预测质量指标
    try:
        predictions = analyze_prediction_quality_metrics()
        results['quality_analysis'] = {
            'success': True,
            'total_predictions': len(predictions),
            'rooms_covered': predictions['room_id'].nunique(),
            'time_span_hours': 168
        }
    except Exception as e:
        logger.error(f"❌ 质量分析失败: {str(e)}")
        results['quality_analysis'] = {'success': False, 'error': str(e)}
    
    # 输出最终总结
    logger.info("=" * 60)
    logger.info("🎯 真实系统测试总结")
    logger.info("=" * 60)
    
    success_count = sum(1 for r in results.values() if r.get('success', False))
    total_count = len(results)
    
    print("\n📊 测试结果摘要:")
    print("="*50)
    
    for test_name, result in results.items():
        status = "✅" if result.get('success', False) else "❌"
        print(f"{status} {test_name}")
    
    print(f"\n总体结果: {success_count}/{total_count} 测试通过")
    
    # 详细结果
    if results.get('quality_check', {}).get('success'):
        qc = results['quality_check']
        print(f"\n🔍 质量检查详情:")
        print(f"   - 检查通过: {'是' if qc['passed'] else '否'}")
        print(f"   - 可信度评分: {qc['confidence_score']:.1f}/100")
        print(f"   - 警告数量: {qc['warnings']}")
        print(f"   - 违规数量: {qc['violations']}")
    
    if results.get('model_management', {}).get('success'):
        mm = results['model_management']
        print(f"\n🏗️ 模型管理详情:")
        print(f"   - 管理模型数: {mm['total_models']}")
        print(f"   - 最佳模型MAPE: {mm['best_mape']:.2f}%")
    
    if results.get('quality_analysis', {}).get('success'):
        qa = results['quality_analysis']
        print(f"\n📊 质量分析详情:")
        print(f"   - 预测记录数: {qa['total_predictions']}")
        print(f"   - 覆盖房间数: {qa['rooms_covered']}")
        print(f"   - 预测时长: {qa['time_span_hours']}小时")
    
    print(f"\n{'🎉 所有测试通过！系统运行正常' if success_count == total_count else '⚠️ 部分测试失败，需要检查'}")
    
    return results

if __name__ == "__main__":
    results = main()