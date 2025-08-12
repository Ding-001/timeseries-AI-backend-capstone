#!/usr/bin/env python3
"""
预测质量检查器独立测试脚本
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'prediction'))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

from prediction.quality_checker import PredictionQualityChecker, BusinessRules

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_quality_checker():
    """测试质量检查器"""
    logger.info("=" * 60)
    logger.info("Starting prediction quality checker test")
    logger.info("=" * 60)
    
    # 创建自定义业务规则
    business_rules = BusinessRules(
        co2_range=(300, 1500),
        temperature_range=(16, 32),
        humidity_range=(25, 75),
        occupancy_range=(0, 8),
        comfort_co2_threshold=800
    )
    
    # 创建质量检查器
    quality_checker = PredictionQualityChecker(business_rules)
    
    # 生成测试数据
    logger.info("生成测试预测数据...")
    
    # 正常的预测数据
    normal_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-20', periods=100, freq='30min'),
        'room_id': np.random.choice([1, 2, 3], 100),
        'co2': np.random.normal(750, 100, 100),  # 正常范围
        'temperature': np.random.normal(23, 2, 100),  # 正常范围
        'humidity': np.random.normal(45, 10, 100),  # 正常范围
        'occupancy': np.random.normal(2, 0.5, 100)  # 正常范围
    })
    
    # 添加一些问题数据进行测试
    problem_data = normal_data.copy()
    problem_data.loc[0, 'co2'] = 5000  # 异常高的CO2
    problem_data.loc[1, 'temperature'] = 50  # 异常高的温度
    problem_data.loc[2, 'humidity'] = 5  # 异常低的湿度
    problem_data.loc[3, 'occupancy'] = 15  # 异常高的占用率
    
    # 添加一些空值
    problem_data.loc[4:6, 'co2'] = np.nan
    
    # 测试1: 正常数据
    logger.info("测试1: 正常预测数据")
    result1 = quality_checker.check_prediction_quality(normal_data)
    
    print("\nNormal data test results:")
    print(f"Check passed: {'YES' if result1.passed else 'NO'}")
    print(f"Confidence score: {result1.confidence_score:.1f}/100")
    print(f"Warning count: {len(result1.warnings)}")
    print(f"Error count: {len(result1.errors)}")
    print(f"Violation count: {len(result1.business_rule_violations)}")
    
    # 测试2: 问题数据
    logger.info("\n测试2: 包含问题的预测数据")
    result2 = quality_checker.check_prediction_quality(problem_data)
    
    print("\nProblem data test results:")
    print(f"Check passed: {'YES' if result2.passed else 'NO'}")
    print(f"Confidence score: {result2.confidence_score:.1f}/100")
    print(f"Warning count: {len(result2.warnings)}")
    print(f"Error count: {len(result2.errors)}")
    print(f"违规数量: {len(result2.business_rule_violations)}")
    
    if result2.business_rule_violations:
        print("\n业务规则违反:")
        for violation in result2.business_rule_violations:
            print(f"  - {violation}")
    
    if result2.warnings:
        print("\n警告:")
        for warning in result2.warnings[:3]:  # 只显示前3个
            print(f"  - {warning}")
    
    # 测试3: 生成完整质量报告
    logger.info("\n测试3: 生成完整质量报告")
    report = quality_checker.generate_quality_report(result2)
    
    print("\n" + "="*60)
    print("完整质量检查报告:")
    print("="*60)
    print(report)
    
    # 保存测试结果
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    test_dir = "quality_test_results"
    os.makedirs(test_dir, exist_ok=True)
    
    # 保存报告
    with open(f"{test_dir}/quality_test_report_{timestamp}.txt", 'w', encoding='utf-8') as f:
        f.write(report)
    
    # 保存测试数据
    normal_data.to_csv(f"{test_dir}/normal_test_data_{timestamp}.csv", index=False)
    problem_data.to_csv(f"{test_dir}/problem_test_data_{timestamp}.csv", index=False)
    
    logger.info(f"\n测试结果已保存到: {test_dir}/")
    
    return result1, result2

def test_business_rules():
    """测试不同的业务规则配置"""
    logger.info("\n" + "=" * 60)
    logger.info("测试不同业务规则配置")
    logger.info("=" * 60)
    
    # 严格的业务规则
    strict_rules = BusinessRules(
        co2_range=(400, 800),  # 更严格的CO2范围
        temperature_range=(20, 26),  # 更严格的温度范围
        comfort_co2_threshold=600  # 更严格的舒适度标准
    )
    
    # 宽松的业务规则
    loose_rules = BusinessRules(
        co2_range=(200, 3000),  # 更宽松的CO2范围
        temperature_range=(10, 40),  # 更宽松的温度范围
        comfort_co2_threshold=1200  # 更宽松的舒适度标准
    )
    
    # 生成测试数据
    test_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-20', periods=50, freq='30min'),
        'room_id': [1] * 50,
        'co2': np.random.normal(900, 150, 50),  # 稍高的CO2
        'temperature': np.random.normal(27, 2, 50),  # 稍高的温度
        'humidity': np.random.normal(50, 10, 50),
        'occupancy': np.random.normal(2, 0.5, 50)
    })
    
    # 测试严格规则
    strict_checker = PredictionQualityChecker(strict_rules)
    strict_result = strict_checker.check_prediction_quality(test_data)
    
    print("严格规则测试结果:")
            print(f"  Check passed: {'YES' if strict_result.passed else 'NO'}")
    print(f"  可信度评分: {strict_result.confidence_score:.1f}/100")
    print(f"  违规数量: {len(strict_result.business_rule_violations)}")
    
    # 测试宽松规则
    loose_checker = PredictionQualityChecker(loose_rules)
    loose_result = loose_checker.check_prediction_quality(test_data)
    
    print("\n宽松规则测试结果:")
            print(f"  Check passed: {'YES' if loose_result.passed else 'NO'}")
    print(f"  可信度评分: {loose_result.confidence_score:.1f}/100")
    print(f"  违规数量: {len(loose_result.business_rule_violations)}")
    
    return strict_result, loose_result

if __name__ == "__main__":
    try:
        # 测试基本质量检查功能
        normal_result, problem_result = test_quality_checker()
        
        # 测试不同业务规则
        strict_result, loose_result = test_business_rules()
        
        logger.info("\n" + "=" * 60)
        logger.info("所有测试完成")
        logger.info("=" * 60)
        
        print("\nTest Summary:")
        print(f"正常数据可信度: {normal_result.confidence_score:.1f}/100")
        print(f"问题数据可信度: {problem_result.confidence_score:.1f}/100")
        print(f"严格规则可信度: {strict_result.confidence_score:.1f}/100")
        print(f"宽松规则可信度: {loose_result.confidence_score:.1f}/100")
        
    except Exception as e:
        logger.error(f"测试过程中发生错误: {str(e)}")
        raise