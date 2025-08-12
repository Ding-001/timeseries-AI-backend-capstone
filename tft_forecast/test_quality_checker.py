#!/usr/bin/env python3
"""
Prediction quality checker independent test script
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'prediction'))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

from prediction.quality_checker import PredictionQualityChecker, BusinessRules

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_quality_checker():
    """Test quality checker"""
    logger.info("=" * 60)
    logger.info("Starting prediction quality checker test")
    logger.info("=" * 60)
    
    # Create custom business rules
    business_rules = BusinessRules(
        co2_range=(300, 1500),
        temperature_range=(16, 32),
        humidity_range=(25, 75),
        occupancy_range=(0, 8),
        comfort_co2_threshold=800
    )
    
    # Create quality checker
    quality_checker = PredictionQualityChecker(business_rules)
    
    # Generate test data
    logger.info("Generating test prediction data...")
    
    # Normal prediction data
    normal_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-20', periods=100, freq='30min'),
        'room_id': np.random.choice([1, 2, 3], 100),
        'co2': np.random.normal(750, 100, 100),  # Normal range
        'temperature': np.random.normal(23, 2, 100),  # Normal range
        'humidity': np.random.normal(45, 10, 100),  # Normal range
        'occupancy': np.random.normal(2, 0.5, 100)  # Normal range
    })
    
    # Add some problematic data for testing
    problem_data = normal_data.copy()
    problem_data.loc[0, 'co2'] = 5000  # Abnormally high CO2
    problem_data.loc[1, 'temperature'] = 50  # Abnormally high temperature
    problem_data.loc[2, 'humidity'] = 5  # Abnormally low humidity
    problem_data.loc[3, 'occupancy'] = 15  # Abnormally high occupancy
    
    # Add some null values
    problem_data.loc[4:6, 'co2'] = np.nan
    
    # Test 1: Normal data
    logger.info("Test 1: Normal prediction data")
    result1 = quality_checker.check_prediction_quality(normal_data)
    
    print("\nNormal data test results:")
    print(f"Check passed: {'PASS' if result1.passed else 'FAIL'}")
    print(f"Confidence score: {result1.confidence_score:.1f}/100")
    print(f"Warning count: {len(result1.warnings)}")
    print(f"Error count: {len(result1.errors)}")
    print(f"Violation count: {len(result1.business_rule_violations)}")
    
    # Test 2: Problem data
    logger.info("\nTest 2: Prediction data with problems")
    result2 = quality_checker.check_prediction_quality(problem_data)
    
    print("\nProblem data test results:")
    print(f"Check passed: {'PASS' if result2.passed else 'FAIL'}")
    print(f"Confidence score: {result2.confidence_score:.1f}/100")
    print(f"Warning count: {len(result2.warnings)}")
    print(f"Error count: {len(result2.errors)}")
    print(f"Violation count: {len(result2.business_rule_violations)}")
    
    if result2.business_rule_violations:
        print("\nBusiness rule violations:")
        for violation in result2.business_rule_violations:
            print(f"  - {violation}")
    
    if result2.warnings:
        print("\nWarnings:")
        for warning in result2.warnings[:3]:  # Show only first 3
            print(f"  - {warning}")
    
    # Test 3: Generate complete quality report
    logger.info("\nTest 3: Generate complete quality report")
    report = quality_checker.generate_quality_report(result2)
    
    print("\n" + "="*60)
    print("Complete quality check report:")
    print("="*60)
    print(report)
    
    # Save test results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    test_dir = "quality_test_results"
    os.makedirs(test_dir, exist_ok=True)
    
    # Save report
    with open(f"{test_dir}/quality_test_report_{timestamp}.txt", 'w', encoding='utf-8') as f:
        f.write(report)
    
    # Save test data
    normal_data.to_csv(f"{test_dir}/normal_test_data_{timestamp}.csv", index=False)
    problem_data.to_csv(f"{test_dir}/problem_test_data_{timestamp}.csv", index=False)
    
    logger.info(f"\nTest results saved to: {test_dir}/")
    
    return result1, result2

def test_business_rules():
    """Test different business rule configurations"""
    logger.info("\n" + "=" * 60)
    logger.info("Testing different business rule configurations")
    logger.info("=" * 60)
    
    # Strict business rules
    strict_rules = BusinessRules(
        co2_range=(400, 800),  # Stricter CO2 range
        temperature_range=(20, 26),  # Stricter temperature range
        comfort_co2_threshold=600  # Stricter comfort standard
    )
    
    # Loose business rules
    loose_rules = BusinessRules(
        co2_range=(200, 3000),  # More relaxed CO2 range
        temperature_range=(10, 40),  # More relaxed temperature range
        comfort_co2_threshold=1200  # More relaxed comfort standard
    )
    
    # Generate test data
    test_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-20', periods=50, freq='30min'),
        'room_id': [1] * 50,
        'co2': np.random.normal(900, 150, 50),  # Slightly high CO2
        'temperature': np.random.normal(27, 2, 50),  # Slightly high temperature
        'humidity': np.random.normal(50, 10, 50),
        'occupancy': np.random.normal(2, 0.5, 50)
    })
    
    # Test strict rules
    strict_checker = PredictionQualityChecker(strict_rules)
    strict_result = strict_checker.check_prediction_quality(test_data)
    
    print("Strict rules test results:")
    print(f"  Check passed: {'PASS' if strict_result.passed else 'FAIL'}")
    print(f"  Confidence score: {strict_result.confidence_score:.1f}/100")
    print(f"  Number of violations: {len(strict_result.business_rule_violations)}")
    
    # Test loose rules
    loose_checker = PredictionQualityChecker(loose_rules)
    loose_result = loose_checker.check_prediction_quality(test_data)
    
    print("\nLoose rules test results:")
    print(f"  Check passed: {'PASS' if loose_result.passed else 'FAIL'}")
    print(f"  Confidence score: {loose_result.confidence_score:.1f}/100")
    print(f"  Number of violations: {len(loose_result.business_rule_violations)}")
    
    return strict_result, loose_result

if __name__ == "__main__":
    try:
        # Test basic quality check functionality
        normal_result, problem_result = test_quality_checker()
        
        # Test different business rules
        strict_result, loose_result = test_business_rules()
        
        logger.info("\n" + "=" * 60)
        logger.info("All tests completed")
        logger.info("=" * 60)
        
        print("\nTest Summary:")
        print(f"Normal data confidence: {normal_result.confidence_score:.1f}/100")
        print(f"Problem data confidence: {problem_result.confidence_score:.1f}/100")
        print(f"Strict rules confidence: {strict_result.confidence_score:.1f}/100")
        print(f"Loose rules confidence: {loose_result.confidence_score:.1f}/100")
        
    except Exception as e:
        logger.error(f"Error occurred during testing: {str(e)}")
        raise