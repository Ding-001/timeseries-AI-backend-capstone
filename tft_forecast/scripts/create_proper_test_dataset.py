#!/usr/bin/env python3
"""
# Create proper test dataset
# Use same data splitting logic as training time to create proper test set
"""

import os
import sys
import pickle
import logging
from datetime import datetime

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
import numpy as np
import pandas as pd
from pytorch_forecasting import TimeSeriesDataSet

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def prepare_data(days: int = 90) -> pd.DataFrame:
    """Prepare data (exactly same logic as training time)"""
    logger.info(f"Preparing data ({days} days)...")
    
    # 1. Data loading
    loader = IAQDataLoader()
    df = loader.load_data(days=days)
    
    logger.info(f"   Original data: {len(df)} records")
    logger.info(f"   Time range: {df['timeslot'].min()} to {df['timeslot'].max()}")
    
    # 2. Data preprocessing
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    logger.info(f"   After preprocessing: {len(df_processed)} records")
    
    # 3. Feature engineering (completely replicate training logic)
    # Add periodic time features
    df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
    df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
    df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
    df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
    
    # Add small noise to occupancy (identical to training)
    np.random.seed(42)  # Fixed seed to ensure consistency
    df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
    
    return df_processed


def split_data(df: pd.DataFrame):
    """Use exactly same data splitting logic as training time"""
    logger.info("Recreating training-time data split...")
    
    # Sort by time
    df_sorted = df.sort_values(['timeslot', 'space_identifier']).reset_index(drop=True)
    total_len = len(df_sorted)
    
    logger.info(f"   Total data amount: {total_len} records")
    
    # Copy training time splitting logic
    min_required_for_7day_pred = 360  # 7.5 days data to support 7-day prediction
    
    # Test set: reserve enough data for 7-day prediction (each room must satisfy)
    test_len = (min_required_for_7day_pred + 200) * 9  # 560 time points per room, about 12 days
    
    # Validation set: reserve enough data for 7-day prediction (each room must satisfy)  
    val_len = (min_required_for_7day_pred + 300) * 9   # 660 time points per room, about 14 days
    
    # Training set: use all remaining data (maximize training data)
    train_len = total_len - val_len - test_len
    
    # Split data
    train_df = df_sorted.iloc[:train_len].copy()
    val_df = df_sorted.iloc[train_len:train_len + val_len].copy()
    test_df = df_sorted.iloc[train_len + val_len:].copy()
    
    logger.info(f"   Training set: {len(train_df)} records ({len(train_df)/total_len*100:.1f}%)")
    logger.info(f"   Validation set: {len(val_df)} records ({len(val_df)/total_len*100:.1f}%)")
    logger.info(f"   Test set: {len(test_df)} records ({len(test_df)/total_len*100:.1f}%)")
    
    # Calculate actual data length per room
    rooms = df_sorted['space_identifier'].nunique()
    test_per_room = len(test_df) // rooms
    
    logger.info(f"   Test data per room: {test_per_room} time points ({test_per_room/48:.1f} days)")
    logger.info(f"   Test time range: {test_df['timeslot'].min()} to {test_df['timeslot'].max()}")
    
    return train_df, val_df, test_df


def create_test_dataset(train_df: pd.DataFrame, test_df: pd.DataFrame):
    """Create proper test dataset"""
    logger.info("Configuration Creating test dataset...")
    
    # Load saved training dataset configuration
    with open("checkpoints/training_dataset.pkl", 'rb') as f:
        train_dataset = pickle.load(f)
    
    logger.info(f"   Using training dataset configuration: encoder_length={train_dataset.max_encoder_length}")
    
    # Create test dataset using same configuration
    test_dataset = TimeSeriesDataSet.from_dataset(
        train_dataset, 
        test_df, 
        predict=True, 
        stop_randomization=True
    )
    
    logger.info(f"   Test dataset creation completed")
    logger.info(f"   Number of test samples: {len(test_dataset)}")
    
    # Check sample count per room
    if hasattr(test_dataset, 'index'):
        room_counts = {}
        for item in test_dataset.index:
            if hasattr(item, '__iter__') and len(item) > 0:
                room_id = item[0] if isinstance(item[0], (int, str)) else str(item[0])
                room_counts[room_id] = room_counts.get(room_id, 0) + 1
        
        logger.info(f"   Sample distribution by room:")
        for room_id, count in room_counts.items():
            logger.info(f"     Room {room_id}: {count} samples")
    
    return test_dataset


def main():
    """Main function"""
    print("Creating proper test dataset...")
    print("=" * 60)
    
    try:
        # 1. Prepare data (use same process as training)
        df = prepare_data(days=90)
        
        # 2. Use training time splitting logic
        train_df, val_df, test_df = split_data(df)
        
        # 3. Create test dataset
        test_dataset = create_test_dataset(train_df, test_df)
        
        # 4. Save the proper test dataset
        test_dataset_path = "checkpoints/test_dataset.pkl"
        with open(test_dataset_path, 'wb') as f:
            pickle.dump(test_dataset, f)
        
        logger.info(f"Test dataset saved: {test_dataset_path}")
        
        # 5. Output summary
        print("\\n" + "=" * 60)
        print("Test dataset creation completed!")
        print("=" * 60)
        print(f"\\nData/Statistics Dataset summary:")
        print(f"   Raw test data: {len(test_df)} records")
        print(f"   Time series samples: {len(test_dataset)} samples")
        print(f"   Time range: {test_df['timeslot'].min()} to {test_df['timeslot'].max()}")
        
        # 6. Recommendations
        if len(test_dataset) > 50:
            print(f"\\n[TIP] Recommendation: Sufficient number of test samples for reliable evaluation")
        else:
            print(f"\\n[WARNING] Note: Small number of test samples, evaluation results may be unstable")
        
        print(f"\\nLoading/File File location: {test_dataset_path}")
        print(f"\\nProcessing Now you can run evaluation using the new test dataset")
        
    except Exception as e:
        logger.error(f"[ERROR] Failed to create test dataset: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())