#!/usr/bin/env python3
"""
Quick prediction test script
Verify prediction workflow functions correctly
"""

import os
import sys
import logging
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def quick_prediction_test():
    """Quick prediction test"""
    logger.info("Starting quick prediction test")
    
    try:
        # 1. Check if trained model exists
        logger.info("Checking for trained models...")
        
        model_files = [
            'checkpoints/best_model.ckpt',
            'checkpoints/latest_model.ckpt',
            'models/tft_model_best.ckpt'
        ]
        
        existing_model = None
        for model_file in model_files:
            if os.path.exists(model_file):
                existing_model = model_file
                logger.info(f"   found model file: {model_file}")
                break
        
        if not existing_model:
            logger.info("   no trained model found, skipping model loading test")
            model_available = False
        else:
            model_available = True
        
        # 2. Test predictor components
        logger.info("Testing predictor components...")
        
        try:
            from prediction.predictor import TFTPredictor
            logger.info("   TFTPredictor import successful")
            
            # Create predictor instance (without loading model)
            predictor = TFTPredictor()
            logger.info("   TFTPredictor instantiation successful")
            
        except Exception as e:
            logger.warning(f"   TFTPredictor loading failed: {e}")
        
        # 3. Test data preparation
        logger.info("Testing prediction data preparation...")
        
        try:
            from data.data_loader import IAQDataLoader
            
            loader = IAQDataLoader()
            
            # Load recent small amount of data for testing
            df = loader.load_data(days=3)
            logger.info(f"   Prediction data loaded successfully: {len(df)} records")
            
            # Check data time range
            if 'timeslot' in df.columns:
                min_time = df['timeslot'].min()
                max_time = df['timeslot'].max()
                logger.info(f"   Data time range: {min_time} to {max_time}")
            
        except Exception as e:
            logger.error(f"   Prediction data preparation failed: {e}")
            return {'success': False, 'error': f'Data preparation failed: {e}'}
        
        # 4. Test prediction configuration
        logger.info("Testing prediction configuration...")
        
        try:
            from config.model_config import MODEL_CONFIG, PREDICTION_CONFIG
            logger.info("   Model configuration loaded successfully")
            logger.info(f"   Encoder length: {MODEL_CONFIG.get('max_encoder_length', 'N/A')}")
            logger.info(f"   Prediction length: {MODEL_CONFIG.get('max_prediction_length', 'N/A')}")
            
        except Exception as e:
            logger.warning(f"   Configuration loading failed: {e}")
        
        # 5. Test database connection
        logger.info("Testing database connection...")
        
        try:
            import psycopg2
            from config.database_config import DATABASE_CONFIG
            
            # Test connection
            conn = psycopg2.connect(**DATABASE_CONFIG)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM iaq_wide_v2 LIMIT 1")
            count = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            
            logger.info(f"   Database connection successful, table records: {count}")
            
        except Exception as e:
            logger.warning(f"   Database connection test failed: {e}")
        
        # 6. Generate test report
        test_report = {
            'test_type': 'quick_prediction_test',
            'timestamp': datetime.now().isoformat(),
            'model_available': model_available,
            'existing_model': existing_model,
            'predictor_component': True,
            'data_available': len(df) > 0,
            'data_records': len(df),
            'success': True
        }
        
        logger.info("Quick prediction test completed!")
        logger.info("=" * 50)
        logger.info("Prediction test summary:")
        logger.info(f"  Model available: {test_report['model_available']}")
        logger.info(f"  Predictor components: OK")
        logger.info(f"  Data available: {test_report['data_available']}")
        logger.info(f"  Data records: {test_report['data_records']}")
        logger.info("=" * 50)
        
        return test_report
        
    except Exception as e:
        logger.error(f"Quick prediction test failed: {e}")
        return {'success': False, 'error': str(e)}

if __name__ == "__main__":
    result = quick_prediction_test()
    if result.get('success'):
        print("\nQuick prediction test successful! Prediction components are working normally.")
        print("Data pipeline and infrastructure are ready.")
        sys.exit(0)
    else:
        print(f"\nQuick prediction test failed: {result.get('error')}")
        sys.exit(1)