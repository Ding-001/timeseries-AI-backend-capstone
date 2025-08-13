#!/usr/bin/env python3
"""
Prediction workflow integrity validation script
Test complete workflow from data loading to prediction result saving
"""

import os
import sys
import logging
from datetime import datetime, timedelta

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_prediction_workflow():
    """Test complete prediction workflow"""
    logger.info("Starting prediction workflow validation")
    
    workflow_report = {
        'test_type': 'prediction_workflow_test',
        'timestamp': datetime.now().isoformat(),
        'steps': {},
        'success': False
    }
    
    try:
        # Step 1: Test predictor initialization
        logger.info("Step 1: Test predictor initialization...")
        try:
            from prediction.predictor import TFTPredictor
            
            predictor = TFTPredictor()
            workflow_report['steps']['predictor_init'] = {
                'success': True,
                'message': 'Predictor initialization successful',
                'model_info': {
                    'encoder_length': predictor.training_dataset.max_encoder_length,
                    'prediction_length': predictor.training_dataset.max_prediction_length,
                    'target_variables': predictor.training_dataset.target_names
                }
            }
            logger.info("   Predictor initialized successfully")
            
        except Exception as e:
            workflow_report['steps']['predictor_init'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"   Predictor initialization failed: {e}")
            return workflow_report
        
        # Step 2: Test data preparation
        logger.info("Step 2: Test prediction data preparation...")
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
            
            logger.info(f"   Data preparation successful: {prediction_data.shape}")
            logger.info(f"   Time range: {workflow_report['steps']['data_preparation']['time_range']['min']} to {workflow_report['steps']['data_preparation']['time_range']['max']}")
            
        except Exception as e:
            workflow_report['steps']['data_preparation'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"   Data preparation failed: {e}")
            return workflow_report
        
        # Step 3: Test model prediction
        logger.info("Step 3: Test model prediction...")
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
            
            logger.info(f"   Model prediction successful: {predictions.shape}")
            logger.info(f"   Prediction targets: {workflow_report['steps']['model_prediction']['target_columns']}")
            
        except Exception as e:
            workflow_report['steps']['model_prediction'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"   Error Model prediction failed: {e}")
            return workflow_report
        
        # Step 4: Test prediction result validation
        logger.info("Step 4: Test prediction result validation...")
        try:
            # Check if prediction value ranges are reasonable
            quality_checks = {
                'has_nan_values': predictions.isnull().sum().sum() > 0,
                'has_infinite_values': False,
                'reasonable_ranges': {}
            }
            
            # Check for infinite values
            import numpy as np
            for col in predictions.select_dtypes(include=[np.number]).columns:
                if np.isinf(predictions[col]).any():
                    quality_checks['has_infinite_values'] = True
                    break
            
            # Check reasonable ranges (check based on target variables)
            if 'co2_prediction' in predictions.columns:
                co2_values = predictions['co2_prediction']
                quality_checks['reasonable_ranges']['co2'] = {
                    'min': float(co2_values.min()),
                    'max': float(co2_values.max()),
                    'mean': float(co2_values.mean()),
                    'reasonable': 200 <= co2_values.mean() <= 2000  # Reasonable CO2 range
                }
            
            if 'temperature_prediction' in predictions.columns:
                temp_values = predictions['temperature_prediction']
                quality_checks['reasonable_ranges']['temperature'] = {
                    'min': float(temp_values.min()),
                    'max': float(temp_values.max()),
                    'mean': float(temp_values.mean()),
                    'reasonable': 15 <= temp_values.mean() <= 30  # Reasonable temperature range
                }
            
            workflow_report['steps']['quality_validation'] = {
                'success': True,
                'quality_checks': quality_checks,
                'overall_quality': not (quality_checks['has_nan_values'] or quality_checks['has_infinite_values'])
            }
            
            if workflow_report['steps']['quality_validation']['overall_quality']:
                logger.info("   Success Prediction result quality check passed")
            else:
                logger.warning("   Warning Prediction result quality check found issues")
            
        except Exception as e:
            workflow_report['steps']['quality_validation'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"   Error Prediction result validation failed: {e}")
        
        # Step 5: Test prediction result saving (without actually writing to database)
        logger.info("Step 5: Test prediction result save format...")
        try:
            # Simulate save process, check data format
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
                logger.info(f"   Success Prediction result save format check passed: {len(predictions)} records pending save")
            else:
                logger.warning("   Warning Prediction result save format check failed: missing required columns")
            
        except Exception as e:
            workflow_report['steps']['save_preparation'] = {
                'success': False,
                'error': str(e)
            }
            logger.error(f"   Error Prediction result save test failed: {e}")
        
        # Comprehensive evaluation
        all_steps_success = all(
            step.get('success', False) 
            for step in workflow_report['steps'].values()
        )
        
        workflow_report['success'] = all_steps_success
        
        logger.info("=" * 60)
        logger.info("Prediction workflow integrity verification results:")
        logger.info("=" * 60)
        
        for step_name, step_result in workflow_report['steps'].items():
            status = "Success Success" if step_result.get('success') else "Error Failed"
            logger.info(f"  {step_name}: {status}")
            
            if not step_result.get('success') and 'error' in step_result:
                logger.info(f"    Error: {step_result['error']}")
        
        logger.info("=" * 60)
        
        if workflow_report['success']:
            logger.info("Launch Prediction workflow integrity verification successful!")
            logger.info("All prediction components are working normally and can be put into production use.")
        else:
            logger.info("Warning Prediction workflow has issues, needs fixing before production use.")
        
        return workflow_report
        
    except Exception as e:
        logger.error(f"Error Unexpected error occurred during prediction workflow verification: {e}")
        workflow_report['success'] = False
        workflow_report['fatal_error'] = str(e)
        return workflow_report

def main():
    """Main function"""
    try:
        result = test_prediction_workflow()
        
        # Save test report
        import json
        import numpy as np
        
        def convert_to_serializable(obj):
            """Convert numpy types to Python native types"""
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
        
        logger.info(f"Chart Test report saved: {report_file}")
        
        if result.get('success'):
            print("\nLaunch Prediction workflow integrity verification successful!")
            return 0
        else:
            print("\nError Prediction workflow integrity verification failed!")
            return 1
            
    except Exception as e:
        print(f"\nError Verification program execution failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())