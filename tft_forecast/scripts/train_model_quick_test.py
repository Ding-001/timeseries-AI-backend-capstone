#!/usr/bin/env python3
"""
Quick test training script
Use small parameter configuration to verify complete process
"""

import os
import sys
import logging
from datetime import datetime

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Apply test configuration
from config.test_config import apply_test_config, get_test_model_config, get_test_training_config, get_test_data_config

# Apply quick test configuration
apply_test_config()

# Now import other modules
from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from models.tft_model import TFTModel
import pandas as pd
import numpy as np
import torch
from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer, QuantileLoss
from pytorch_forecasting.data import MultiNormalizer, GroupNormalizer
import pytorch_lightning as pl
import pickle

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tft_quick_test.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def quick_test_training():
    """Quick test training"""
    logger.info("Starting TFT quick test training")
    
    # Get test configuration
    model_config = get_test_model_config()
    training_config = get_test_training_config()
    data_config = get_test_data_config()
    
    logger.info("📋 Quick test configuration:")
    logger.info(f"   Encoder length: {model_config['max_encoder_length']} hours")
    logger.info(f"   Prediction length: {model_config['max_prediction_length']} hours")
    logger.info(f"   Max epochs: {training_config['max_epochs']}")
    logger.info(f"   Batch size: {model_config['batch_size']}")
    
    try:
        # 1. Data loading and preprocessing
        logger.info("Loading data...")
        loader = IAQDataLoader()
        
        # Use less training data
        df = loader.load_data(days=data_config['train_days'])
        logger.info(f"   Original data: {len(df)} records")
        
        # Data preprocessing
        preprocessor = IAQDataPreprocessor()
        df_processed = preprocessor.fit_transform(df)
        logger.info(f"   After preprocessing: {len(df_processed)} records")
        
        # 2. Feature engineering (simplified version)
        logger.info("Configuration Feature engineering...")
        
        # Add basic periodic features
        df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
        df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
        df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
        df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
        
        # Add small noise to occupancy
        np.random.seed(42)
        df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
        
        logger.info(f"   Feature engineering completed: {df_processed.shape[1]} features")
        
        # 3. Create time series dataset
        logger.info("Creating time series dataset...")
        
        target_columns = data_config['target_columns']
        
        # Create training dataset
        training = TimeSeriesDataSet(
            df_processed,
            time_idx="time_idx",
            target=target_columns,
            group_ids=["space_identifier"],
            min_encoder_length=model_config['max_encoder_length'] // 2,
            max_encoder_length=model_config['max_encoder_length'],
            min_prediction_length=model_config['max_prediction_length'],
            max_prediction_length=model_config['max_prediction_length'],
            static_categoricals=["space_identifier"],
            time_varying_known_reals=[
                "hour_sin", "hour_cos", "day_of_week_sin", "day_of_week_cos"
            ],
            time_varying_unknown_reals=target_columns,
            target_normalizer=MultiNormalizer([
                GroupNormalizer(groups=["space_identifier"]) 
                for _ in target_columns
            ]),
            add_relative_time_idx=True,
            add_target_scales=True,
            add_encoder_length=True,
            allow_missing_timesteps=True,  # Allow missing timesteps
        )
        
        # Create validation dataset
        validation = TimeSeriesDataSet.from_dataset(training, df_processed, predict=True, stop_randomization=True)
        
        logger.info(f"   Training dataset: {len(training)} samples")
        logger.info(f"   Validation dataset: {len(validation)} samples")
        
        # 4. Create data loaders
        train_dataloader = training.to_dataloader(
            train=True, 
            batch_size=model_config['batch_size'], 
            num_workers=0
        )
        val_dataloader = validation.to_dataloader(
            train=False, 
            batch_size=model_config['batch_size'], 
            num_workers=0
        )
        
        logger.info("Data loader creation completed")
        
        # 5. Create and train model
        logger.info("🧠 Creating TFT model...")
        
        tft = TemporalFusionTransformer.from_dataset(
            training,
            learning_rate=model_config['learning_rate'],
            hidden_size=model_config['hidden_size'],
            attention_head_size=model_config['attention_head_size'],
            dropout=model_config['dropout'],
            hidden_continuous_size=model_config['hidden_size'],
            output_size=model_config['output_size'],
            loss=QuantileLoss(),
            log_interval=1,
            reduce_on_plateau_patience=training_config['reduce_lr_patience'],
        )
        
        logger.info(f"   Model parameter count: {sum(p.numel() for p in tft.parameters())}")
        
        # 6. Configure trainer
        logger.info("Configuring trainer...")
        
        trainer = pl.Trainer(
            max_epochs=training_config['max_epochs'],
            gradient_clip_val=training_config['gradient_clip_val'],
            accelerator=training_config['accelerator'],
            precision=training_config['precision'],
            enable_progress_bar=training_config['enable_progress_bar'],
            enable_model_summary=training_config['enable_model_summary'],
            logger=None,  # Completely disable logger
            enable_checkpointing=False,  # Disable automatic checkpointing to avoid conflicts
        )
        
        # 7. Start training
        logger.info("🚀 Starting quick training...")
        start_time = datetime.now()
        
        trainer.fit(
            tft,
            train_dataloaders=train_dataloader,
            val_dataloaders=val_dataloader,
        )
        
        end_time = datetime.now()
        training_duration = end_time - start_time
        
        logger.info(f"Success Quick training completed!")
        logger.info(f"   Training duration: {training_duration}")
        logger.info(f"   Final validation loss: {getattr(trainer, 'callback_metrics', {}).get('val_loss', 'N/A')}")
        
        # 8. Save model and datasets
        logger.info("Save Saving model files...")
        
        # Create checkpoint directory
        os.makedirs('checkpoints', exist_ok=True)
        
        # Save model (manual save since automatic checkpointing is disabled)
        model_path = 'checkpoints/quick_test_model.ckpt'
        torch.save(tft.state_dict(), model_path)
        
        # Save datasets (for prediction)
        with open('checkpoints/quick_test_training_dataset.pkl', 'wb') as f:
            pickle.dump(training, f)
        
        with open('checkpoints/quick_test_validation_dataset.pkl', 'wb') as f:
            pickle.dump(validation, f)
        
        logger.info("Success Model file save completed")
        
        # 9. Generate training report
        quick_test_report = {
            'test_type': 'quick_test',
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'duration_minutes': training_duration.total_seconds() / 60,
            'model_config': model_config,
            'training_config': training_config,
            'data_config': data_config,
            'data_records': len(df_processed),
            'training_samples': len(training),
            'validation_samples': len(validation),
            'model_parameters': sum(p.numel() for p in tft.parameters()),
            'final_val_loss': float(getattr(trainer, 'callback_metrics', {}).get('val_loss', 0)),
            'model_path': model_path,
            'success': True
        }
        
        # Save report
        report_file = f'quick_test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(report_file, 'w') as f:
            import json
            json.dump(quick_test_report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Chart Quick test report saved: {report_file}")
        
        return quick_test_report
        
    except Exception as e:
        logger.error(f"Error Quick test training failed: {e}")
        raise

def main():
    """Main function"""
    try:
        # Run quick test training
        report = quick_test_training()
        
        print("\n" + "="*60)
        print("TFT quick test training completed!")
        print("="*60)
        print(f"Training duration: {report['duration_minutes']:.1f} minutes")
        print(f"Validation loss: {report['final_val_loss']:.6f}")
        print(f"Model parameters: {report['model_parameters']:,}")
        print(f"Data samples: {report['training_samples']} training + {report['validation_samples']} validation")
        print(f"Model file: {report['model_path']}")
        print("\nNext step: Run prediction test to verify end-to-end process")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"\nQuick test failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)