#!/usr/bin/env python3
"""
TFT model training script - Complete solution B
- Use all 9 rooms
- Fill missing time points
- Complete train/validation/test split
"""

import os
import sys
import torch
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from typing import Dict, Any, Tuple
import json
import pickle
import matplotlib.pyplot as plt
import seaborn as sns
try:
    plt.style.use('seaborn-v0_8-darkgrid')
except:
    try:
        plt.style.use('seaborn-darkgrid')
    except:
        plt.style.use('default')

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from pytorch_forecasting.data import GroupNormalizer, MultiNormalizer
from pytorch_forecasting.data import TimeSeriesDataSet
from pytorch_forecasting import TemporalFusionTransformer
from pytorch_forecasting.metrics import QuantileLoss, MAE, RMSE, SMAPE, MAPE
import pytorch_lightning as pl
from sklearn.metrics import mean_absolute_error, mean_squared_error

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tft_training_complete.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def fill_missing_timesteps(df: pd.DataFrame) -> pd.DataFrame:
    """Fill missing time points"""
    logger.info("Filling missing time points...")
    
    # Get global time range
    min_time = df['timeslot'].min()
    max_time = df['timeslot'].max()
    
    # Create complete time series (30min intervals)
    full_time_range = pd.date_range(start=min_time, end=max_time, freq='30T')
    
    # Create complete time series for each room
    complete_data = []
    
    for room in df['space_identifier'].unique():
        logger.info(f"   processing room {room}...")
        
        room_data = df[df['space_identifier'] == room].copy()
        room_data = room_data.sort_values('timeslot')
        
        # Create complete time index
        complete_room_data = pd.DataFrame({
            'timeslot': full_time_range,
            'space_identifier': room,
        })
        
        # Merge existing data
        complete_room_data = complete_room_data.merge(
            room_data, 
            on=['timeslot', 'space_identifier'], 
            how='left'
        )
        
        # Fill missing values
        # 1. Forward fill static features
        static_cols = ['level', 'building_identifier']
        for col in static_cols:
            if col in complete_room_data.columns:
                complete_room_data[col] = complete_room_data[col].fillna(method='ffill').fillna(method='bfill')
        
        # 2. Interpolate numeric features
        numeric_cols = ['co2', 'temperature', 'humidity', 'occupancy']
        for col in numeric_cols:
            if col in complete_room_data.columns:
                # Use linear interpolation
                complete_room_data[col] = complete_room_data[col].interpolate(method='linear')
                # If still missing (boundary values), use forward/backward fill
                complete_room_data[col] = complete_room_data[col].fillna(method='ffill').fillna(method='bfill')
                # Finally fill any remaining NaN with mean
                if complete_room_data[col].isnull().any():
                    room_mean = complete_room_data[col].mean()
                    if pd.isna(room_mean):
                        # If room mean is also NaN (no data for whole room), fill with 0 (reasonable default after normalization)
                        complete_room_data[col] = complete_room_data[col].fillna(0)
                    else:
                        # Use room mean
                        complete_room_data[col] = complete_room_data[col].fillna(room_mean)
        
        # 3. Recalculate time features
        complete_room_data['hour'] = complete_room_data['timeslot'].dt.hour
        complete_room_data['minute'] = complete_room_data['timeslot'].dt.minute
        complete_room_data['day_of_week'] = complete_room_data['timeslot'].dt.dayofweek
        complete_room_data['is_weekend'] = (complete_room_data['timeslot'].dt.dayofweek >= 5).astype(int)
        
        complete_data.append(complete_room_data)
    
    # Merge all room data
    df_complete = pd.concat(complete_data, ignore_index=True)
    
    # Recreate global time_idx
    df_complete = df_complete.sort_values('timeslot').reset_index(drop=True)
    min_time = df_complete['timeslot'].min()
    df_complete['time_idx'] = (
        (df_complete['timeslot'] - min_time).dt.total_seconds() / 1800
    ).astype(int)
    
    logger.info(f"Time point filling complete: {df_complete.shape}")
    logger.info(f"   Time range: {df_complete['timeslot'].min()} to {df_complete['timeslot'].max()}")
    logger.info(f"   Complete time points: {df_complete['time_idx'].nunique()}")
    
    # Check completeness of each room
    for room in df_complete['space_identifier'].unique():
        room_count = len(df_complete[df_complete['space_identifier'] == room])
        logger.info(f"   Room {room}: {room_count} time points")
    
    # Final NaN check and forced cleanup
    numeric_cols = ['co2', 'temperature', 'humidity', 'occupancy']
    total_nan_before = 0
    for col in numeric_cols:
        nan_count = df_complete[col].isnull().sum()
        total_nan_before += nan_count
        if nan_count > 0:
            logger.warning(f"   Found {col} has {nan_count} NaN values, forcing fill with 0")
            df_complete[col] = df_complete[col].fillna(0)
    
    # Verify cleanup results
    total_nan_after = 0
    for col in numeric_cols:
        nan_count = df_complete[col].isnull().sum()
        total_nan_after += nan_count
        if nan_count > 0:
            logger.error(f"   {col} still has {nan_count} NaN values!")
    
    logger.info(f"   NaN cleanup: {total_nan_before} -> {total_nan_after}")
    
    # Check for infinite values
    for col in numeric_cols:
        inf_count = np.isinf(df_complete[col]).sum()
        if inf_count > 0:
            logger.warning(f"   Found {col} has {inf_count} infinite values, replacing with mean")
            mean_val = df_complete[col][np.isfinite(df_complete[col])].mean()
            df_complete[col] = df_complete[col].replace([np.inf, -np.inf], mean_val)
    
    return df_complete

