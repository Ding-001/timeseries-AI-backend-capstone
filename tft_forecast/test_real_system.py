#!/usr/bin/env python3
"""
Test real system - using actual prediction data and real quality checks
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import pandas as pd
import psycopg2
from datetime import datetime
import logging

# Import modules
sys.path.append('prediction')
sys.path.append('monitoring')

from prediction.quality_checker import PredictionQualityChecker, BusinessRules
from monitoring.model_manager import ModelManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_real_predictions() -> pd.DataFrame:
    """Load real prediction data from database"""
    logger.info("Loading real prediction data from database...")
    
    try:
        # Database connection
        conn = psycopg2.connect(
            host="localhost",
            port=5433,
            database="app",
            user="jeffery",
            password="password"
        )
        
        # Query prediction data
        query = """
        SELECT timestamp, room_id, co2, temperature, humidity, occupancy
        FROM iaq_predictions_v2 
        ORDER BY timestamp, room_id
        """
        
        df = pd.read_sql(query, conn)
        conn.close()
        
        logger.info(f"Successfully loaded {len(df)} real prediction records")
        logger.info(f"   Time range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        logger.info(f"   Number of rooms: {df['room_id'].nunique()}")
        
        return df
        
    except Exception as e:
        logger.error(f"Failed to load prediction data: {str(e)}")
        return pd.DataFrame()

def load_historical_data() -> pd.DataFrame:
    """Load historical data from database for comparison"""
    logger.info("Loading historical data from database...")
    
    try:
        conn = psycopg2.connect(
            host="localhost",
            port=5433,
            database="app",
            user="jeffery",
            password="password"
        )
        
        # Query historical data from last 30 days
        query = """
        SELECT timeslot as timestamp, space_identifier as room_id, 
               co2, temperature, humidity, occupancy
        FROM iaq_wide_v2 
        WHERE timeslot >= NOW() - INTERVAL '30 days'
        ORDER BY timeslot DESC
        LIMIT 5000
        """
        
        df = pd.read_sql(query, conn)
        conn.close()
        
        # Rename columns to match prediction data format
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        logger.info(f"Successfully loaded {len(df)} historical records")
        if len(df) > 0:
            logger.info(f"   Time range: {df['timestamp'].min()} to {df['timestamp'].max()}")
            logger.info(f"   Number of rooms: {df['room_id'].nunique()}")
        
        return df
        
    except Exception as e:
        logger.error(f"Failed to load historical data: {str(e)}")
        return pd.DataFrame()

def test_real_quality_check():
    """Test real prediction data quality check"""
    logger.info("=" * 60)
    logger.info("Testing real prediction data quality check")
    logger.info("=" * 60)
    
    # Load real prediction data
    predictions = load_real_predictions()
    if predictions.empty:
        logger.error("Unable to load prediction data, test aborted")
        return False
    
    # Load historical data
    historical = load_historical_data()
    
    # Create quality checker
    business_rules = BusinessRules(
        co2_range=(300, 1500),
        temperature_range=(16, 32),
        humidity_range=(25, 75),
        occupancy_range=(0, 8),
        comfort_co2_threshold=800
    )
    
    quality_checker = PredictionQualityChecker(business_rules)
    
    # Execute quality check
    quality_result = quality_checker.check_prediction_quality(
        predictions, 
        historical if not historical.empty else None
    )
    
    # Generate report
    report = quality_checker.generate_quality_report(quality_result)
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Create output directory
    output_dir = "real_test_results"
    os.makedirs(output_dir, exist_ok=True)
    
    # Save prediction data
    predictions_file = f"{output_dir}/real_predictions_{timestamp}.csv"
    predictions.to_csv(predictions_file, index=False)
    
    # Save quality report
    report_file = f"{output_dir}/real_quality_report_{timestamp}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    # Output result summary
    logger.info("Real data quality check results:")
    logger.info(f"   Check passed: {'Yes' if quality_result.passed else 'No'}")
    logger.info(f"   Confidence score: {quality_result.confidence_score:.1f}/100")
    logger.info(f"   Warning count: {len(quality_result.warnings)}")
    logger.info(f"   Error count: {len(quality_result.errors)}")
    logger.info(f"   Business rule violations: {len(quality_result.business_rule_violations)}")
    logger.info(f"   Prediction records: {len(predictions)}")
    
    # Show first few warnings
    if quality_result.warnings:
        logger.info("Main warnings:")
        for warning in quality_result.warnings[:3]:
            logger.info(f"   - {warning}")
    
    # Show business rule violations
    if quality_result.business_rule_violations:
        logger.info("Business rule violations:")
        for violation in quality_result.business_rule_violations:
            logger.info(f"   - {violation}")
    
    logger.info(f"Results saved to: {output_dir}/")
    
    return quality_result

def test_real_model_management():
    """Test real model management"""
    logger.info("=" * 60)
    logger.info("Testing real model management")
    logger.info("=" * 60)
    
    manager = ModelManager()
    
    # Register current best model
    current_metrics = {
        'overall_mape': 14.07,
        'co2_mape': 24.01,
        'temperature_mape': 9.95,
        'humidity_mape': 22.25,
        'occupancy_mape': 0.06,
        'training_date': '2025-07-19',
        'validation_loss': 0.002165
    }
    
    version = manager.register_model(
        "checkpoints/best_model.ckpt", 
        current_metrics,
        "production_v1"
    )
    
    # Get all models
    all_models = manager.list_models()
    
    # Get best model
    best_model = manager.get_best_model()
    
    logger.info("Model management results:")
    logger.info(f"   Registered version: {version}")
    logger.info(f"   Total models: {len(all_models)}")
    logger.info(f"   Best model: {best_model['version'] if best_model else 'N/A'}")
    logger.info(f"   Best MAPE: {best_model['metrics']['overall_mape']:.2f}%" if best_model else 'N/A')
    
    return best_model

def analyze_prediction_patterns(predictions: pd.DataFrame):
    """Analyze prediction data patterns"""
    logger.info("=" * 60)
    logger.info("Analyzing prediction data patterns")
    logger.info("=" * 60)
    
    if predictions.empty:
        logger.warning("No prediction data to analyze")
        return
    
    # Basic statistics
    logger.info("Basic statistics:")
    for col in ['co2', 'temperature', 'humidity', 'occupancy']:
        if col in predictions.columns:
            data = predictions[col].dropna()
            logger.info(f"   {col}:")
            logger.info(f"     Mean: {data.mean():.2f}")
            logger.info(f"     Std: {data.std():.2f}")
            logger.info(f"     Range: {data.min():.2f} - {data.max():.2f}")
    
    # Room analysis
    logger.info("Room analysis:")
    for room_id in sorted(predictions['room_id'].unique()):
        room_data = predictions[predictions['room_id'] == room_id]
        logger.info(f"   Room {room_id}: {len(room_data)} records")
        
        # Comfort analysis
        if 'co2' in room_data.columns and 'temperature' in room_data.columns:
            co2_comfort = (room_data['co2'] <= 800).sum() / len(room_data) * 100
            temp_comfort = ((room_data['temperature'] >= 20) & 
                          (room_data['temperature'] <= 26)).sum() / len(room_data) * 100
            logger.info(f"     CO2 comfort: {co2_comfort:.1f}%")
            logger.info(f"     Temperature comfort: {temp_comfort:.1f}%")

def main():
    """Main test function"""
    logger.info("Starting real system test")
    logger.info("Test time: " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    logger.info("=" * 60)
    
    results = {}
    
    # 1. Test real quality check
    try:
        quality_result = test_real_quality_check()
        if quality_result:
            results['quality_check'] = {
                'success': True,
                'passed': quality_result.passed,
                'confidence_score': quality_result.confidence_score
            }
        else:
            results['quality_check'] = {'success': False}
    except Exception as e:
        logger.error(f"Quality check test failed: {str(e)}")
        results['quality_check'] = {'success': False, 'error': str(e)}
    
    # 2. Test model management
    try:
        best_model = test_real_model_management()
        results['model_management'] = {
            'success': True,
            'best_model_mape': best_model['metrics']['overall_mape'] if best_model else None
        }
    except Exception as e:
        logger.error(f"Model management test failed: {str(e)}")
        results['model_management'] = {'success': False, 'error': str(e)}
    
    # 3. Analyze prediction patterns
    try:
        predictions = load_real_predictions()
        if not predictions.empty:
            analyze_prediction_patterns(predictions)
            results['pattern_analysis'] = {'success': True, 'records': len(predictions)}
        else:
            results['pattern_analysis'] = {'success': False, 'reason': 'no_data'}
    except Exception as e:
        logger.error(f"Pattern analysis failed: {str(e)}")
        results['pattern_analysis'] = {'success': False, 'error': str(e)}
    
    # Output summary
    logger.info("=" * 60)
    logger.info("Real system test summary")
    logger.info("=" * 60)
    
    success_count = sum(1 for r in results.values() if r.get('success', False))
    total_count = len(results)
    
    for test_name, result in results.items():
        status = "Pass" if result.get('success', False) else "Fail"
        logger.info(f"{status} {test_name}")
    
    logger.info(f"\nOverall result: {success_count}/{total_count} tests passed")
    
    if results.get('quality_check', {}).get('success'):
        qc = results['quality_check']
        logger.info(f"Quality check confidence: {qc.get('confidence_score', 0):.1f}/100")
    
    if results.get('model_management', {}).get('success'):
        mm = results['model_management']
        logger.info(f"Best model MAPE: {mm.get('best_model_mape', 0):.2f}%")
    
    return results

if __name__ == "__main__":
    results = main()