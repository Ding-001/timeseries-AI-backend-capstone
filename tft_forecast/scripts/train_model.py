#!/usr/bin/env python3
"""
TFT model training script
Integrates all data processing and model training components
"""

import os
import sys
import torch
import pandas as pd
import numpy as np
from datetime import datetime
import logging
from typing import Dict, Any, Tuple

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from data.feature_engineering import AdvancedFeatureEngineer
from models.tft_model import TFTModel
from pytorch_forecasting.data import GroupNormalizer, MultiNormalizer
from pytorch_forecasting.data import TimeSeriesDataSet

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tft_training.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TFTTrainingPipeline:
    """TFT training pipeline"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize training pipeline
        
        Args:
            config: training configuration
        """
        self.config = config or {}
        self.loader = None
        self.preprocessor = None
        self.feature_engineer = None
        self.tft_model = None
        
        # Training results
        self.training_results = {}
        
        logger.info("TFT training pipeline initialized")
    
    def load_and_prepare_data(self, days: int = 90) -> pd.DataFrame:
        """
        Load and prepare data
        
        Args:
            days: number of days to load
            
        Returns:
            pd.DataFrame: prepared data
        """
        logger.info("Starting data loading and preparation...")
        
        # 1. Load data
        self.loader = IAQDataLoader()
        df = self.loader.load_data(days=days)
        logger.info(f"   data loading complete: {df.shape}")
        
        # 2. Data preprocessing
        self.preprocessor = IAQDataPreprocessor()
        df_processed = self.preprocessor.fit_transform(df)
        logger.info(f"   data preprocessing complete: {df_processed.shape}")
        
        # 3. Feature engineering (simplified to avoid over-complexity)
        logger.info("   executing basic feature engineering...")
        
        # Add cyclical features
        df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
        df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
        df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
        df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
        
        # Add small noise to occupancy to solve zero variance issue
        np.random.seed(42)  # ensure reproducibility
        df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
        
        logger.info(f"Data preparation complete: {df_processed.shape}")
        return df_processed
    
    def create_datasets(self, df: pd.DataFrame) -> Tuple[TimeSeriesDataSet, TimeSeriesDataSet]:
        """
        Create training and validation datasets
        
        Args:
            df: prepared data
            
        Returns:
            Tuple[TimeSeriesDataSet, TimeSeriesDataSet]: training and validation datasets
        """
        logger.info("Creating training and validation datasets...")
        
        # Split data by time
        df_sorted = df.sort_values('timeslot')
        train_size = int(len(df_sorted) * 0.8)
        
        train_df = df_sorted.iloc[:train_size].copy()
        val_df = df_sorted.iloc[train_size:].copy()
        
        logger.info(f"   Training set size: {len(train_df)}")
        logger.info(f"   Validation set size: {len(val_df)}")
        
        # Create training dataset
        train_dataset = TimeSeriesDataSet(
            train_df,
            time_idx="time_idx",
            target=['co2', 'temperature', 'humidity', 'occupancy'],
            group_ids=["space_identifier"],
            min_encoder_length=10,
            max_encoder_length=168,  # 7 days history
            min_prediction_length=1,
            max_prediction_length=72,  # 3 days forecast
            static_categoricals=["space_identifier"],
            time_varying_known_reals=['hour', 'minute', 'day_of_week', 'is_weekend', 
                                    'hour_sin', 'hour_cos', 'day_of_week_sin', 'day_of_week_cos'],
            time_varying_unknown_reals=['co2', 'temperature', 'humidity', 'occupancy'],
            target_normalizer=MultiNormalizer([
                GroupNormalizer(groups=["space_identifier"])
                for _ in ['co2', 'temperature', 'humidity', 'occupancy']
            ]),
            add_relative_time_idx=True,
            add_target_scales=True,
            add_encoder_length=True,
            allow_missing_timesteps=True,
        )
        
        # Create validation dataset
        val_dataset = TimeSeriesDataSet.from_dataset(train_dataset, val_df, predict=True, stop_randomization=True)
        
        logger.info("Dataset creation completed")
        logger.info(f"   Training samples: {len(train_dataset)}")
        logger.info(f"   Validation samples: {len(val_dataset)}")
        
        return train_dataset, val_dataset
    
    def train_model(self, train_dataset: TimeSeriesDataSet, val_dataset: TimeSeriesDataSet) -> Dict[str, Any]:
        """
        Train TFT model
        
        Args:
            train_dataset: training dataset
            val_dataset: validation dataset
            
        Returns:
            Dict[str, Any]: training results
        """
        logger.info("Starting model training...")
        
        # Create data loaders
        train_dataloader = train_dataset.to_dataloader(train=True, batch_size=64, num_workers=0)
        val_dataloader = val_dataset.to_dataloader(train=False, batch_size=64, num_workers=0)
        
        # Create TFT model
        from pytorch_forecasting import TemporalFusionTransformer
        from pytorch_forecasting.metrics import QuantileLoss
        
        tft = TemporalFusionTransformer.from_dataset(
            train_dataset,
            learning_rate=0.03,
            hidden_size=32,
            attention_head_size=4,
            dropout=0.1,
            hidden_continuous_size=16,
            output_size=7,  # 7 quantiles
            loss=QuantileLoss(),
            reduce_on_plateau_patience=4,
        )
        
        logger.info(f"   Model parameters: {sum(p.numel() for p in tft.parameters()):,}")
        
        # Setup trainer
        import pytorch_lightning as pl
        
        trainer = pl.Trainer(
            max_epochs=50,
            accelerator="gpu" if torch.cuda.is_available() else "cpu",
            devices=1,
            gradient_clip_val=0.1,
            callbacks=[
                pl.callbacks.EarlyStopping(monitor="val_loss", patience=5, mode="min"),
                pl.callbacks.LearningRateMonitor(logging_interval="step"),
            ],
            logger=False,  # Disable default logger
        )
        
        # Start training
        start_time = datetime.now()
        try:
            trainer.fit(
                tft,
                train_dataloaders=train_dataloader,
                val_dataloaders=val_dataloader,
            )
        except Exception as e:
            logger.error(f"Error during training: {e}")
            import traceback
            traceback.print_exc()
            raise
        end_time = datetime.now()
        
        training_time = (end_time - start_time).total_seconds()
        
        # Collect training results
        results = {
            'training_time_seconds': training_time,
            'final_train_loss': float(trainer.callback_metrics.get('train_loss', 0)),
            'final_val_loss': float(trainer.callback_metrics.get('val_loss', 0)),
            'epochs_trained': trainer.current_epoch,
            'model_parameters': sum(p.numel() for p in tft.parameters()),
            'training_samples': len(train_dataset),
            'validation_samples': len(val_dataset),
            'device': "GPU" if torch.cuda.is_available() else "CPU",
        }
        
        logger.info("Model training completed")
        logger.info(f"   Training time: {training_time:.1f} seconds")
        logger.info(f"   Final validation loss: {results['final_val_loss']:.4f}")
        logger.info(f"   Epochs trained: {results['epochs_trained']}")
        
        # Save model
        model_path = f"tft_model_{datetime.now().strftime('%Y%m%d_%H%M%S')}.ckpt"
        trainer.save_checkpoint(model_path)
        results['model_path'] = model_path
        
        logger.info(f"Model saved: {model_path}")
        
        return results
    
    def run_training(self, days: int = 90) -> Dict[str, Any]:
        """
        Run complete training pipeline
        
        Args:
            days: number of days for training data
            
        Returns:
            Dict[str, Any]: training results
        """
        logger.info("Starting TFT training pipeline...")
        
        try:
            # 1. Data preparation
            df = self.load_and_prepare_data(days)
            
            # 2. Create datasets
            train_dataset, val_dataset = self.create_datasets(df)
            
            # 3. Train model
            results = self.train_model(train_dataset, val_dataset)
            
            # 4. Save results
            self.training_results = results
            
            logger.info("TFT training pipeline completed")
            return results
            
        except Exception as e:
            logger.error(f"Training failed: {e}")
            raise

def main():
    """Main function"""
    print("=" * 50)
    print("TFT Model Training Script")
    print("=" * 50)
    
    # Create training pipeline
    pipeline = TFTTrainingPipeline()
    
    # Run training
    try:
        results = pipeline.run_training(days=90)
        
        print("\nTraining completed!")
        print(f"Training time: {results['training_time_seconds']:.1f} seconds")
        print(f"Final validation loss: {results['final_val_loss']:.4f}")
        print(f"Model parameters: {results['model_parameters']:,}")
        print(f"Model saved to: {results['model_path']}")
        
    except Exception as e:
        print(f"\nTraining failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())