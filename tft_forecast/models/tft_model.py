"""
TFT Model Definition
Temporal Fusion Transformer implementation based on PyTorch Forecasting
Optimized for 30-day IAQ prediction
"""

import torch
import torch.nn as nn
import pytorch_lightning as pl
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet
from pytorch_forecasting.data import GroupNormalizer, MultiNormalizer
from pytorch_forecasting.metrics import QuantileLoss, MAE, SMAPE, MAPE
from pytorch_forecasting.models.temporal_fusion_transformer.tuning import optimize_hyperparameters
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.model_config import MODEL_CONFIG, TRAINING_CONFIG, VALIDATION_CONFIG
from config.data_config import FEATURE_CONFIG

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TFTModel:
    """TFT model wrapper class"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize TFT model
        
        Args:
            config: model config
        """
        self.model_config = config or MODEL_CONFIG
        self.training_config = TRAINING_CONFIG
        self.validation_config = VALIDATION_CONFIG
        self.feature_config = FEATURE_CONFIG
        
        self.model = None
        self.training_dataset = None
        self.validation_dataset = None
        self.trainer = None
        
        logger.info("TFT model initialized")
        logger.info(f"   encoder length: {self.model_config['max_encoder_length']}")
        logger.info(f"   prediction length: {self.model_config['max_prediction_length']}")
        logger.info(f"   target vars: {self.feature_config['target_columns']}")
    
    def create_dataset(self, df: pd.DataFrame, mode: str = 'train') -> TimeSeriesDataSet:
        """
        Create PyTorch Forecasting dataset
        
        Args:
            df: preprocessed dataframe
            mode: dataset mode ('train', 'val', 'test')
            
        Returns:
            TimeSeriesDataSet: dataset object
        """
        logger.info(f"creating {mode} dataset...")
        
        # sort data by time and room
        df = df.sort_values(['space_identifier', 'timeslot']).reset_index(drop=True)
        
        # simplified feature config to get basic stuff working
        static_categoricals = ["space_identifier"]
        
        time_varying_known_categoricals = []
        
        # basic time features
        time_varying_known_reals = [
            col for col in ['hour', 'minute', 'day_of_week', 'is_weekend'] 
            if col in df.columns
        ]
        
        # add cyclical features
        cyclical_features = [col for col in df.columns if 'sin' in col or 'cos' in col]
        time_varying_known_reals.extend(cyclical_features)
        
        # target vars and basic derived features
        time_varying_unknown_reals = [
            col for col in self.feature_config['target_columns'] 
            if col in df.columns
        ]
        
        # add some basic stats features
        basic_derived_features = [
            col for col in df.columns 
            if any(pattern in col for pattern in [
                'rolling_mean', 'diff_1', 'indoor_outdoor_diff'
            ])
        ]
        time_varying_unknown_reals.extend(basic_derived_features)
        
        # dedupe and check features exist
        time_varying_known_reals = list(set([col for col in time_varying_known_reals if col in df.columns]))
        time_varying_unknown_reals = list(set([col for col in time_varying_unknown_reals if col in df.columns]))
        
        # remove duplicates in target vars
        for target in self.feature_config['target_columns']:
            if target in time_varying_known_reals:
                time_varying_known_reals.remove(target)
        
        logger.info(f"   Static categorical features: {len(static_categoricals)}")
        logger.info(f"   Time categorical features: {len(time_varying_known_categoricals)}")
        logger.info(f"   Known continuous features: {len(time_varying_known_reals)}")
        logger.info(f"   Unknown continuous features: {len(time_varying_unknown_reals)}")
        
        # adjust encoder and prediction length based on data size
        max_time_idx = df['time_idx'].max()
        available_length = max_time_idx + 1
        
        # adjust length for testing
        if available_length < 100:
            # very little data, use minimal config
            max_encoder_length = int(max(5, min(10, available_length // 3)))
            max_prediction_length = int(max(2, min(5, available_length // 6)))
            min_encoder_length = int(max(2, min(5, max_encoder_length)))
            logger.info(f"   Insufficient data, using test config:")
            logger.info(f"   Encoder length: {max_encoder_length}")
            logger.info(f"   Prediction length: {max_prediction_length}")
        else:
            # use lengths from config file
            max_encoder_length = self.model_config['max_encoder_length']
            max_prediction_length = self.model_config['max_prediction_length']
            min_encoder_length = self.validation_config['min_encoder_length']
        
        # smart target var handling: check variance and handle low variance vars
        active_targets = []
        zero_variance_targets = []
        
        # Get configuration parameters
        min_variance_threshold = self.model_config.get('min_variance_threshold', 1e-10)
        enable_noise_injection = self.model_config.get('enable_noise_injection', True)
        noise_std = self.model_config.get('noise_std', 0.001)
        zero_variance_allowed = self.model_config.get('zero_variance_targets', ['occupancy'])
        
        for target in self.feature_config['target_columns']:
            if target in df.columns:
                variance = df[target].var()
                unique_values = df[target].nunique()
                
                # if variance too small or only one unique value
                if variance < min_variance_threshold or unique_values == 1:
                    zero_variance_targets.append(target)
                    logger.warning(f"   target var {target} has low variance (var={variance:.2e}, unique={unique_values})")
                    
                    # check if we can add noise to this target var
                    if enable_noise_injection and target in zero_variance_allowed:
                        logger.info(f"   adding small noise to {target} for training compatibility")
                        # add tiny random noise, ensure reproducibility
                        np.random.seed(42)  # set random seed for reproducibility
                        noise = np.random.normal(0, noise_std, len(df))
                        df[target] = df[target] + noise
                        variance = df[target].var()
                        logger.info(f"   {target} variance after noise: {variance:.2e}")
                        active_targets.append(target)
                    else:
                        # for other low variance vars, skip for now
                        logger.warning(f"   skipping target var {target} (low variance and noise not allowed)")
                else:
                    active_targets.append(target)
        
        if not active_targets:
            raise ValueError("No valid target variables (all have too low variance)")
        
        logger.info(f"   active target vars: {active_targets}")
        if zero_variance_targets:
            logger.info(f"   zero variance targets: {zero_variance_targets}")
            logger.info(f"   noise injection policy: enabled={enable_noise_injection}, std={noise_std}")
        
        # create dataset
        dataset = TimeSeriesDataSet(
            df,
            time_idx="time_idx",
            target=active_targets,
            group_ids=["space_identifier"],
            min_encoder_length=min_encoder_length,
            max_encoder_length=max_encoder_length,
            min_prediction_length=1,
            max_prediction_length=max_prediction_length,
            static_categoricals=static_categoricals,
            time_varying_known_categoricals=time_varying_known_categoricals,
            time_varying_known_reals=time_varying_known_reals,
            time_varying_unknown_reals=time_varying_unknown_reals,
            target_normalizer=MultiNormalizer([
                GroupNormalizer(groups=["space_identifier"], transformation="softplus")
                for _ in active_targets
            ]),
            add_relative_time_idx=True,
            add_target_scales=True,
            add_encoder_length=True,
            allow_missing_timesteps=True,
            randomize_length=None,
            predict_mode=True if mode == 'predict' else False
        )
        
        logger.info(f"{mode} dataset created")
        logger.info(f"   dataset length: {len(dataset)}")
        
        return dataset
    
    def create_model(self, training_dataset: TimeSeriesDataSet) -> TemporalFusionTransformer:
        """
        Create TFT model
        
        Args:
            training_dataset: Training dataset
            
        Returns:
            TemporalFusionTransformer: TFT model
        """
        logger.info("Creating TFT model...")
        
        # Model parameters based on existing successful configuration
        model = TemporalFusionTransformer.from_dataset(
            training_dataset,
            # Model architecture
            hidden_size=self.model_config['hidden_size'],
            attention_head_size=self.model_config['attention_head_size'],
            dropout=self.model_config['dropout'],
            hidden_continuous_size=self.model_config['hidden_size'],
            
            # Output configuration
            output_size=len(self.feature_config['target_columns']),
            loss=QuantileLoss(quantiles=[0.02, 0.1, 0.25, 0.5, 0.75, 0.9, 0.98]),
            
            # Optimizer configuration
            learning_rate=self.model_config['learning_rate'],
            weight_decay=self.training_config.get('weight_decay', 0.0),
            optimizer=self.training_config['optimizer'],
            
            # Learning rate scheduler
            reduce_on_plateau_patience=self.training_config['reduce_lr_patience'],
            reduce_on_plateau_reduction=self.training_config.get('reduce_on_plateau_reduction', 2.0),
            reduce_on_plateau_min_lr=self.training_config.get('reduce_on_plateau_min_lr', 1e-05),
            
            # Logging
            log_interval=10,
            log_val_interval=5,
            
            # Other configurations
            share_single_variable_networks=False,
            logging_metrics=nn.ModuleList([SMAPE(), MAE(), MAPE()]),
        )
        
        logger.info("TFT model creation completed")
        logger.info(f"   Model parameter count: {sum(p.numel() for p in model.parameters()):,}")
        
        return model
    
    def setup_trainer(self) -> pl.Trainer:
        """
        Setup trainer
        
        Returns:
            pl.Trainer: PyTorch Lightning trainer
        """
        logger.info("Setting up trainer...")
        
        # Early stopping callback
        early_stop_callback = pl.callbacks.EarlyStopping(
            monitor="val_loss",
            min_delta=1e-4,
            patience=self.training_config['early_stopping_patience'],
            verbose=True,
            mode="min",
        )
        
        # Learning rate monitoring
        lr_monitor = pl.callbacks.LearningRateMonitor(logging_interval="step")
        
        # Model checkpoint
        checkpoint_callback = pl.callbacks.ModelCheckpoint(
            monitor="val_loss",
            mode="min",
            save_top_k=1,
            save_last=True,
            filename="tft-{epoch:02d}-{val_loss:.4f}",
        )
        
        # Create trainer
        trainer = pl.Trainer(
            max_epochs=self.training_config['max_epochs'],
            accelerator="gpu" if torch.cuda.is_available() else "cpu",
            devices=1,
            enable_model_summary=True,
            gradient_clip_val=self.training_config['gradient_clip_val'],
            callbacks=[early_stop_callback, lr_monitor, checkpoint_callback],
            precision=self.training_config['precision'],
            deterministic=True,
            logger=True,
        )
        
        logger.info("Trainer setup completed")
        logger.info(f"   Max epochs: {self.training_config['max_epochs']}")
        logger.info(f"   Device: {'GPU' if torch.cuda.is_available() else 'CPU'}")
        
        return trainer
    
    def split_dataset(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Split dataset
        
        Args:
            df: Complete dataframe
            
        Returns:
            Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]: Training set, validation set, test set
        """
        logger.info("Splitting dataset...")
        
        # Split by time order
        df_sorted = df.sort_values('timeslot')
        
        # Calculate split points
        total_len = len(df_sorted)
        train_len = int(total_len * (1 - self.validation_config['validation_split'] - self.validation_config['test_split']))
        val_len = int(total_len * self.validation_config['validation_split'])
        
        # Split
        train_df = df_sorted.iloc[:train_len].copy()
        val_df = df_sorted.iloc[train_len:train_len + val_len].copy()
        test_df = df_sorted.iloc[train_len + val_len:].copy()
        
        logger.info(f"   Training set: {len(train_df)} records")
        logger.info(f"   Validation set: {len(val_df)} records")
        logger.info(f"   Test set: {len(test_df)} records")
        
        return train_df, val_df, test_df
    
    def train(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Train model
        
        Args:
            df: Training data
            
        Returns:
            Dict[str, Any]: Training results
        """
        logger.info("Starting TFT model training...")
        
        # Split data
        train_df, val_df, test_df = self.split_dataset(df)
        
        # Create datasets
        self.training_dataset = self.create_dataset(train_df, mode='train')
        self.validation_dataset = self.create_dataset(val_df, mode='val')
        
        # Create data loaders
        train_dataloader = self.training_dataset.to_dataloader(
            train=True, 
            batch_size=self.model_config['batch_size'],
            num_workers=self.validation_config['num_workers']
        )
        
        val_dataloader = self.validation_dataset.to_dataloader(
            train=False, 
            batch_size=self.model_config['batch_size'],
            num_workers=self.validation_config['num_workers']
        )
        
        # Create model
        self.model = self.create_model(self.training_dataset)
        
        # Setup trainer
        self.trainer = self.setup_trainer()
        
        # Start training
        logger.info("Starting model training...")
        start_time = datetime.now()
        
        self.trainer.fit(
            self.model,
            train_dataloaders=train_dataloader,
            val_dataloaders=val_dataloader,
        )
        
        end_time = datetime.now()
        training_time = (end_time - start_time).total_seconds()
        
        # Get best model
        best_model_path = self.trainer.checkpoint_callback.best_model_path
        if best_model_path:
            self.model = TemporalFusionTransformer.load_from_checkpoint(best_model_path)
        
        # Collect training results
        training_results = {
            'training_time_seconds': training_time,
            'best_val_loss': float(self.trainer.callback_metrics.get('val_loss', 0)),
            'best_model_path': best_model_path,
            'total_epochs': self.trainer.current_epoch,
            'model_size_mb': self._get_model_size_mb(),
            'training_samples': len(self.training_dataset),
            'validation_samples': len(self.validation_dataset),
        }
        
        logger.info("Model training completed")
        logger.info(f"   Training time: {training_time:.1f} seconds")
        logger.info(f"   Best validation loss: {training_results['best_val_loss']:.4f}")
        logger.info(f"   Training epochs: {training_results['total_epochs']}")
        
        return training_results
    
    def predict(self, df: pd.DataFrame, mode: str = 'prediction') -> Dict[str, Any]:
        """
        Execute prediction
        
        Args:
            df: Prediction data
            mode: Prediction mode ('prediction', 'validation')
            
        Returns:
            Dict[str, Any]: Prediction results
        """
        logger.info(f"Starting {mode} prediction...")
        
        if self.model is None:
            raise ValueError("Model not trained, please call train() method first")
        
        # Create prediction dataset
        predict_dataset = self.create_dataset(df, mode='predict')
        
        # Create data loader
        predict_dataloader = predict_dataset.to_dataloader(
            train=False,
            batch_size=self.model_config['batch_size'],
            num_workers=self.validation_config['num_workers']
        )
        
        # Execute prediction
        predictions = self.model.predict(predict_dataloader, mode="prediction")
        
        # Process prediction results
        prediction_results = self._process_predictions(predictions, df)
        
        logger.info(f"{mode} prediction completed")
        logger.info(f"   Prediction samples: {len(prediction_results['predictions'])}")
        
        return prediction_results
    
    def _process_predictions(self, predictions: torch.Tensor, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Process prediction results
        
        Args:
            predictions: Raw prediction tensor
            df: Input dataframe
            
        Returns:
            Dict[str, Any]: Processed prediction results
        """
        # Convert to numpy array
        pred_array = predictions.cpu().numpy()
        
        # Get prediction dimension information
        batch_size, pred_length, num_targets = pred_array.shape
        
        # Create prediction results dictionary
        results = {
            'predictions': pred_array,
            'prediction_shape': pred_array.shape,
            'target_columns': self.feature_config['target_columns'],
            'prediction_length': pred_length,
            'num_samples': batch_size,
            'timestamp': datetime.now().isoformat()
        }
        
        return results
    
    def _get_model_size_mb(self) -> float:
        """Get model size (MB)"""
        if self.model is None:
            return 0.0
        
        param_size = sum(p.numel() * p.element_size() for p in self.model.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in self.model.buffers())
        size_mb = (param_size + buffer_size) / (1024 * 1024)
        
        return size_mb
    
    def save_model(self, filepath: str) -> Dict[str, Any]:
        """
        Save model
        
        Args:
            filepath: Save path
            
        Returns:
            Dict[str, Any]: Save information
        """
        logger.info(f"Saving model to: {filepath}")
        
        if self.model is None:
            raise ValueError("Model not trained, cannot save")
        
        # Save model
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'model_config': self.model_config,
            'training_config': self.training_config,
            'feature_config': self.feature_config,
            'model_hparams': self.model.hparams,
            'training_dataset': self.training_dataset,
            'validation_dataset': self.validation_dataset,
        }, filepath)
        
        save_info = {
            'filepath': filepath,
            'model_size_mb': self._get_model_size_mb(),
            'save_time': datetime.now().isoformat(),
            'model_type': 'TemporalFusionTransformer',
            'pytorch_version': torch.__version__,
        }
        
        logger.info("Model save completed")
        return save_info
    
    def load_model(self, filepath: str) -> Dict[str, Any]:
        """
        Load model
        
        Args:
            filepath: Model path
            
        Returns:
            Dict[str, Any]: Load information
        """
        logger.info(f"Loading model from: {filepath}")
        
        # Load model
        checkpoint = torch.load(filepath, map_location='cpu')
        
        # Restore configuration
        self.model_config = checkpoint['model_config']
        self.training_config = checkpoint['training_config']
        self.feature_config = checkpoint['feature_config']
        self.training_dataset = checkpoint['training_dataset']
        self.validation_dataset = checkpoint['validation_dataset']
        
        # Create model and load weights
        self.model = self.create_model(self.training_dataset)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        
        load_info = {
            'filepath': filepath,
            'model_size_mb': self._get_model_size_mb(),
            'load_time': datetime.now().isoformat(),
            'model_type': 'TemporalFusionTransformer',
            'pytorch_version': torch.__version__,
        }
        
        logger.info("Model load completed")
        return load_info

def main():
    """Test TFT model"""
    print("=== TFT Model Test ===")
    
    # Import data processing modules
    from data.data_loader import IAQDataLoader
    from data.preprocessor import IAQDataPreprocessor
    from data.feature_engineering import AdvancedFeatureEngineer
    
    # Load and process data
    loader = IAQDataLoader()
    df = loader.load_data(days=90)
    
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    feature_engineer = AdvancedFeatureEngineer()
    df_engineered = feature_engineer.engineer_features(df_processed)
    
    print(f"\nData preparation completed:")
    print(f"   Data shape: {df_engineered.shape}")
    print(f"   Time range: {df_engineered['timeslot'].min()} to {df_engineered['timeslot'].max()}")
    print(f"   Number of rooms: {df_engineered['space_identifier'].nunique()}")
    
    # Create TFT model
    tft_model = TFTModel()
    
    # Test dataset creation
    try:
        dataset = tft_model.create_dataset(df_engineered, mode='train')
        print(f"\nDataset creation successful")
        print(f"   Dataset length: {len(dataset)}")
        print(f"   Encoder length: {dataset.max_encoder_length}")
        print(f"   Prediction length: {dataset.max_prediction_length}")
    except Exception as e:
        print(f"\nDataset creation failed: {e}")
        print("   This might be due to insufficient data or time series too short")
        return
    
    # If data is sufficient, can try training
    if len(dataset) > 10:
        print(f"\nSufficient data, can start training")
        print(f"   Recommend increasing data to at least 1000 samples for better results")
    else:
        print(f"\nInsufficient data, cannot perform effective training")
        print(f"   Current sample count: {len(dataset)}")
        print(f"   Recommended sample count: >1000")

if __name__ == "__main__":
    main()