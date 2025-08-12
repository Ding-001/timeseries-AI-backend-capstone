#!/usr/bin/env python3
"""
Simple test for MultiNormalizer configuration issues
"""

import os
import sys
import pandas as pd
import numpy as np

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from pytorch_forecasting.data import GroupNormalizer, MultiNormalizer
from pytorch_forecasting.data import TimeSeriesDataSet
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_multinormalizer():
    """Test MultiNormalizer configuration"""
    logger.info("Testing MultiNormalizer configuration...")
    
    # 1. Load small amount of data for testing
    loader = IAQDataLoader()
    df = loader.load_data(days=7)  # Only use 7 days of data for testing
    
    # 2. Basic preprocessing
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    # 3. Add periodic features
    df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
    df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
    df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
    df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
    
    # 4. Add noise to occupancy
    np.random.seed(42)
    df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
    
    logger.info(f"Data shape: {df_processed.shape}")
    logger.info(f"Target variable statistics:")
    targets = ['co2', 'temperature', 'humidity', 'occupancy']
    for target in targets:
        if target in df_processed.columns:
            logger.info(f"  {target}: mean={df_processed[target].mean():.3f}, std={df_processed[target].std():.3f}, min={df_processed[target].min():.3f}, max={df_processed[target].max():.3f}")
    
    # 5. Check NaN values
    logger.info("Checking NaN values:")
    for col in targets:
        if col in df_processed.columns:
            nan_count = df_processed[col].isnull().sum()
            inf_count = np.isinf(df_processed[col]).sum()
            logger.info(f"  {col}: NaN={nan_count}, Inf={inf_count}")
    
    # 6. Try different normalizer configurations
    test_configs = [
        {
            'name': 'Default GroupNormalizer',
            'normalizer': MultiNormalizer([
                GroupNormalizer(groups=["space_identifier"])
                for _ in targets
            ])
        },
        {
            'name': 'Standardized GroupNormalizer',
            'normalizer': MultiNormalizer([
                GroupNormalizer(groups=["space_identifier"], transformation="standard")
                for _ in targets
            ])
        },
        {
            'name': 'Without MultiNormalizer',
            'normalizer': GroupNormalizer(groups=["space_identifier"])
        }
    ]
    
    for config in test_configs:
        logger.info(f"\nTesting configuration: {config['name']}")
        try:
            # Create dataset
            dataset = TimeSeriesDataSet(
                df_processed,
                time_idx="time_idx",
                target=targets,
                group_ids=["space_identifier"],
                min_encoder_length=6,
                max_encoder_length=12,
                min_prediction_length=1,
                max_prediction_length=6,
                static_categoricals=["space_identifier"],
                time_varying_known_reals=[
                    'hour', 'minute', 'day_of_week', 'is_weekend',
                    'hour_sin', 'hour_cos', 'day_of_week_sin', 'day_of_week_cos'
                ],
                time_varying_unknown_reals=targets,
                target_normalizer=config['normalizer'],
                add_relative_time_idx=True,
                add_target_scales=True,
                add_encoder_length=True,
                allow_missing_timesteps=True,
            )
            
            logger.info(f"  Successfully created dataset, length: {len(dataset)}")
            
            # Try to create a dataloader
            dataloader = dataset.to_dataloader(train=True, batch_size=32, num_workers=0)
            
            # Try to get a batch
            batch = next(iter(dataloader))
            logger.info(f"  Successfully obtained batch, batch size: {len(batch)}")
            
            break  # If successful, exit loop
            
        except Exception as e:
            logger.error(f"  Configuration failed: {e}")
            if "NA" in str(e) or "NaN" in str(e):
                logger.error(f"  Found NaN-related error, details: {str(e)}")
            continue
    
    logger.info("MultiNormalizer testing completed")

if __name__ == "__main__":
    test_multinormalizer()