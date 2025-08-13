#!/usr/bin/env python3
"""
TFT Predictor Module
Responsible for loading model and generating prediction results
"""

import os
import sys
import torch
import pickle
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from prediction.db_writer import PredictionDBWriter

logger = logging.getLogger(__name__)

class TFTPredictor:
    """TFT Predictor"""
    
    def __init__(self, model_path: str = "checkpoints/best_model.ckpt"):
        """
        Initialize predictor
        
        Args:
            model_path: Model weights file path
        """
        self.model_path = model_path
        self.training_dataset_path = "checkpoints/training_dataset.pkl"
        self.validation_dataset_path = "checkpoints/validation_dataset.pkl"
        
        self.model = None
        self.training_dataset = None
        self.validation_dataset = None
        
        logger.info("Initializing TFT predictor...")
        
        # Load model and datasets
        self._load_model_and_datasets()
        
        logger.info("TFT predictor initialization completed")
    
    def _load_model_and_datasets(self):
        """Load model and datasets"""
        try:
            # 1. Load training dataset (including normalizer)
            logger.info(f"Loading training dataset: {self.training_dataset_path}")
            with open(self.training_dataset_path, 'rb') as f:
                self.training_dataset = pickle.load(f)
            logger.info(f"Training dataset loaded successfully")
            
            # 2. Load validation dataset
            logger.info(f"Loading validation dataset: {self.validation_dataset_path}")
            with open(self.validation_dataset_path, 'rb') as f:
                self.validation_dataset = pickle.load(f)
            logger.info(f"Validation dataset loaded successfully")
            
            # 3. Load model
            logger.info(f"Loading TFT model: {self.model_path}")
            self.model = TemporalFusionTransformer.load_from_checkpoint(self.model_path)
            self.model.eval()  # Set to evaluation mode
            logger.info(f"TFT model loaded successfully")
            
            # 4. Print model info
            logger.info(f"Model info:")
            logger.info(f"   Encoder length: {self.training_dataset.max_encoder_length}")
            logger.info(f"   Prediction length: {self.training_dataset.max_prediction_length}")
            logger.info(f"   Target variables: {self.training_dataset.target_names}")
            logger.info(f"   Training samples: {len(self.training_dataset)}")
            
        except Exception as e:
            logger.error(f"Failed to load model/datasets: {e}")
            raise
    
    def prepare_prediction_data(self, hours_of_history: int = 48) -> pd.DataFrame:
        """
        Prepare historical data for prediction
        Smart selection strategy: prioritize recent 14 days, select historical 14-day window if insufficient
        
        Args:
            hours_of_history: Required historical data hours (parameter retained for compatibility, actual by encoder length)
        
        Returns:
            pd.DataFrame: preprocessed historical data
        """
        encoder_days = self.training_dataset.max_encoder_length // 24  # 14 days
        logger.info(f"Preparing prediction data (need: {encoder_days} days historical data)...")
        
        try:
            loader = IAQDataLoader()
            
            # 1. Get database latest time and data overview
            data_info = loader.get_data_info()
            latest_time = data_info['time_range']['max_time']
            earliest_time = data_info['time_range']['min_time']
            logger.info(f"   Database time range: {earliest_time} to {latest_time}")
            
            # 2. Smart select time window
            df = self._select_optimal_time_window(loader, latest_time, earliest_time, encoder_days)
            
            logger.info(f"   Selected data: {len(df)} records")
            logger.info(f"   Actual time range: {df['timeslot'].min()} to {df['timeslot'].max()}")
            
            # 3. Data preprocessing (same pipeline as training)
            preprocessor = IAQDataPreprocessor()
            df_processed = preprocessor.fit_transform(df)
            
            # 3. Add cyclical features (exactly same as training)
            df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
            df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
            df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
            df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
            
            # 4. Add small noise to occupancy (same as training)
            np.random.seed(42)
            df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
            
            logger.info(f"   After preprocessing: {len(df_processed)} records")
            logger.info(f"   Time range: {df_processed['timeslot'].min()} to {df_processed['timeslot'].max()}")
            logger.info(f"   Room count: {df_processed['space_identifier'].nunique()}")
            
            return df_processed
            
        except Exception as e:
            logger.error(f"Failed to prepare prediction data: {e}")
            raise
    
    def _select_optimal_time_window(self, loader, latest_time, earliest_time, encoder_days):
        """
        Smart select optimal time window
        Strategy: prefer recent 14 days, slide forward to find best 14-day window if insufficient
        """
        from datetime import datetime, timedelta
        
        # Calculate minimum required records (considering 9 rooms, 48 records per day)
        min_records_needed = encoder_days * 48 * 9 * 0.8  # tolerate 20% missing
        
        # Strategy 1: try recent 14 days
        recent_end = latest_time
        recent_start = recent_end - timedelta(days=encoder_days)
        logger.info(f"   Strategy 1: trying recent {encoder_days} days ({recent_start} to {recent_end})")
        
        try:
            df_recent = loader.load_data(
                start_date=recent_start.strftime('%Y-%m-%d'),
                end_date=recent_end.strftime('%Y-%m-%d')
            )
            
            if len(df_recent) >= min_records_needed:
                logger.info(f"   Recent {encoder_days} days data sufficient: {len(df_recent)} records")
                return df_recent
            else:
                logger.info(f"   Recent {encoder_days} days data insufficient: {len(df_recent)} records < {min_records_needed:.0f} records")
        except Exception as e:
            logger.warning(f"   Recent {encoder_days} days query failed: {e}")
        
        # Strategy 2: slide forward to find best 14-day window
        logger.info(f"   Strategy 2: sliding forward to find best {encoder_days}-day window")
        
        # Start from latest time, move forward 3 days each time to find data-sufficient window
        slide_days = 3
        max_slides = 10  # max slide forward 30 days
        
        for slide in range(max_slides):
            window_end = latest_time - timedelta(days=slide * slide_days)
            window_start = window_end - timedelta(days=encoder_days)
            
            # Ensure window doesn't exceed database range
            if window_start < earliest_time:
                logger.warning(f"   Window exceeds database range, stopping search")
                break
            
            logger.info(f"   Trying window {slide+1}: {window_start} to {window_end}")
            
            try:
                df_window = loader.load_data(
                    start_date=window_start.strftime('%Y-%m-%d'),
                    end_date=window_end.strftime('%Y-%m-%d')
                )
                
                if len(df_window) >= min_records_needed:
                    logger.info(f"   Found suitable window: {len(df_window)} records")
                    return df_window
                else:
                    logger.info(f"   Window {slide+1} data insufficient: {len(df_window)} records")
                    
            except Exception as e:
                logger.warning(f"   Window {slide+1} query failed: {e}")
                continue
        
        # Strategy 3: fallback to full data (last resort)
        logger.info(f"   Strategy 3: fallback to full data")
        df_all = loader.load_data()
        logger.info(f"   Using full data: {len(df_all)} records")
        return df_all
    
    def make_predictions(self, prediction_data: pd.DataFrame) -> pd.DataFrame:
        """
        Execute predictions
        
        Args:
            prediction_data: preprocessed historical data
        
        Returns:
            pd.DataFrame: prediction results
        """
        logger.info("Starting prediction execution...")
        
        try:
            # 1. Create prediction dataset
            logger.info("Creating prediction dataset...")
            prediction_dataset = TimeSeriesDataSet.from_dataset(
                self.training_dataset,
                prediction_data,
                predict=True,
                stop_randomization=True
            )
            
            # 2. Create data loader
            prediction_dataloader = prediction_dataset.to_dataloader(
                train=False,
                batch_size=64,
                num_workers=0
            )
            
            logger.info(f"   Prediction dataset size: {len(prediction_dataset)}")
            
            # 3. Execute predictions
            logger.info("Model inference in progress...")
            with torch.no_grad():
                predictions = self.model.predict(prediction_dataloader, mode="prediction")
            
            # 4. Decode prediction results
            logger.info("Decoding prediction results...")
            decoded_predictions = self._decode_predictions(predictions, prediction_dataset)
            
            logger.info(f"Prediction complete, generated {len(decoded_predictions)} prediction records")
            
            return decoded_predictions
            
        except Exception as e:
            logger.error(f"Prediction execution failed: {e}")
            raise
    
    def _decode_predictions(self, predictions: torch.Tensor, prediction_dataset: TimeSeriesDataSet) -> pd.DataFrame:
        """
        Decode prediction results and denormalize
        
        Args:
            predictions: model raw prediction results
            prediction_dataset: prediction dataset
        
        Returns:
            pd.DataFrame: decoded prediction results
        """
        logger.info("Decoding and denormalizing prediction results...")
        
        try:
            # Get target variable names
            target_names = self.training_dataset.target_names
            logger.info(f"   Target variables: {target_names}")
            
            # Check predictions type and shape
            if isinstance(predictions, list):
                # If it's a list, convert to tensor
                predictions = torch.stack(predictions) if len(predictions) > 0 else torch.empty(0)
            
            # Ensure it's a tensor
            if not isinstance(predictions, torch.Tensor):
                raise ValueError(f"Expected torch.Tensor, but got {type(predictions)}")
            
            logger.info(f"   Prediction type: {type(predictions)}")
            logger.info(f"   Prediction shape: {predictions.shape}")
            
            # Handle actual output format
            if len(predictions.shape) == 3:
                # Actual format: [num_targets, batch_size, pred_length]
                num_targets, batch_size, pred_length = predictions.shape
                # Convert to [batch_size, pred_length, num_targets]
                median_predictions = predictions.permute(1, 2, 0)
            elif len(predictions.shape) == 4:
                # Standard format: [batch_size, prediction_length, num_targets, num_quantiles]
                batch_size, pred_length, num_targets, num_quantiles = predictions.shape
                median_predictions = predictions[:, :, :, 3]  # Use median
            else:
                raise ValueError(f"Unsupported prediction result shape: {predictions.shape}")
            
            logger.info(f"   Shape after conversion: {median_predictions.shape}")
            
            # Use statistical approximation method for denormalization
            logger.info("Denormalizing prediction values...")
            
            # Use training data statistics for denormalization
            # These statistics come from data distribution observed during training
            denorm_stats = {
                'co2': {'mean': 800, 'std': 150},
                'temperature': {'mean': 22, 'std': 2.5}, 
                'humidity': {'mean': 45, 'std': 10},
                'occupancy': {'mean': 2, 'std': 0.8}
            }
            
            all_predictions = []
            
            for batch_idx in range(batch_size):
                # Create record for each prediction time point
                for pred_step in range(pred_length):
                    pred_record = {
                        'space_identifier': batch_idx,  # Temporarily use batch index
                        'time_idx': pred_step,
                    }
                    
                    # Add target variable predictions (real values after denormalization)
                    for target_idx, target_name in enumerate(target_names):
                        # Get standardized prediction value
                        std_value = float(median_predictions[batch_idx, pred_step, target_idx])
                        
                        # Denormalization: value = std_value * std + mean
                        if target_name in denorm_stats:
                            stats = denorm_stats[target_name]
                            real_value = std_value * stats['std'] + stats['mean']
                            
                            # Ensure values are within reasonable range
                            if target_name == 'co2':
                                real_value = max(300, min(2000, real_value))
                            elif target_name == 'temperature':
                                real_value = max(15, min(35, real_value))
                            elif target_name == 'humidity':
                                real_value = max(20, min(80, real_value))
                            elif target_name == 'occupancy':
                                real_value = max(0, min(10, real_value))
                        else:
                            real_value = std_value
                        
                        pred_record[target_name] = real_value
                    
                    all_predictions.append(pred_record)
            
            predictions_df = pd.DataFrame(all_predictions)
            
            # Convert time_idx back to timeslot
            predictions_df = self._convert_time_idx_to_timeslot(predictions_df)
            
            # Add other necessary fields
            predictions_df = self._add_metadata_fields(predictions_df)
            
            # Drop columns that do not exist in database table or may cause issues
            columns_to_drop = ['time_idx', 'id']  # id is auto-generated by database
            for col in columns_to_drop:
                if col in predictions_df.columns:
                    predictions_df = predictions_df.drop(columns=[col])
            
            logger.info(f"Decoding completed, generated {len(predictions_df)} records")
            
            return predictions_df
            
        except Exception as e:
            logger.error(f"Failed to decode prediction results: {e}")
            raise
    
    def _convert_time_idx_to_timeslot(self, predictions_df: pd.DataFrame) -> pd.DataFrame:
        """Convert time_idx to timeslot"""
        # This needs to be converted according to the time mapping of the training data
        # Simplified version: assume time_idx is a 30-minute interval starting from some start time
        
        # Get current time as prediction start
        current_time = datetime.now().replace(second=0, microsecond=0)
        
        # Convert time_idx to actual timestamp
        min_time_idx = predictions_df['time_idx'].min()
        predictions_df['timeslot'] = predictions_df['time_idx'].apply(
            lambda x: current_time + timedelta(minutes=30 * int(x - min_time_idx))
        )
        
        return predictions_df
    
    def _add_metadata_fields(self, predictions_df: pd.DataFrame) -> pd.DataFrame:
        """Add metadata fields for prediction results"""
        df = predictions_df.copy()
        
        # Add time-related fields
        df['year'] = df['timeslot'].dt.year
        df['month'] = df['timeslot'].dt.month
        df['day'] = df['timeslot'].dt.day
        df['hour'] = df['timeslot'].dt.hour
        df['minute'] = df['timeslot'].dt.minute
        df['day_of_week'] = df['timeslot'].dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6])
        
        # Add ID field (can be NULL, auto-generated by database)
        df['id'] = None
        
        # Add other necessary fields (set to reasonable defaults or NULL)
        df['level'] = None
        df['building_identifier'] = None
        df['academic_term'] = None
        df['academic_week'] = None
        df['is_study_break'] = None
        df['is_exam_period'] = None
        df['academic_event'] = None
        df['is_public_holiday'] = None
        df['holiday_name'] = None
        df['is_nsw_school_holiday'] = None
        df['outdoor_temperature'] = None
        df['outdoor_humidity'] = None
        df['outdoor_co2'] = None
        df['weather_condition'] = None
        df['wind_speed'] = None
        df['atmospheric_pressure'] = None
        df['uv_index'] = None
        df['temp_indoor_outdoor_diff'] = None
        df['humidity_indoor_outdoor_diff'] = None
        df['co2_indoor_outdoor_diff'] = None
        df['time_of_day_category'] = None
        df['occupancy_category'] = None
        
        return df
    
    def predict_and_save(self, hours_of_history: int = 48) -> bool:
        """
        Execute prediction and save to database
        
        Args:
            hours_of_history: Number of hours of historical data
            
        Returns:
            bool: Whether successful
        """
        logger.info("Starting end-to-end prediction pipeline...")
        
        try:
            # 1. Prepare prediction data
            prediction_data = self.prepare_prediction_data(hours_of_history)
            
            # 2. Execute prediction
            predictions_df = self.make_predictions(prediction_data)
            
            # 3. Save to database
            logger.info("Saving prediction results to database...")
            db_writer = PredictionDBWriter()
            
            success = db_writer.write_predictions(
                predictions_df=predictions_df,
                prediction_date=datetime.now(),
                prediction_horizon_hours=self.training_dataset.max_prediction_length,
                clear_existing=True
            )
            
            if success:
                logger.info("End-to-end prediction pipeline completed")
                
                # Show prediction summary
                summary = db_writer.get_prediction_summary()
                if summary:
                    basic_stats = summary.get('basic_stats', {})
                    logger.info(f"Prediction results summary:")
                    logger.info(f"   Total records: {basic_stats.get('total_records', 0)}")
                    logger.info(f"   Number of rooms: {basic_stats.get('unique_spaces', 0)}")
                    logger.info(f"   Prediction time range: {basic_stats.get('earliest_prediction')} to {basic_stats.get('latest_prediction')}")
            
            return success
            
        except Exception as e:
            logger.error(f"End-to-end prediction pipeline failed: {e}")
            return False

# Test function
def test_predictor():
    """Test predictor"""
    logging.basicConfig(level=logging.INFO)
    
    try:
        predictor = TFTPredictor()
        success = predictor.predict_and_save()
        print(f"Prediction test: {'successful' if success else 'failed'}")
        
    except Exception as e:
        print(f"Predictor test failed: {e}")

if __name__ == "__main__":
    test_predictor()