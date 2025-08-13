#!/usr/bin/env python3
"""
Prediction pipeline run script

This script demonstrates how to use the complete prediction pipeline, including:
1. Execute prediction
2. Quality check
3. Result saving
4. Report generation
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
    """Load configuration file"""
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
            
            # Merge configuration
            default_config.update(user_config)
            logger.info(f"Configuration file loaded: {config_file}")
        except Exception as e:
            logger.warning(f"Failed to load config file, using default config: {str(e)}")
    
    return default_config

def create_business_rules(rules_config: dict) -> BusinessRules:
    """Create business rules object from configuration"""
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
    """Run single prediction"""
    logger.info("=" * 60)
    logger.info("Starting single prediction task execution")
    logger.info("=" * 60)
    
    # Create business rules
    business_rules = create_business_rules(config['business_rules'])
    
    # Create prediction pipeline
    pipeline = PredictionPipeline(
        model_path=config['model_path'],
        db_config=config['db_config'],
        business_rules=business_rules,
        quality_threshold=config['quality_threshold']
    )
    
    # Set prediction date range
    if args.start_date and args.end_date:
        start_date = args.start_date
        end_date = args.end_date
    else:
        # Default predict next 7 days
        start_date = datetime.now().strftime('%Y-%m-%d')
        end_date = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
    
    logger.info(f"Prediction time range: {start_date} to {end_date}")
    
    # Run prediction pipeline
    result = pipeline.run_prediction_with_quality_check(
        start_date=start_date,
        end_date=end_date,
        save_to_db=config['prediction_settings']['save_to_db'],
        save_to_file=config['prediction_settings']['save_to_file']
    )
    
    # Output result summary
    logger.info("=" * 60)
    logger.info("Prediction task execution results")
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
        print(f"Generated prediction records: {len(result['predictions'])}")
    
    if result['warnings']:
        print("\n[WARNING] Warning messages:")
        for warning in result['warnings']:
            print(f"  - {warning}")
    
    if result['errors']:
        print("\n[ERROR] Error messages:")
        for error in result['errors']:
            print(f"  - {error}")
    
    return result

def run_batch_prediction(args, config):
    """Run batch prediction"""
    logger.info("=" * 60)
    logger.info("Starting batch prediction task execution")
    logger.info("=" * 60)
    
    # Create business rules
    business_rules = create_business_rules(config['business_rules'])
    
    # Create prediction pipeline
    pipeline = PredictionPipeline(
        model_path=config['model_path'],
        db_config=config['db_config'],
        business_rules=business_rules,
        quality_threshold=config['quality_threshold']
    )
    
    # Generate batch configuration
    batch_configs = []
    
    if args.batch_file:
        # Load batch configuration from file
        try:
            with open(args.batch_file, 'r', encoding='utf-8') as f:
                batch_configs = json.load(f)
            logger.info(f"Loaded {len(batch_configs)} batch configurations from file")
        except Exception as e:
            logger.error(f"Failed to load batch configuration file: {str(e)}")
            return
    else:
        # Generate default batch configuration (next 7 days, one batch per day)
        for i in range(7):
            start_date = (datetime.now() + timedelta(days=i)).strftime('%Y-%m-%d')
            end_date = (datetime.now() + timedelta(days=i+1)).strftime('%Y-%m-%d')
            
            batch_configs.append({
                'start_date': start_date,
                'end_date': end_date,
                'save_to_db': config['prediction_settings']['save_to_db'],
                'save_to_file': config['prediction_settings']['save_to_file']
            })
        
        logger.info(f"Generated {len(batch_configs)} default batch configurations")
    
    # Run batch prediction
    results = pipeline.run_batch_prediction_with_monitoring(batch_configs)
    
    # Output batch results summary
    logger.info("=" * 60)
    logger.info("Batch prediction task execution results")
    logger.info("=" * 60)
    
    total_batches = len(results)
    successful_predictions = sum(1 for r in results if r['prediction_successful'])
    passed_quality_checks = sum(1 for r in results if r['quality_check_passed'])
    
    print(f"Total batches: {total_batches}")
    print(f"Prediction success rate: {successful_predictions}/{total_batches} ({successful_predictions/total_batches*100:.1f}%)")
    print(f"Quality check pass rate: {passed_quality_checks}/{total_batches} ({passed_quality_checks/total_batches*100:.1f}%)")
    
    # Show failed batches
    failed_batches = [r for r in results if not r['prediction_successful']]
    if failed_batches:
        print(f"\nFailed batches: {len(failed_batches)}")
        for batch in failed_batches[:3]:  # Only show first 3
            print(f"  Batch {batch['batch_index']}: {batch.get('errors', ['Unknown error'])[0]}")
    
    return results

def run_quality_test(args, config):
    """Run quality check test"""
    logger.info("=" * 60)
    logger.info("Starting quality check test execution")
    logger.info("=" * 60)
    
    from prediction.quality_checker import PredictionQualityChecker
    import pandas as pd
    import numpy as np
    
    # Create business rules
    business_rules = create_business_rules(config['business_rules'])
    quality_checker = PredictionQualityChecker(business_rules)
    
    # Generate test data
    logger.info("Generating test prediction data...")
    
    test_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-20', periods=100, freq='30min'),
        'room_id': np.random.choice([1, 2, 3], 100),
        'co2': np.random.normal(800, 150, 100),
        'temperature': np.random.normal(23, 3, 100),
        'humidity': np.random.normal(50, 15, 100),
        'occupancy': np.random.normal(2, 0.8, 100)
    })
    
    # Add some outliers for testing
    test_data.loc[0, 'co2'] = 5000  # Abnormally high CO2
    test_data.loc[1, 'temperature'] = 50  # Abnormally high temperature
    test_data.loc[2, 'humidity'] = 5  # Abnormally low humidity
    
    # Execute quality check
    result = quality_checker.check_prediction_quality(test_data)
    
    # Generate and display report
    report = quality_checker.generate_quality_report(result)
    print(report)
    
    # Save test results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    test_dir = "quality_test_results"
    os.makedirs(test_dir, exist_ok=True)
    
    with open(f"{test_dir}/quality_test_{timestamp}.txt", 'w', encoding='utf-8') as f:
        f.write(report)
    
    test_data.to_csv(f"{test_dir}/test_data_{timestamp}.csv", index=False)
    
    logger.info(f"Quality check test completed, results saved to {test_dir}/")
    
    return result

def main():
    parser = argparse.ArgumentParser(description='TFT prediction pipeline run script')
    parser.add_argument('--mode', choices=['single', 'batch', 'test'], default='single',
                       help='Run mode: single(single prediction), batch(batch prediction), test(quality check test)')
    parser.add_argument('--config', help='Configuration file path')
    parser.add_argument('--start-date', help='Prediction start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', help='Prediction end date (YYYY-MM-DD)')
    parser.add_argument('--batch-file', help='Batch configuration file path')
    parser.add_argument('--no-db', action='store_true', help='Do not save to database')
    parser.add_argument('--no-file', action='store_true', help='Do not save to file')
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config(args.config)
    
    # Adjust configuration based on command line parameters
    if args.no_db:
        config['prediction_settings']['save_to_db'] = False
    if args.no_file:
        config['prediction_settings']['save_to_file'] = False
    
    # Execute corresponding function based on mode
    try:
        if args.mode == 'single':
            result = run_single_prediction(args, config)
        elif args.mode == 'batch':
            result = run_batch_prediction(args, config)
        elif args.mode == 'test':
            result = run_quality_test(args, config)
        
        logger.info("Script execution completed")
        
    except KeyboardInterrupt:
        logger.info("User interrupted execution")
    except Exception as e:
        logger.error(f"Error occurred during script execution: {str(e)}")
        raise

if __name__ == "__main__":
    main()