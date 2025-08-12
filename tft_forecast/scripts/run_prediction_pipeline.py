#!/usr/bin/env python3
"""
预测管道运行脚本

该脚本演示如何使用完整的预测管道，包括：
1. 执行预测
2. 质量检查
3. 结果保存
4. 报告生成
"""

import sys
import os
# Add project root directory to Python path
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, project_root)

import argparse
import json
from datetime import datetime, timedelta
import logging

from prediction.prediction_pipeline import PredictionPipeline
from prediction.quality_checker import BusinessRules

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_config(config_file: str = None) -> dict:
    """加载配置文件"""
    default_config = {
        "model_path": "checkpoints/best_model.ckpt",
        "db_config": {
            "host": "localhost",
            "database": "sensor_data",
            "user": "jeffery",
            "password": "password"
        },
        "business_rules": {
            "co2_range": [300, 2000],
            "temperature_range": [15, 35],
            "humidity_range": [20, 80],
            "occupancy_range": [0, 10],
            "co2_max_hourly_change": 200,
            "temperature_max_hourly_change": 5,
            "humidity_max_hourly_change": 20,
            "occupancy_max_hourly_change": 5,
            "comfort_temperature_range": [20, 26],
            "comfort_humidity_range": [30, 70],
            "comfort_co2_threshold": 1000
        },
        "quality_threshold": 70.0,
        "prediction_settings": {
            "save_to_db": True,
            "save_to_file": True
        }
    }
    
    if config_file and os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
            
            # 合并配置
            default_config.update(user_config)
            logger.info(f"已加载配置文件: {config_file}")
        except Exception as e:
            logger.warning(f"加载配置文件失败，使用默认配置: {str(e)}")
    
    return default_config

def create_business_rules(rules_config: dict) -> BusinessRules:
    """从配置创建业务规则对象"""
    return BusinessRules(
        co2_range=tuple(rules_config.get('co2_range', [300, 2000])),
        temperature_range=tuple(rules_config.get('temperature_range', [15, 35])),
        humidity_range=tuple(rules_config.get('humidity_range', [20, 80])),
        occupancy_range=tuple(rules_config.get('occupancy_range', [0, 10])),
        co2_max_hourly_change=rules_config.get('co2_max_hourly_change', 200),
        temperature_max_hourly_change=rules_config.get('temperature_max_hourly_change', 5),
        humidity_max_hourly_change=rules_config.get('humidity_max_hourly_change', 20),
        occupancy_max_hourly_change=rules_config.get('occupancy_max_hourly_change', 5),
        comfort_temperature_range=tuple(rules_config.get('comfort_temperature_range', [20, 26])),
        comfort_humidity_range=tuple(rules_config.get('comfort_humidity_range', [30, 70])),
        comfort_co2_threshold=rules_config.get('comfort_co2_threshold', 1000)
    )

def run_single_prediction(args, config):
    """运行单次预测"""
    logger.info("=" * 60)
    logger.info("开始执行单次预测任务")
    logger.info("=" * 60)
    
    # 创建业务规则
    business_rules = create_business_rules(config['business_rules'])
    
    # 创建预测管道
    pipeline = PredictionPipeline(
        model_path=config['model_path'],
        db_config=config['db_config'],
        business_rules=business_rules,
        quality_threshold=config['quality_threshold']
    )
    
    # 设置预测日期范围
    if args.start_date and args.end_date:
        start_date = args.start_date
        end_date = args.end_date
    else:
        # 默认预测未来7天
        start_date = datetime.now().strftime('%Y-%m-%d')
        end_date = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
    
    logger.info(f"预测时间范围: {start_date} 到 {end_date}")
    
    # 运行预测管道
    result = pipeline.run_prediction_with_quality_check(
        start_date=start_date,
        end_date=end_date,
        save_to_db=config['prediction_settings']['save_to_db'],
        save_to_file=config['prediction_settings']['save_to_file']
    )
    
    # 输出结果摘要
    logger.info("=" * 60)
    logger.info("预测任务执行结果")
    logger.info("=" * 60)
    
    print(f"Prediction execution status: {'SUCCESS' if result['prediction_successful'] else 'FAILED'}")
    print(f"Quality check status: {'PASSED' if result['quality_check_passed'] else 'FAILED'}")
    
    if result['quality_result']:
        print(f"Confidence score: {result['quality_result'].confidence_score:.1f}/100")
        
        if result['quality_result'].warnings:
            print(f"Warning count: {len(result['quality_result'].warnings)}")
        
        if result['quality_result'].errors:
            print(f"Error count: {len(result['quality_result'].errors)}")
    
    if result['predictions'] is not None:
        print(f"生成预测记录数: {len(result['predictions'])}")
    
    if result['warnings']:
        print("\n🟡 警告信息:")
        for warning in result['warnings']:
            print(f"  - {warning}")
    
    if result['errors']:
        print("\n🔴 错误信息:")
        for error in result['errors']:
            print(f"  - {error}")
    
    return result

