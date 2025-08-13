#!/usr/bin/env python3
"""
prediction pipeline running script
how to use the complete prediction pipeline, including:
1. prediction execution
2. quality check
3. result saving
4. report generation
"""

from prediction.quality_checker import BusinessRules
from prediction.prediction_pipeline import PredictionPipeline
import logging
from datetime import datetime, timedelta
import json
import argparse
import sys
import os
# add project root to Python path
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, project_root)


# configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_file: str = None) -> dict:
    """load configuration file"""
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

            # merge configurations
            default_config.update(user_config)
            logger.info(f"loaded configuration file: {config_file}")
        except Exception as e:
            logger.warning(
                f"failed to load configuration file, using default configuration: {str(e)}")

    return default_config


def create_business_rules(rules_config: dict) -> BusinessRules:
    """create business rules object from configuration"""
    return BusinessRules(
        co2_range=tuple(rules_config.get('co2_range', [300, 2000])),
        temperature_range=tuple(rules_config.get(
            'temperature_range', [15, 35])),
        humidity_range=tuple(rules_config.get('humidity_range', [20, 80])),
        occupancy_range=tuple(rules_config.get('occupancy_range', [0, 10])),
        co2_max_hourly_change=rules_config.get('co2_max_hourly_change', 200),
        temperature_max_hourly_change=rules_config.get(
            'temperature_max_hourly_change', 5),
        humidity_max_hourly_change=rules_config.get(
            'humidity_max_hourly_change', 20),
        occupancy_max_hourly_change=rules_config.get(
            'occupancy_max_hourly_change', 5),
        comfort_temperature_range=tuple(rules_config.get(
            'comfort_temperature_range', [20, 26])),
        comfort_humidity_range=tuple(rules_config.get(
            'comfort_humidity_range', [30, 70])),
        comfort_co2_threshold=rules_config.get('comfort_co2_threshold', 1000)
    )


def run_single_prediction(args, config):
    """run single prediction"""
    logger.info("=" * 60)
    logger.info("start executing single prediction task")
    logger.info("=" * 60)

    # create business rules
    business_rules = create_business_rules(config['business_rules'])

    # create prediction pipeline
    pipeline = PredictionPipeline(
        model_path=config['model_path'],
        db_config=config['db_config'],
        business_rules=business_rules,
        quality_threshold=config['quality_threshold']
    )

    # set prediction date range
    if args.start_date and args.end_date:
        start_date = args.start_date
        end_date = args.end_date
    else:
        # default prediction for next 7 days
        start_date = datetime.now().strftime('%Y-%m-%d')
        end_date = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')

    logger.info(f"prediction date range: {start_date} to {end_date}")

    # run prediction pipeline
    result = pipeline.run_prediction_with_quality_check(
        start_date=start_date,
        end_date=end_date,
        save_to_db=config['prediction_settings']['save_to_db'],
        save_to_file=config['prediction_settings']['save_to_file']
    )

    # output result summary
    logger.info("=" * 60)
    logger.info("prediction task execution result")
    logger.info("=" * 60)

    print(
        f"prediction execution status: {'success' if result['prediction_successful'] else 'failed'}")
    print(
        f"quality check status: {'passed' if result['quality_check_passed'] else 'failed'}")

    if result['quality_result']:
        print(
            f"confidence score: {result['quality_result'].confidence_score:.1f}/100")

        if result['quality_result'].warnings:
            print(f"warning count: {len(result['quality_result'].warnings)}")

        if result['quality_result'].errors:
            print(f"error count: {len(result['quality_result'].errors)}")

    if result['predictions'] is not None:
        print(
            f"generated prediction record count: {len(result['predictions'])}")

    if result['warnings']:
        print("\nwarning information:")
        for warning in result['warnings']:
            print(f"  - {warning}")

    if result['errors']:
        print("\nerror information:")
        for error in result['errors']:
            print(f"  - {error}")

    return result