def prepare_data(days: int = 90) -> pd.DataFrame:
    """Prepare data"""
    logger.info("Refresh Starting data loading and preparation...")
    
    # 1. Load raw data
    loader = IAQDataLoader()
    df = loader.load_data(days=days)
    
    # 2. Basic preprocessing
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    # 3. Fill missing time points
    df_complete = fill_missing_timesteps(df_processed)
    
    # 4. Add periodic features
    df_complete['hour_sin'] = np.sin(2 * np.pi * df_complete['hour'] / 24)
    df_complete['hour_cos'] = np.cos(2 * np.pi * df_complete['hour'] / 24)
    df_complete['day_of_week_sin'] = np.sin(2 * np.pi * df_complete['day_of_week'] / 7)
    df_complete['day_of_week_cos'] = np.cos(2 * np.pi * df_complete['day_of_week'] / 7)
    
    # 5. Add small noise to occupancy
    np.random.seed(42)
    df_complete['occupancy'] = df_complete['occupancy'] + np.random.normal(0, 0.001, len(df_complete))
    
    logger.info(f"OK Data preparation complete: {df_complete.shape}")
    return df_complete

def split_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Smart data splitting - maximize data utilization to support 30-day prediction"""
    logger.info("CHART Smart data splitting...")
    
    # Sort by time
    df_sorted = df.sort_values('timeslot')
    total_len = len(df_sorted)
    
    # Calculate minimum requirement for 7-day prediction
    min_required_for_7day_pred = 24 + 336  # min_encoder + max_prediction = 360 time points
    
    logger.info(f"   Total data length: {total_len}")
    logger.info(f"   7-day prediction minimum requirement: {min_required_for_7day_pred} time points")
    
    # Strategy: ensure validation and test sets have enough data for 7-day prediction
    # Reverse calculation: reserve sufficient validation and test sets from the end
    
    # Test set: reserve enough data for 7-day prediction (each room must satisfy)
    test_len = (min_required_for_7day_pred + 200) * 9  # 560 time points per room, about 12 days
    
    # Validation set: reserve enough data for 7-day prediction (each room must satisfy)
    val_len = (min_required_for_7day_pred + 300) * 9   # 660 time points per room, about 14 days
    
    # Training set: use all remaining data (maximize training data)
    train_len = total_len - val_len - test_len
    
    # Ensure training set also has enough data
    if train_len < min_required_for_7day_pred:
        logger.error(f"   Insufficient total data, cannot support 7-day prediction")
        raise ValueError("Insufficient total data, cannot support 7-day prediction")
    
    # Split data
    train_df = df_sorted.iloc[:train_len].copy()
    val_df = df_sorted.iloc[train_len:train_len + val_len].copy()
    test_df = df_sorted.iloc[train_len + val_len:].copy()
    
    logger.info(f"   Training set: {len(train_df)} records ({len(train_df)/total_len*100:.1f}%)")
    logger.info(f"   Validation set: {len(val_df)} records ({len(val_df)/total_len*100:.1f}%)")
    logger.info(f"   Test set: {len(test_df)} records ({len(test_df)/total_len*100:.1f}%)")
    
    # Calculate actual data length per room
    rooms = df_sorted['space_identifier'].nunique()
    train_per_room = len(train_df) // rooms
    val_per_room = len(val_df) // rooms
    test_per_room = len(test_df) // rooms
    
    logger.info(f"   Training data per room: {train_per_room} time points ({train_per_room/48:.1f} days)")
    logger.info(f"   Validation data per room: {val_per_room} time points ({val_per_room/48:.1f} days)")
    logger.info(f"   Test data per room: {test_per_room} time points ({test_per_room/48:.1f} days)")
    
    # Show time ranges
    logger.info(f"   Training time range: {train_df['timeslot'].min()} to {train_df['timeslot'].max()}")
    logger.info(f"   Validation time range: {val_df['timeslot'].min()} to {val_df['timeslot'].max()}")
    logger.info(f"   Test time range: {test_df['timeslot'].min()} to {test_df['timeslot'].max()}")
    
    # Verify if 7-day prediction requirements are met
    if val_per_room >= min_required_for_7day_pred and test_per_room >= min_required_for_7day_pred:
        logger.info("Success Data split meets 7-day prediction requirements")
    else:
        logger.warning("Warning Data split may not meet 7-day prediction requirements")
    
    return train_df, val_df, test_df

def create_datasets(train_df: pd.DataFrame, val_df: pd.DataFrame, test_df: pd.DataFrame) -> Tuple[TimeSeriesDataSet, TimeSeriesDataSet, TimeSeriesDataSet]:
    """Create PyTorch Forecasting datasets"""
    logger.info("Data/Statistics Creating PyTorch Forecasting datasets...")
    
    # Phase 1: 7-day prediction - rapid validation and debugging
    max_encoder_length = 672  # 14-day history (14 days × 48 thirty-minute intervals)
    max_prediction_length = 336  # 7-day prediction (7 days × 48 thirty-minute intervals)
    min_encoder_length = 24  # Minimum 12-hour history (as small as possible, ensuring flexibility)
    
    # Create training dataset
    train_dataset = TimeSeriesDataSet(
        train_df,
        time_idx="time_idx",
        target=['co2', 'temperature', 'humidity', 'occupancy'],
        group_ids=["space_identifier"],
        min_encoder_length=min_encoder_length,
        max_encoder_length=max_encoder_length,
        min_prediction_length=1,
        max_prediction_length=max_prediction_length,
        static_categoricals=["space_identifier"],
        time_varying_known_reals=[
            'hour', 'minute', 'day_of_week', 'is_weekend', 
            'hour_sin', 'hour_cos', 'day_of_week_sin', 'day_of_week_cos'
        ],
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
    
    # Create validation and test datasets
    val_dataset = TimeSeriesDataSet.from_dataset(train_dataset, val_df, predict=True, stop_randomization=True)
    test_dataset = TimeSeriesDataSet.from_dataset(train_dataset, test_df, predict=True, stop_randomization=True)
    
    logger.info(f"Dataset creation completed")
    logger.info(f"Training samples: {len(train_dataset)}")
    logger.info(f"Validation samples: {len(val_dataset)}")
    logger.info(f"Test samples: {len(test_dataset)}")
    
    return train_dataset, val_dataset, test_dataset

def train_model(train_dataset: TimeSeriesDataSet, val_dataset: TimeSeriesDataSet, train_df: pd.DataFrame = None) -> Tuple[TemporalFusionTransformer, Dict[str, Any]]:
    """Train TFT model"""
    logger.info("Starting model training...")
    
    # Clean old checkpoints and logs (ensure fresh training each time)
    import shutil
    if os.path.exists("checkpoints"):
        logger.info("Configuration Cleaning old checkpoints...")
        shutil.rmtree("checkpoints")
    if os.path.exists("logs"):
        logger.info("Configuration Cleaning old training logs...")
        shutil.rmtree("logs")
    os.makedirs("checkpoints", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    
    # Create data loaders - 7days predictioncan use larger batch_size
    train_dataloader = train_dataset.to_dataloader(train=True, batch_size=128, num_workers=0)
    val_dataloader = val_dataset.to_dataloader(train=False, batch_size=128, num_workers=0)
    
    # Create model
    tft = TemporalFusionTransformer.from_dataset(
        train_dataset,
        learning_rate=0.03,
        hidden_size=64,  # Increase model complexity
        attention_head_size=8,  # Increase attention head count
        dropout=0.1,
        hidden_continuous_size=32,  # Increase continuous variable processing capacity
        output_size=[7] * len(['co2', 'temperature', 'humidity', 'occupancy']),  # 7 quantiles for each target
        loss=QuantileLoss(),
        logging_metrics=[MAE(), RMSE(), SMAPE(), MAPE()],
        reduce_on_plateau_patience=4,
    )
    
    logger.info(f"Model parameter count: {sum(p.numel() for p in tft.parameters()):,}")
    
    # Create trainer
    trainer = pl.Trainer(
        max_epochs=50,
        accelerator="auto",
        devices="auto",
        gradient_clip_val=0.1,
        callbacks=[
            pl.callbacks.EarlyStopping(monitor="val_loss", patience=10, mode="min"),
            pl.callbacks.ModelCheckpoint(
                monitor="val_loss", 
                save_top_k=1,  # Only save best model
                mode="min",
                dirpath="checkpoints",  # Fixed directory
                filename="best_model",  # Fixed filename, will auto-overwrite
                save_last=False,  # Do not save last
                every_n_epochs=1,
                verbose=True
            ),
        ],
        logger=pl.loggers.CSVLogger(save_dir="logs", name="tft_training"),
        enable_progress_bar=True,
    )
    
    # Training
    start_time = datetime.now()
    trainer.fit(tft, train_dataloader, val_dataloader)
    end_time = datetime.now()
    
    training_time = (end_time - start_time).total_seconds()
    
    # Load best model
    best_model = TemporalFusionTransformer.load_from_checkpoint(trainer.checkpoint_callback.best_model_path)
    
    # Model is automatically saved in checkpoints directory
    logger.info("Model saved location: checkpoints/best_model.ckpt")
    logger.info("Training log location: logs/tft_training/version_0/metrics.csv")
    
    # Save datasets (containing all encoder and normalizer information)
    logger.info("Saving dataset files...")
    with open("checkpoints/training_dataset.pkl", 'wb') as f:
        pickle.dump(train_dataset, f)
    logger.info("Training dataset saved: checkpoints/training_dataset.pkl")
    
    with open("checkpoints/validation_dataset.pkl", 'wb') as f:
        pickle.dump(val_dataset, f)
    logger.info("Validation dataset saved: checkpoints/validation_dataset.pkl")
    
    # save simple training information
    training_info = {
        'training_date': datetime.now().isoformat(),
        'training_epochs': trainer.current_epoch,
        'best_val_loss': float(trainer.callback_metrics.get('val_loss', 0)),
        'training_time_seconds': training_time,
        'prediction_length': '7 days',
        'encoder_length': '14 days'
    }
    
    with open("checkpoints/training_info.json", 'w') as f:
        json.dump(training_info, f, indent=2)
    
    results = {
        'training_time_seconds': training_time,
        'best_val_loss': float(trainer.callback_metrics.get('val_loss', 0)),
        'epochs_trained': trainer.current_epoch,
        'model_parameters': sum(p.numel() for p in tft.parameters()),
        'model_path': trainer.checkpoint_callback.best_model_path,
        'best_model_path': trainer.checkpoint_callback.best_model_path,
        'training_samples': len(train_dataset),
        'validation_samples': len(val_dataset),
    }
    
    logger.info("Model training completed")
    logger.info(f"Training time: {training_time:.1f} seconds")
    logger.info(f"Best validation loss: {results['best_val_loss']:.4f}")
    logger.info(f"Training epochs: {results['epochs_trained']}")
    logger.info(f"Best model: {results['best_model_path']}")
    
    return best_model, results

def generate_training_report(training_results: Dict[str, Any], evaluation_results: Dict[str, Any]) -> None:
    """generate training report (including charts and metrics)"""
    logger.info("Generating training report...")
    
    # create report directory
    report_dir = f"training_reports/{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    os.makedirs(report_dir, exist_ok=True)
    
    # 1. read training logs
    metrics_df = pd.read_csv("logs/tft_training/version_0/metrics.csv")
    
    # 2. generate training charts
    plt.figure(figsize=(12, 8))
    
    # 2.1 loss curve
    plt.subplot(2, 2, 1)
    if 'train_loss' in metrics_df.columns:
        plt.plot(metrics_df['epoch'], metrics_df['train_loss'], 'b-', label='Training loss', linewidth=2)
    if 'val_loss' in metrics_df.columns:
        plt.plot(metrics_df['epoch'], metrics_df['val_loss'], 'r-', label='Validation loss', linewidth=2)
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.title('Training and validation loss curve')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 2.2 MAE curve
    plt.subplot(2, 2, 2)
    mae_cols = [col for col in metrics_df.columns if 'MAE' in col and 'step' not in col]
    for col in mae_cols:
        if col in metrics_df.columns:
            plt.plot(metrics_df['epoch'], metrics_df[col], label=col, linewidth=2)
    plt.xlabel('Epoch')
    plt.ylabel('MAE')
    plt.title('MAE curve')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 2.3 learning rate curve (if available)
    plt.subplot(2, 2, 3)
    lr_cols = [col for col in metrics_df.columns if 'lr' in col.lower()]
    if lr_cols:
        for col in lr_cols:
            plt.plot(metrics_df['epoch'], metrics_df[col], label='Learning Rate', linewidth=2)
        plt.xlabel('Epoch')
        plt.ylabel('Learning Rate')
        plt.title('Learning rate curve')
        plt.yscale('log')
    else:
        plt.text(0.5, 0.5, 'No learning rate data', ha='center', va='center')
    plt.grid(True, alpha=0.3)
    
    # 2.4 Training time
    plt.subplot(2, 2, 4)
    epochs = list(range(len(metrics_df)))
    epoch_times = [training_results['training_time_seconds'] / len(metrics_df)] * len(metrics_df)
    plt.bar(epochs, epoch_times, alpha=0.7)
    plt.xlabel('Epoch')
    plt.ylabel('Time (seconds)')
    plt.title(f'Average training time per epoch: {epoch_times[0]:.1f} seconds')
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f"{report_dir}/training_curves.png", dpi=300, bbox_inches='tight')
    plt.close()
    
    # 3. generate evaluation metrics bar chart
    plt.figure(figsize=(12, 6))
    
    # 3.1 MAE for each target variable
    plt.subplot(1, 3, 1)
    targets = ['co2', 'temperature', 'humidity', 'occupancy']
    mae_values = []
    for target in targets:
        if f'{target}_mae' in evaluation_results:
            mae_values.append(evaluation_results[f'{target}_mae'])
        else:
            mae_values.append(0)
    plt.bar(targets, mae_values, color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'])
    plt.xlabel('Target variables')
    plt.ylabel('MAE')
    plt.title('MAE for each target variable')
    plt.xticks(rotation=45)
    
    # 3.2 RMSE for each target variable
    plt.subplot(1, 3, 2)
    rmse_values = []
    for target in targets:
        if f'{target}_rmse' in evaluation_results:
            rmse_values.append(evaluation_results[f'{target}_rmse'])
        else:
            rmse_values.append(0)
    plt.bar(targets, rmse_values, color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'])
    plt.xlabel('Target variables')
    plt.ylabel('RMSE')
    plt.title('RMSE for each target variable')
    plt.xticks(rotation=45)
    
    # 3.3 MAPE for each target variable
    plt.subplot(1, 3, 3)
    mape_values = []
    for target in targets:
        if f'{target}_mape' in evaluation_results:
            mape_values.append(evaluation_results[f'{target}_mape'])
        else:
            mape_values.append(0)
    plt.bar(targets, mape_values, color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'])
    plt.xlabel('Target variables')
    plt.ylabel('MAPE (%)')
    plt.title('MAPE for each target variable')
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    plt.savefig(f"{report_dir}/evaluation_metrics.png", dpi=300, bbox_inches='tight')
    plt.close()
    
    # 4. generate text report
    with open(f"{report_dir}/training_report.txt", 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("TFT model training report\n")
        f.write("=" * 60 + "\n\n")
        
        f.write(f"Generated time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("## Training information\n")
        f.write("-" * 40 + "\n")
        f.write(f"Training time: {training_results['training_time_seconds']:.1f} seconds\n")
        f.write(f"Training epochs: {training_results['epochs_trained']}\n")
        f.write(f"Best validation loss: {training_results['best_val_loss']:.4f}\n")
        f.write(f"Model parameter count: {training_results.get('model_parameters', 'N/A'):,}\n")
        f.write(f"Training samples: {training_results.get('training_samples', 'N/A')}\n")
        f.write(f"Validation samples: {training_results.get('validation_samples', 'N/A')}\n\n")
        
        f.write("## Test set evaluation results\n")
        f.write("-" * 40 + "\n")
        f.write(f"Overall MAE: {evaluation_results.get('overall_mae', 0):.4f}\n")
        f.write(f"Overall RMSE: {evaluation_results.get('overall_rmse', 0):.4f}\n")
        f.write(f"Overall MAPE: {evaluation_results.get('overall_mape', 0):.2f}%\n\n")
        
        f.write("## Performance of each target variable\n")
        f.write("-" * 40 + "\n")
        for target in targets:
            f.write(f"\n{target.upper()}:\n")
            f.write(f"  MAE: {evaluation_results.get(f'{target}_mae', 0):.4f}\n")
            f.write(f"  RMSE: {evaluation_results.get(f'{target}_rmse', 0):.4f}\n")
            f.write(f"  MAPE: {evaluation_results.get(f'{target}_mape', 0):.2f}%\n")
        
        f.write("\n## File locations\n")
        f.write("-" * 40 + "\n")
        f.write(f"Model file: checkpoints/best_model.ckpt\n")
        f.write(f"Training logs: logs/tft_training/version_0/metrics.csv\n")
        f.write(f"Training curves: {report_dir}/training_curves.png\n")
        f.write(f"Evaluation metrics: {report_dir}/evaluation_metrics.png\n")
        f.write(f"Report: {report_dir}/training_report.txt\n")
    
    # 5. save JSON format results
    all_results = {
        'training_results': training_results,
        'evaluation_results': evaluation_results,
        'report_generated': datetime.now().isoformat(),
        'report_location': report_dir
    }
    
    with open(f"{report_dir}/results.json", 'w') as f:
        json.dump(all_results, f, indent=2)
    
    logger.info(f"Training report generated: {report_dir}/")
    logger.info(f"   - Training curves: training_curves.png")
    logger.info(f"   - Evaluation metrics: evaluation_metrics.png")
    logger.info(f"   - Text report: training_report.txt")
    logger.info(f"   - JSON results: results.json")

def evaluate_model(model: TemporalFusionTransformer, test_dataset: TimeSeriesDataSet) -> Dict[str, Any]:
    """evaluate model on test set (using the same logic as the temporary test script)"""
    logger.info("Evaluating test set...")
    
    # create test data loader
    test_dataloader = test_dataset.to_dataloader(train=False, batch_size=64, num_workers=0)
    
    # use model's predict method 
    predictions = model.predict(test_dataloader, mode="prediction")
    
    # collect actual values - now we know y[0] is list format
    actuals = []
    for x, y in test_dataloader:
        # y[0] is a list containing 4 target variable tensors
        # need to convert list to correct tensor format: [num_targets, batch_size, pred_length]
        y_targets = torch.stack(y[0])  # convert list to tensor
        actuals.append(y_targets)
    
    # concatenate all batches: [num_targets, total_batch_size, pred_length]
    y_true_tensor = torch.cat(actuals, dim=1)  # concatenate on batch dimension
    
    # convert to numpy and adjust dimension order to: [batch_size, pred_length, num_targets]
    y_true = y_true_tensor.permute(1, 2, 0).cpu().numpy()
    
    # process predictions 
    if isinstance(predictions, list):
        predictions = torch.stack(predictions) if len(predictions) > 0 else torch.empty(0)
    
    if not isinstance(predictions, torch.Tensor):
        raise ValueError(f"Expected torch.Tensor, but got {type(predictions)}")
    
    logger.info(f"Prediction shape: {predictions.shape}")
    logger.info(f"Actual value shape: {y_true.shape}") 
    
    # process predictions - adjust logic based on actual shape
    if len(predictions.shape) == 3:

        if predictions.shape[0] == 4:  # num_targets = 4
            # convert to [batch_size, pred_length, num_targets]
            y_pred = predictions.permute(1, 2, 0).cpu().numpy()
        else:
            # other cases
            y_pred = predictions.cpu().numpy()
    elif len(predictions.shape) == 4:
        # format: [batch_size, prediction_length, num_targets, num_quantiles]
        # take median (index 3)
        y_pred = predictions[:, :, :, 3].cpu().numpy()  
    else:
        raise ValueError(f"Unsupported prediction shape: {predictions.shape}")
    
    logger.info(f"Processed prediction shape: {y_pred.shape}")
    logger.info(f"Processed actual value shape: {y_true.shape}")
    
    # ensure dimension matching
    if y_true.shape != y_pred.shape:
        logger.error(f"Shape mismatch: actual value {y_true.shape} vs prediction {y_pred.shape}")
        # try to rearrange dimensions
        if y_true.shape[0] == y_pred.shape[0] and y_true.shape[1] == y_pred.shape[1]:
            # only last dimension is different, possibly targets dimension
            min_targets = min(y_true.shape[2], y_pred.shape[2])
            y_true = y_true[:, :, :min_targets]
            y_pred = y_pred[:, :, :min_targets]
            logger.info(f"Adjusted shape: actual value {y_true.shape}, prediction {y_pred.shape}")
        else:
            raise ValueError(f"Cannot handle shape mismatch: actual value {y_true.shape} vs prediction {y_pred.shape}")
    
    # Calculate overall metrics
    mae_scores = []
    rmse_scores = []
    mape_scores = []
    
    target_names = ['co2', 'temperature', 'humidity', 'occupancy']
    evaluation_results = {}
    
    # ensure not exceeding actual target number
    actual_num_targets = min(len(target_names), y_true.shape[2])
    
    for i in range(actual_num_targets):
        target = target_names[i]
        true_values = y_true[:, :, i].flatten()
        pred_values = y_pred[:, :, i].flatten()
        
        logger.info(f"Processing target {target}: actual values {len(true_values)}, prediction values {len(pred_values)}")
        
        # remove NaN values
        valid_mask = ~(np.isnan(true_values) | np.isnan(pred_values))
        true_values = true_values[valid_mask]
        pred_values = pred_values[valid_mask]
        
        if len(true_values) > 0:
            mae = mean_absolute_error(true_values, pred_values)
            rmse = np.sqrt(mean_squared_error(true_values, pred_values))
            mape = np.mean(np.abs((true_values - pred_values) / (true_values + 1e-8))) * 100
            
            evaluation_results[f'{target}_mae'] = float(mae)
            evaluation_results[f'{target}_rmse'] = float(rmse)
            evaluation_results[f'{target}_mape'] = float(mape)
            
            mae_scores.append(mae)
            rmse_scores.append(rmse)
            mape_scores.append(mape)
            
            logger.info(f"   {target.upper()}:")
            logger.info(f"     MAE: {mae:.4f}")
            logger.info(f"     RMSE: {rmse:.4f}")
            logger.info(f"     MAPE: {mape:.2f}%")
        else:
            logger.warning(f"No valid data points for {target}")
    
    # Overall metrics
    if mae_scores:
        evaluation_results['overall_mae'] = float(np.mean(mae_scores))
        evaluation_results['overall_rmse'] = float(np.mean(rmse_scores))
        evaluation_results['overall_mape'] = float(np.mean(mape_scores))
        
        logger.info("Overall test set performance:")
        logger.info(f"Average MAE: {evaluation_results['overall_mae']:.4f}")
        logger.info(f"Average RMSE: {evaluation_results['overall_rmse']:.4f}")
        logger.info(f"Average MAPE: {evaluation_results['overall_mape']:.2f}%")
    else:
        logger.error("Cannot calculate any evaluation metrics")
        evaluation_results['overall_mae'] = float('nan')
        evaluation_results['overall_rmse'] = float('nan')
        evaluation_results['overall_mape'] = float('nan')
    
    return evaluation_results

def generate_training_report(training_results: Dict[str, Any], evaluation_results: Dict[str, Any]) -> str:
    """
    generate training report (including charts and metrics)
    
    Args:
        training_results: Training results dictionary
        evaluation_results: Evaluation results dictionary
        
    Returns:
        str: report directory path
    """
    logger.info("Generating training report...")
    
    # create report directory
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_dir = f"training_reports/{timestamp}"
    os.makedirs(report_dir, exist_ok=True)
    
    try:
        import matplotlib.pyplot as plt
        try:
            plt.style.use('seaborn-v0_8')
        except:
            try:
                plt.style.use('seaborn')
            except:
                plt.style.use('default')
        
        # 1. Training curves
        if 'train_losses' in training_results and 'val_losses' in training_results:
            fig, axes = plt.subplots(2, 2, figsize=(15, 10))
            fig.suptitle('Training process monitoring', fontsize=16, y=0.98)
            
            # Training loss
            axes[0, 0].plot(training_results['train_losses'], label='Training loss', color='blue')
            axes[0, 0].plot(training_results['val_losses'], label='Validation loss', color='orange')
            axes[0, 0].set_title('Loss curve')
            axes[0, 0].set_xlabel('Epochs')
            axes[0, 0].set_ylabel('Loss')
            axes[0, 0].legend()
            axes[0, 0].grid(True, alpha=0.3)
            
            # MAE curve
            if 'train_mae' in training_results and 'val_mae' in training_results:
                axes[0, 1].plot(training_results['train_mae'], label='Training MAE', color='green')
                axes[0, 1].plot(training_results['val_mae'], label='Validation MAE', color='red')
                axes[0, 1].set_title('MAE curve')
                axes[0, 1].set_xlabel('Epochs')
                axes[0, 1].set_ylabel('MAE')
                axes[0, 1].legend()
                axes[0, 1].grid(True, alpha=0.3)
            
            # Learning rate curve
            if 'learning_rates' in training_results:
                axes[1, 0].plot(training_results['learning_rates'], label='Learning rate', color='purple')
                axes[1, 0].set_title('Learning rate change')
                axes[1, 0].set_xlabel('Epochs')
                axes[1, 0].set_ylabel('Learning rate')
                axes[1, 0].set_yscale('log')
                axes[1, 0].legend()
                axes[1, 0].grid(True, alpha=0.3)
            
            # Training time per epoch
            if 'epoch_times' in training_results:
                axes[1, 1].bar(range(len(training_results['epoch_times'])), 
                              training_results['epoch_times'], color='brown', alpha=0.7)
                axes[1, 1].set_title('Training time per epoch')
                axes[1, 1].set_xlabel('Epochs')
                axes[1, 1].set_ylabel('Time (seconds)')
                axes[1, 1].grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(f"{report_dir}/training_curves.png", dpi=300, bbox_inches='tight')
            plt.close()
            
        # 2. Evaluation metrics bar chart
        targets = ['co2', 'temperature', 'humidity', 'occupancy']
        metrics = ['mae', 'rmse', 'mape']
        
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        fig.suptitle('Test set performance metrics', fontsize=16)
        
        for i, metric in enumerate(metrics):
            metric_values = []
            target_names = []
            
            for target in targets:
                key = f'{target}_{metric}'
                if key in evaluation_results:
                    metric_values.append(evaluation_results[key])
                    target_names.append(target.upper())
            
            if metric_values:
                bars = axes[i].bar(target_names, metric_values, alpha=0.7, 
                                 color=['skyblue', 'lightcoral', 'lightgreen', 'plum'])
                axes[i].set_title(f'{metric.upper()} metrics')
                axes[i].set_ylabel(metric.upper())
                axes[i].grid(True, alpha=0.3)
                
                # add value labels
                for bar, value in zip(bars, metric_values):
                    height = bar.get_height()
                    axes[i].text(bar.get_x() + bar.get_width()/2., height,
                               f'{value:.3f}', ha='center', va='bottom')
        
        plt.tight_layout()
        plt.savefig(f"{report_dir}/evaluation_metrics.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Charts saved to: {report_dir}/")
        
    except ImportError:
        logger.warning("Matplotlib not installed, skipping chart generation")
    except Exception as e:
        logger.error(f"Chart generation failed: {e}")
    
    # 3. generate text report
    report_file = f"{report_dir}/training_report.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("TFT model training report\n")
        f.write("=" * 50 + "\n\n")
        
        f.write(f"Report generation time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("Training configuration:\n")
        f.write("-" * 30 + "\n")
        f.write(f"Training time: {training_results.get('training_time_seconds', 'N/A'):.1f} seconds\n")
        f.write(f"Training epochs: {training_results.get('epochs_trained', 'N/A')}\n")
        f.write(f"Model parameters: {training_results.get('model_parameters', 'N/A'):,}\n")
        f.write(f"Best validation loss: {training_results.get('best_val_loss', 'N/A'):.4f}\n")
        f.write(f"Final training loss: {training_results.get('final_train_loss', 'N/A'):.4f}\n")
        f.write(f"Best model path: {training_results.get('best_model_path', 'N/A')}\n\n")
        
        f.write("Test set evaluation results:\n")
        f.write("-" * 30 + "\n")
        f.write(f"Overall average MAE: {evaluation_results.get('overall_mae', 'N/A'):.4f}\n")
        f.write(f"Overall average RMSE: {evaluation_results.get('overall_rmse', 'N/A'):.4f}\n")
        f.write(f"Overall average MAPE: {evaluation_results.get('overall_mape', 'N/A'):.2f}%\n\n")
        
        f.write("Detailed metrics for each target variable:\n")
        f.write("-" * 30 + "\n")
        targets = ['co2', 'temperature', 'humidity', 'occupancy']
        for target in targets:
            f.write(f"{target.upper()}:\n")
            f.write(f"  MAE: {evaluation_results.get(f'{target}_mae', 'N/A'):.4f}\n")
            f.write(f"  RMSE: {evaluation_results.get(f'{target}_rmse', 'N/A'):.4f}\n")
            f.write(f"  MAPE: {evaluation_results.get(f'{target}_mape', 'N/A'):.2f}%\n")
        
        f.write("\nModel performance analysis:\n")
        f.write("-" * 30 + "\n")
        if evaluation_results.get('overall_mape', 0) < 10:
            f.write("Model performance excellent (MAPE < 10%)\n")
        elif evaluation_results.get('overall_mape', 0) < 20:
            f.write("Model performance good (MAPE < 20%)\n")
        else:
            f.write("Model performance needs improvement (MAPE >= 20%)\n")
        
        if training_results.get('epochs_trained', 0) < 10:
            f.write("Training epochs less, may need more training\n")
        
        f.write("\nSuggestions:\n")
        f.write("-" * 30 + "\n")
        f.write("1. Monitor overfitting: check if validation loss is decreasing\n")
        f.write("2. Adjust hyperparameters: learning rate, batch size, network structure\n")
        f.write("3. Increase data: more historical data may improve performance\n")
        f.write("4. Feature engineering: consider adding more relevant features\n")
    
    # 4. save JSON format results
    json_file = f"{report_dir}/results.json"
    combined_results = {
        'training_results': training_results,
        'evaluation_results': evaluation_results,
        'report_timestamp': datetime.now().isoformat()
    }
    
    import json
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(combined_results, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Training report generated: {report_dir}/")
    logger.info(f"Text report: {report_file}")
    logger.info(f"JSON results: {json_file}")
    
    return report_dir

def main():
    """Main function"""
    print("=" * 60)
    print("TFT Model Training Script - Complete Solution B")
    print("=" * 60)
    
    try:
        # 1. prepare data
        df = prepare_data(days=90)
        
        # 2. split data
        train_df, val_df, test_df = split_data(df)
        
        # 3. create datasets
        train_dataset, val_dataset, test_dataset = create_datasets(train_df, val_df, test_df)
        
        # 4. train model
        model, training_results = train_model(train_dataset, val_dataset, train_df)
        
        # 5. test set evaluation
        evaluation_results = evaluate_model(model, test_dataset)
        
        # 6. generate training report
        report_dir = generate_training_report(training_results, evaluation_results)
        
        # 7. output complete results
        print("\n" + "=" * 60)
        print("Training and evaluation completed successfully!")
        print("=" * 60)
        
        print(f"\nTraining Information:")
        print(f"   Training time: {training_results['training_time_seconds']:.1f} seconds")
        print(f"   Best validation loss: {training_results['best_val_loss']:.4f}")
        print(f"   Epochs trained: {training_results['epochs_trained']}")
        print(f"   Model parameters: {training_results['model_parameters']:,}")
        
        print(f"\nTest Set Performance:")
        print(f"   Average MAE: {evaluation_results['overall_mae']:.4f}")
        print(f"   Average RMSE: {evaluation_results['overall_rmse']:.4f}")
        print(f"   Average MAPE: {evaluation_results['overall_mape']:.2f}%")
        
        print(f"\nModel Files:")
        print(f"   Best model: {training_results['best_model_path']}")
        print(f"   Final model: {training_results['model_path']}")
        
        print(f"\nTraining Report:")
        print(f"   Report directory: {report_dir}")
        print(f"   Chart file: {report_dir}/training_curves.png")
        print(f"   Evaluation chart: {report_dir}/evaluation_metrics.png")
        print(f"   Text report: {report_dir}/training_report.txt")
        print(f"   JSON results: {report_dir}/results.json")
        
        return 0
        
    except Exception as e:
        print(f"\nTraining failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())