def run_batch_prediction(args, config):
    """运行批量预测"""
    logger.info("=" * 60)
    logger.info("开始执行批量预测任务")
    logger.info("=" * 60)
    
    # 创建业务规则
    business_rules = create_business_rules(config['business_rules'])
    
    # 创建预测管道
    pipeline = PredictionPipeline(
        model_path=config['model_path'],
        db_config=config['db_config'],
        business_rules=business_rules,
        quality_threshold=config['quality_threshold']
    )
    
    # 生成批量配置
    batch_configs = []
    
    if args.batch_file:
        # 从文件加载批量配置
        try:
            with open(args.batch_file, 'r', encoding='utf-8') as f:
                batch_configs = json.load(f)
            logger.info(f"从文件加载了{len(batch_configs)}个批量配置")
        except Exception as e:
            logger.error(f"加载批量配置文件失败: {str(e)}")
            return
    else:
        # 生成默认批量配置（未来7天，每天一个批次）
        for i in range(7):
            start_date = (datetime.now() + timedelta(days=i)).strftime('%Y-%m-%d')
            end_date = (datetime.now() + timedelta(days=i+1)).strftime('%Y-%m-%d')
            
            batch_configs.append({
                'start_date': start_date,
                'end_date': end_date,
                'save_to_db': config['prediction_settings']['save_to_db'],
                'save_to_file': config['prediction_settings']['save_to_file']
            })
        
        logger.info(f"生成了{len(batch_configs)}个默认批量配置")
    
    # 运行批量预测
    results = pipeline.run_batch_prediction_with_monitoring(batch_configs)
    
    # 输出批量结果摘要
    logger.info("=" * 60)
    logger.info("批量预测任务执行结果")
    logger.info("=" * 60)
    
    total_batches = len(results)
    successful_predictions = sum(1 for r in results if r['prediction_successful'])
    passed_quality_checks = sum(1 for r in results if r['quality_check_passed'])
    
    print(f"总批次数: {total_batches}")
    print(f"预测成功率: {successful_predictions}/{total_batches} ({successful_predictions/total_batches*100:.1f}%)")
    print(f"质量检查通过率: {passed_quality_checks}/{total_batches} ({passed_quality_checks/total_batches*100:.1f}%)")
    
    # 显示失败的批次
    failed_batches = [r for r in results if not r['prediction_successful']]
    if failed_batches:
        print(f"\nFailed batches: {len(failed_batches)}")
        for batch in failed_batches[:3]:  # 只显示前3个
            print(f"  批次 {batch['batch_index']}: {batch.get('errors', ['未知错误'])[0]}")
    
    return results

def run_quality_test(args, config):
    """运行质量检查测试"""
    logger.info("=" * 60)
    logger.info("开始执行质量检查测试")
    logger.info("=" * 60)
    
    from prediction.quality_checker import PredictionQualityChecker
    import pandas as pd
    import numpy as np
    
    # 创建业务规则
    business_rules = create_business_rules(config['business_rules'])
    quality_checker = PredictionQualityChecker(business_rules)
    
    # 生成测试数据
    logger.info("生成测试预测数据...")
    
    test_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-20', periods=100, freq='30min'),
        'room_id': np.random.choice([1, 2, 3], 100),
        'co2': np.random.normal(800, 150, 100),
        'temperature': np.random.normal(23, 3, 100),
        'humidity': np.random.normal(50, 15, 100),
        'occupancy': np.random.normal(2, 0.8, 100)
    })
    
    # 添加一些异常值进行测试
    test_data.loc[0, 'co2'] = 5000  # 异常高的CO2
    test_data.loc[1, 'temperature'] = 50  # 异常高的温度
    test_data.loc[2, 'humidity'] = 5  # 异常低的湿度
    
    # 执行质量检查
    result = quality_checker.check_prediction_quality(test_data)
    
    # 生成并显示报告
    report = quality_checker.generate_quality_report(result)
    print(report)
    
    # 保存测试结果
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    test_dir = "quality_test_results"
    os.makedirs(test_dir, exist_ok=True)
    
    with open(f"{test_dir}/quality_test_{timestamp}.txt", 'w', encoding='utf-8') as f:
        f.write(report)
    
    test_data.to_csv(f"{test_dir}/test_data_{timestamp}.csv", index=False)
    
    logger.info(f"质量检查测试完成，结果已保存到 {test_dir}/")
    
    return result

def main():
    parser = argparse.ArgumentParser(description='TFT预测管道运行脚本')
    parser.add_argument('--mode', choices=['single', 'batch', 'test'], default='single',
                       help='运行模式: single(单次预测), batch(批量预测), test(质量检查测试)')
    parser.add_argument('--config', help='配置文件路径')
    parser.add_argument('--start-date', help='预测开始日期 (YYYY-MM-DD)')
    parser.add_argument('--end-date', help='预测结束日期 (YYYY-MM-DD)')
    parser.add_argument('--batch-file', help='批量配置文件路径')
    parser.add_argument('--no-db', action='store_true', help='不保存到数据库')
    parser.add_argument('--no-file', action='store_true', help='不保存到文件')
    
    args = parser.parse_args()
    
    # 加载配置
    config = load_config(args.config)
    
    # 根据命令行参数调整配置
    if args.no_db:
        config['prediction_settings']['save_to_db'] = False
    if args.no_file:
        config['prediction_settings']['save_to_file'] = False
    
    # 根据模式执行相应功能
    try:
        if args.mode == 'single':
            result = run_single_prediction(args, config)
        elif args.mode == 'batch':
            result = run_batch_prediction(args, config)
        elif args.mode == 'test':
            result = run_quality_test(args, config)
        
        logger.info("脚本执行完成")
        
    except KeyboardInterrupt:
        logger.info("用户中断执行")
    except Exception as e:
        logger.error(f"脚本执行过程中发生错误: {str(e)}")
        raise

if __name__ == "__main__":
    main()