#!/usr/bin/env python3
"""
Simplified quick test training script
Bypass complex config and logging issues
"""

import os
import sys
import logging
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def quick_test():
    """Simplified quick test"""
    logger.info("Starting simplified quick test")
    
    try:
        # 1. Test data loading
        logger.info("Testing data loading...")
        from data.data_loader import IAQDataLoader
        
        loader = IAQDataLoader()
        df = loader.load_data(days=7)  # only load 7 days data for quick test
        logger.info(f"   data loaded successfully: {len(df)} records")
        
        # 2. Test preprocessing
        logger.info("Testing data preprocessing...")
        from data.preprocessor import IAQDataPreprocessor
        
        preprocessor = IAQDataPreprocessor()
        df_processed = preprocessor.fit_transform(df)
        logger.info(f"   preprocessing successful: {df_processed.shape}")
        
        # 3. Test basic feature engineering
        logger.info("Testing feature engineering...")
        import numpy as np
        
        # Add basic time features
        df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
        df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
        
        logger.info(f"   feature engineering complete: {df_processed.shape[1]} features")
        
        # 4. Test basic statistics
        logger.info("Basic data statistics:")
        logger.info(f"   CO2: mean {df_processed['co2'].mean():.1f}, std {df_processed['co2'].std():.1f}")
        logger.info(f"   Temperature: mean {df_processed['temperature'].mean():.1f}, std {df_processed['temperature'].std():.1f}")
        logger.info(f"   Humidity: mean {df_processed['humidity'].mean():.1f}, std {df_processed['humidity'].std():.1f}")
        logger.info(f"   Room count: {df_processed['space_identifier'].nunique()}")
        
        # 5. Validate data quality
        logger.info("Data quality check:")
        null_counts = df_processed.isnull().sum()
        logger.info(f"   total missing values: {null_counts.sum()}")
        
        if null_counts.sum() == 0:
            logger.info("   no missing values")
        else:
            logger.info(f"   missing values found: {null_counts[null_counts > 0]}")
        
        # 6. Check time series continuity
        logger.info("Time series continuity check:")
        time_diff = df_processed['time_idx'].diff().dropna()
        logger.info(f"   time step differences: min {time_diff.min()}, max {time_diff.max()}, avg {time_diff.mean():.2f}")
        
        # 7. Mock training preparation
        logger.info("Mock training environment check:")
        
        # Check PyTorch availability
        import torch
        logger.info(f"   PyTorch version: {torch.__version__}")
        logger.info(f"   CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            logger.info(f"   CUDA device: {torch.cuda.get_device_name()}")
        
        # Check Lightning availability
        import pytorch_lightning as pl
        logger.info(f"   PyTorch Lightning version: {pl.__version__}")
        
        # Check key modules
        from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet
        logger.info("   PyTorch Forecasting module available")
        
        # 8. Generate test report
        test_report = {
            'test_type': 'simplified_quick_test',
            'timestamp': datetime.now().isoformat(),
            'data_records': len(df_processed),
            'data_shape': df_processed.shape,
            'rooms_count': df_processed['space_identifier'].nunique(),
            'time_range_hours': (df_processed['time_idx'].max() - df_processed['time_idx'].min()),
            'missing_values': null_counts.sum(),
            'pytorch_available': True,
            'cuda_available': torch.cuda.is_available(),
            'success': True
        }
        
        logger.info("Simplified quick test complete!")
        logger.info("=" * 50)
        logger.info("Test summary:")
        logger.info(f"  Data records: {test_report['data_records']}")
        logger.info(f"  Data shape: {test_report['data_shape']}")
        logger.info(f"  Room count: {test_report['rooms_count']}")
        logger.info(f"  Time range: {test_report['time_range_hours']} hours")
        logger.info(f"  CUDA available: {test_report['cuda_available']}")
        logger.info("=" * 50)
        
        return test_report
        
    except Exception as e:
        logger.error(f"Simplified quick test failed: {e}")
        return {'success': False, 'error': str(e)}

if __name__ == "__main__":
    result = quick_test()
    if result.get('success'):
        print("\nQuick test passed! All basic components working.")
        print("Ready to proceed with full training pipeline test.")
        sys.exit(0)
    else:
        print(f"\nQuick test failed: {result.get('error')}")
        sys.exit(1)