def run_batch_prediction(args, config):
    """run batch prediction"""
    logger.info("=" * 60)
    logger.info("start executing batch prediction task")
    logger.info("=" * 60)

    # create business rules
    business_rules = create_business_rules(config['business_rules'])

    # create prediction pipeline
    pipeline = PredictionPipeline(
        model_path=config['model_path'],
        db_config=config['db_config'],
        business_rules=business_rules,
        quality_threshold=config['quality_threshold']
    )

    # generate batch configuration
    batch_configs = []

    if args.batch_file:
        # load batch configuration from file
        try:
            with open(args.batch_file, 'r', encoding='utf-8') as f:
                batch_configs = json.load(f)
            logger.info(
                f"loaded {len(batch_configs)} batch configurations from file")
        except Exception as e:
            logger.error(f"failed to load batch configuration file: {str(e)}")
            return
    else:
        # generate default batch configuration (next 7 days, one batch per day)
        for i in range(7):
            start_date = (datetime.now() + timedelta(days=i)
                          ).strftime('%Y-%m-%d')
            end_date = (datetime.now() + timedelta(days=i+1)
                        ).strftime('%Y-%m-%d')

            batch_configs.append({
                'start_date': start_date,
                'end_date': end_date,
                'save_to_db': config['prediction_settings']['save_to_db'],
                'save_to_file': config['prediction_settings']['save_to_file']
            })

        logger.info(
            f"generated {len(batch_configs)} default batch configurations")

    # run batch prediction
    results = pipeline.run_batch_prediction_with_monitoring(batch_configs)

    # output batch result summary
    logger.info("=" * 60)
    logger.info("batch prediction task execution result")
    logger.info("=" * 60)

    total_batches = len(results)
    successful_predictions = sum(
        1 for r in results if r['prediction_successful'])
    passed_quality_checks = sum(
        1 for r in results if r['quality_check_passed'])

    print(f"total batch count: {total_batches}")
    print(
        f"prediction success rate: {successful_predictions}/{total_batches} ({successful_predictions/total_batches*100:.1f}%)")
    print(
        f"quality check pass rate: {passed_quality_checks}/{total_batches} ({passed_quality_checks/total_batches*100:.1f}%)")

    # Show failed batches
    failed_batches = [r for r in results if not r['prediction_successful']]
    if failed_batches:
        print(f"\nfailed batches: {len(failed_batches)}")
        for batch in failed_batches[:3]:  # only show first 3
            print(
                f"batch {batch['batch_index']}: {batch.get('errors', ['unknown error'])[0]}")

    return results


def run_quality_test(args, config):
    """run quality check test"""
    logger.info("=" * 60)
    logger.info("start executing quality check test")
    logger.info("=" * 60)

    from prediction.quality_checker import PredictionQualityChecker
    import pandas as pd
    import numpy as np

    # create business rules
    business_rules = create_business_rules(config['business_rules'])
    quality_checker = PredictionQualityChecker(business_rules)

    # generate test data
    logger.info("generating test prediction data...")

    test_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-20', periods=100, freq='30min'),
        'room_id': np.random.choice([1, 2, 3], 100),
        'co2': np.random.normal(800, 150, 100),
        'temperature': np.random.normal(23, 3, 100),
        'humidity': np.random.normal(50, 15, 100),
        'occupancy': np.random.normal(2, 0.8, 100)
    })

    # add some abnormal values for testing
    test_data.loc[0, 'co2'] = 5000  # high CO2
    test_data.loc[1, 'temperature'] = 50  # high temperature
    test_data.loc[2, 'humidity'] = 5  # low humidity

    # execute quality check
    result = quality_checker.check_prediction_quality(test_data)

    # generate and display report
    report = quality_checker.generate_quality_report(result)
    print(report)

    # save test result
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    test_dir = "quality_test_results"
    os.makedirs(test_dir, exist_ok=True)

    with open(f"{test_dir}/quality_test_{timestamp}.txt", 'w', encoding='utf-8') as f:
        f.write(report)

    test_data.to_csv(f"{test_dir}/test_data_{timestamp}.csv", index=False)

    logger.info(f"quality check test completed, results saved to {test_dir}/")

    return result


def main():
    parser = argparse.ArgumentParser(
        description='TFT prediction pipeline running script')
    parser.add_argument('--mode', choices=['single', 'batch', 'test'], default='single',
                        help='running mode: single(single prediction), batch(batch prediction), test(quality check test)')
    parser.add_argument('--config', help='configuration file path')
    parser.add_argument(
        '--start-date', help='prediction start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', help='prediction end date (YYYY-MM-DD)')
    parser.add_argument('--batch-file', help='batch configuration file path')
    parser.add_argument('--no-db', action='store_true',
                        help='do not save to database')
    parser.add_argument('--no-file', action='store_true',
                        help='do not save to file')

    args = parser.parse_args()

    # load configuration
    config = load_config(args.config)

    # adjust configuration based on command line arguments
    if args.no_db:
        config['prediction_settings']['save_to_db'] = False
    if args.no_file:
        config['prediction_settings']['save_to_file'] = False

    # execute according to mode
    try:
        if args.mode == 'single':
            result = run_single_prediction(args, config)
        elif args.mode == 'batch':
            result = run_batch_prediction(args, config)
        elif args.mode == 'test':
            result = run_quality_test(args, config)

        logger.info("script execution completed")

    except KeyboardInterrupt:
        logger.info("user interrupted execution")
    except Exception as e:
        logger.error(f"error occurred during script execution: {str(e)}")
        raise


if __name__ == "__main__":
    main()
