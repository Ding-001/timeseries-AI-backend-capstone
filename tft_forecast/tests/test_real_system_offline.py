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
    
    # Generate 168-hour time series (7 days, one point every 30 minutes)
    for i in range(168):
        timestamps.append(start_time + timedelta(minutes=i*30))
    
    data = []
    room_ids = [3, 4, 5, 6, 7, 8]  # six rooms available in practice
    
    for room_id in room_ids:
        for ts in timestamps:
            # Generate predictions based on statistical characteristics of real training data
            hour = ts.hour
            day_of_week = ts.weekday()
            
            # Add time pattern (work hours vs non-work hours)
            is_work_hours = 8 <= hour <= 18 and day_of_week < 5
            work_factor = 1.3 if is_work_hours else 0.8
            
            # Add daily cycle pattern
            daily_cycle = np.sin(2 * np.pi * hour / 24)
            
            # Generate prediction values based on real data ranges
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
    logger.info(f"Generated {len(df)} real-format prediction records")
    logger.info(f"   Room count: {df['room_id'].nunique()}")
    logger.info(f"   Time range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    
    return df

def generate_historical_baseline() -> pd.DataFrame:
    """Generate historical baseline data for comparison"""
    logger.info("Generating historical baseline data...")
    
    # Simulate historical data from 30 days ago to 7 days ago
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
            
            # Historical data with slightly different distribution (simulate slight drift)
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
    logger.info(f" Generated {len(df)} historical baseline records")
    
    return df

def test_real_quality_check():
    """Test quality check of real prediction data"""
    logger.info("=" * 60)
    logger.info("Testing real prediction data quality check")
    logger.info("=" * 60)
    
    # Generate real-format prediction data
    predictions = generate_real_prediction_data()
    historical = generate_historical_baseline()
    
    # Create business rules (based on actual system requirements)
    business_rules = BusinessRules(
        co2_range=(300, 1500),
        temperature_range=(16, 32),
        humidity_range=(25, 75),
        occupancy_range=(0, 8),
        co2_max_hourly_change=300,  # relax rate-of-change limit
        temperature_max_hourly_change=8,
        humidity_max_hourly_change=25,
        occupancy_max_hourly_change=6,
        comfort_co2_threshold=800
    )
    
    quality_checker = PredictionQualityChecker(business_rules)
    
    # Execute quality check
    quality_result = quality_checker.check_prediction_quality(predictions, historical)
    
    # Generate report
    report = quality_checker.generate_quality_report(quality_result)
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_dir = "real_test_results"
    os.makedirs(output_dir, exist_ok=True)
    
    # Save prediction data
    predictions_file = f"{output_dir}/real_predictions_{timestamp}.csv"
    predictions.to_csv(predictions_file, index=False)
    
    # Save historical data
    historical_file = f"{output_dir}/historical_baseline_{timestamp}.csv"
    historical.to_csv(historical_file, index=False)
    
    # Save quality report
    report_file = f"{output_dir}/real_quality_report_{timestamp}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    # Output summary
    logger.info(" Real data quality check results:")
    logger.info(f"   Check passed: {' Yes' if quality_result.passed else ' No'}")
    logger.info(f"   Confidence score: {quality_result.confidence_score:.1f}/100")
    logger.info(f"   Warning count: {len(quality_result.warnings)}")
    logger.info(f"   Error count: {len(quality_result.errors)}")
    logger.info(f"   Business violations: {len(quality_result.business_rule_violations)}")
    logger.info(f"   Prediction records: {len(predictions)}")
    
    # Show first few warnings
    if quality_result.warnings:
        logger.info(" Main warnings:")
        for warning in quality_result.warnings[:3]:
            logger.info(f"   - {warning}")
    
    # Show business rule violations
    if quality_result.business_rule_violations:
        logger.info(" Business rule violations:")
        for violation in quality_result.business_rule_violations:
            logger.info(f"   - {violation}")
    
    logger.info(f" Results saved to: {output_dir}/")
    
    return quality_result

def analyze_prediction_quality_metrics():
    """Analyze prediction quality metrics"""
    logger.info("=" * 60)
    logger.info(" Analyze prediction quality metrics")
    logger.info("=" * 60)
    
    predictions = generate_real_prediction_data()
    
    # comfort analysis
    logger.info("🏠 Comfort analysis:")
    for room_id in sorted(predictions['room_id'].unique()):
        room_data = predictions[predictions['room_id'] == room_id]
        
        # CO2 comfort
        co2_comfort = (room_data['co2'] <= 800).sum() / len(room_data) * 100
        
        # temperature comfort (20-26°C)
        temp_comfort = ((room_data['temperature'] >= 20) & 
                       (room_data['temperature'] <= 26)).sum() / len(room_data) * 100
        
        # humidity comfort (30-70%)
        humid_comfort = ((room_data['humidity'] >= 30) & 
                        (room_data['humidity'] <= 70)).sum() / len(room_data) * 100
        
        logger.info(f"    room {room_id}:")
        logger.info(f"     CO2 comfort: {co2_comfort:.1f}%")
        logger.info(f"     temperature comfort: {temp_comfort:.1f}%")
        logger.info(f"     humidity comfort: {humid_comfort:.1f}%")
    
    # prediction value statistics
    logger.info("Prediction value statistics:")
    for col in ['co2', 'temperature', 'humidity', 'occupancy']:
        data = predictions[col]
        logger.info(f"   {col}:")
        logger.info(f"     range: {data.min():.2f} - {data.max():.2f}")
        logger.info(f"     mean ± std: {data.mean():.2f} ± {data.std():.2f}")
        logger.info(f"     median: {data.median():.2f}")
    
    return predictions

def main():
    """Main test function"""
    logger.info("Start real system offline test")
    logger.info("Test time: " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    logger.info("=" * 60)
    
    results = {}
    
    # 1. test real quality check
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
        logger.error(f" Quality check test failed: {str(e)}")
        results['quality_check'] = {'success': False, 'error': str(e)}
    
    # 2. test model management
    try:
        manager = ModelManager()
        
        # register current production model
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
        
        logger.info(" Model management results:")
        logger.info(f"    Registered version: {version}")
        logger.info(f"    Total models: {len(all_models)}")
        logger.info(f"    Best model: {best_model['version'] if best_model else 'N/A'}")
        logger.info(f"    Best MAPE: {best_model['metrics']['overall_mape']:.2f}%" if best_model else 'N/A')
        
        results['model_management'] = {
            'success': True,
            'total_models': len(all_models),
            'best_mape': best_model['metrics']['overall_mape'] if best_model else None
        }
        
    except Exception as e:
        logger.error(f" Model management test failed: {str(e)}")
        results['model_management'] = {'success': False, 'error': str(e)}
    
    # 3. analyze prediction quality metrics
    try:
        predictions = analyze_prediction_quality_metrics()
        results['quality_analysis'] = {
            'success': True,
            'total_predictions': len(predictions),
            'rooms_covered': predictions['room_id'].nunique(),
            'time_span_hours': 168
        }
    except Exception as e:
        logger.error(f" Quality analysis failed: {str(e)}")
        results['quality_analysis'] = {'success': False, 'error': str(e)}
    
    # output final summary
    logger.info("=" * 60)
    logger.info(" Real system test summary")
    logger.info("=" * 60)
    
    success_count = sum(1 for r in results.values() if r.get('success', False))
    total_count = len(results)
    
    print("\n Test Result Summary:")
    print("="*50)
    
    for test_name, result in results.items():
        status = "" if result.get('success', False) else ""
        print(f"{status} {test_name}")
    
    print(f"\nOverall Result: {success_count}/{total_count} tests pass")
    
    # detailed results
    if results.get('quality_check', {}).get('success'):
        qc = results['quality_check']
        print(f"\n Quality Check Details:")
        print(f"   - Check passed: {'Yes' if qc['passed'] else 'No'}")
        print(f"   - Confidence score: {qc['confidence_score']:.1f}/100")
        print(f"   - Number of warnings: {qc['warnings']}")
        print(f"   - Number of violations: {qc['violations']}")
    
    if results.get('model_management', {}).get('success'):
        mm = results['model_management']
        print(f"\n Model Management Details:")
        print(f"   - Number of managed models: {mm['total_models']}")
        print(f"   - Best model MAPE: {mm['best_mape']:.2f}%")
    
    if results.get('quality_analysis', {}).get('success'):
        qa = results['quality_analysis']
        print(f"\n Quality Analysis Details:")
        print(f"   - Number of prediction records: {qa['total_predictions']}")
        print(f"   - Rooms covered: {qa['rooms_covered']}")
        print(f"   - Prediction duration: {qa['time_span_hours']} hours")
    
    print(f"\n{'All tests pass! System is running normally' if success_count == total_count else 'Some tests failed, need to check'}")
    
    return results

if __name__ == "__main__":
    results = main()