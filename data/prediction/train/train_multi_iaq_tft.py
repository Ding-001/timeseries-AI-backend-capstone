#!/usr/bin/env python3
"""
IAQ multi-dimensional prediction TFT model training script
adapted for multi-target prediction tasks: Temp, CO2, Humidity, Occupancy
"""

from pathlib import Path
from pytorch_lightning.loggers import TensorBoardLogger
from pytorch_lightning.callbacks import ModelCheckpoint, EarlyStopping, LearningRateMonitor
from pytorch_forecasting.metrics import MAE, RMSE, QuantileLoss, SMAPE
from pytorch_forecasting.data import GroupNormalizer, MultiNormalizer
from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer
import argparse
import os
import json
import pandas as pd
import numpy as np
import torch
import pytorch_lightning as pl
import warnings

# suppress sklearn warnings
warnings.filterwarnings("ignore", category=UserWarning, module="sklearn")


def parse_args():
    """parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Train TFT model for IAQ multi-dimensional prediction')
    parser.add_argument('--data_dir', type=str, default='../input_data',
                        help='Directory containing input data files')
    parser.add_argument('--models_dir', type=str, default='models',
                        help='Directory to save model checkpoints')
    parser.add_argument('--logs_dir', type=str, default='logs',
                        help='Directory to save training logs')
    parser.add_argument('--max_epochs', type=int, default=100,
                        help='Maximum number of training epochs')
    parser.add_argument('--batch_size', type=int, default=64,
                        help='Batch size for training')
    parser.add_argument('--learning_rate', type=float, default=3e-4,
                        help='Learning rate')
    parser.add_argument('--hidden_size', type=int, default=64,
                        help='Hidden size for TFT model')
    parser.add_argument('--attention_head_size', type=int, default=4,
                        help='Attention head size')
    parser.add_argument('--dropout', type=float, default=0.1,
                        help='Dropout rate')
    parser.add_argument('--max_encoder_length', type=int, default=168,
                        help='Maximum encoder length (hours)')
    parser.add_argument('--max_prediction_length', type=int, default=24,
                        help='Maximum prediction length (hours)')
    parser.add_argument('--loss_function', type=str, default='QuantileLoss', choices=['QuantileLoss', 'SMAPE', 'MAE'],
                        help='Loss function to use')
    return parser.parse_args()


def load_data_info(data_dir):
    """load data information"""
    info_file = data_dir / "data_info.json"
    if info_file.exists():
        with open(info_file, 'r') as f:
            return json.load(f)
    else:
        # default configuration
        return {
            "target_columns": ["Temp", "CO2", "Humidity", "Occupancy"],
            "time_features": ["hour", "weekday", "is_public_holiday"],
            "categorical_features": ["unsw_term"],
            "static_features": ["SpaceIdentifier"]
        }


def create_datasets(train_df, val_df, data_info, max_encoder_length=168, max_prediction_length=24):
    """create training and validation datasets"""

    target_columns = data_info["target_columns"]
    time_varying_known_reals = data_info["time_features"]
    time_varying_known_categoricals = data_info["categorical_features"]

    print(f"Target variables: {target_columns}")
    print(f"Time-varying real features: {time_varying_known_reals}")
    print(
        f"Time-varying categorical features: {time_varying_known_categoricals}")

    # data cleaning: ensure no infinite values or NaN
    for col in target_columns:
        train_df[col] = train_df[col].replace([np.inf, -np.inf], np.nan)
        val_df[col] = val_df[col].replace([np.inf, -np.inf], np.nan)
        train_df[col] = train_df[col].fillna(train_df[col].median())
        val_df[col] = val_df[col].fillna(val_df[col].median())

    # create multi-target normalizer
    target_normalizer = MultiNormalizer([
        GroupNormalizer(groups=["SpaceIdentifier"])
        for _ in target_columns
    ])

    # create training dataset
    training = TimeSeriesDataSet(
        train_df,
        time_idx="time_idx",
        target=target_columns,  # multi-target
        group_ids=["SpaceIdentifier"],
        min_encoder_length=max_encoder_length // 2,
        max_encoder_length=max_encoder_length,
        min_prediction_length=1,
        max_prediction_length=max_prediction_length,
        time_varying_known_reals=time_varying_known_reals,
        time_varying_unknown_reals=target_columns +
        [f"{col}_mask" for col in target_columns],
        static_categoricals=["SpaceIdentifier"],
        time_varying_known_categoricals=time_varying_known_categoricals,
        add_relative_time_idx=True,
        add_target_scales=True,
        add_encoder_length=True,
        target_normalizer=target_normalizer,
        allow_missing_timesteps=True,
    )

    print(f"Training dataset creation completed")
    print(f"Sample count: {len(training)}")
    print(f"target count: {len(target_columns)}")

    # create validation dataset
    validation = TimeSeriesDataSet.from_dataset(
        training,
        val_df,
        predict=True,
        stop_randomization=True
    )

    print(
        f"validation dataset creation completed, sample count: {len(validation)}")

    return training, validation


def create_model(training_dataset, args):
    """create TFT model"""

    # for multi-target prediction, output_size should be a list of quantile counts for each target
    num_targets = len(training_dataset.target_names)

    model = TemporalFusionTransformer.from_dataset(
        training_dataset,
        learning_rate=args.learning_rate,
        hidden_size=args.hidden_size,
        attention_head_size=args.attention_head_size,
        dropout=args.dropout,
        hidden_continuous_size=args.hidden_size // 2,
        output_size=[7] * num_targets,
        loss=QuantileLoss() if args.loss_function == 'QuantileLoss' else SMAPE(
        ) if args.loss_function == 'SMAPE' else MAE(),
        log_interval=1,
        reduce_on_plateau_patience=4,
        optimizer="AdamW",
    )

    print(f"model creation completed")
    print(f"parameter count: {model.size()/1e3:.1f}k")
    print(f"learning rate: {args.learning_rate}")
    print(f"hidden layer size: {args.hidden_size}")
    print(f"target count: {len(training_dataset.target_names)}")

    return model


def setup_callbacks_and_logger(models_dir, logs_dir, max_epochs):
    """setup callbacks and logger"""

    # model checkpoint callback
    checkpoint_callback = ModelCheckpoint(
        dirpath=models_dir,
        filename="multi-tft-{epoch:02d}-{val_loss:.2f}",
        monitor="val_loss",
        mode="min",
        save_top_k=3,
        save_last=True,
    )

    # early stopping callback
    early_stop_callback = EarlyStopping(
        monitor="val_loss",
        min_delta=1e-4,
        patience=10,
        verbose=True,
        mode="min"
    )

    # learning rate monitor
    lr_monitor = LearningRateMonitor(logging_interval="step")

    # TensorBoard logger
    logger = TensorBoardLogger(
        save_dir=logs_dir,
        name="multi_iaq_tft",
        version=None
    )

    callbacks = [checkpoint_callback, early_stop_callback, lr_monitor]

    return callbacks, logger


def main():
    """main training function"""
    args = parse_args()

    print("=== IAQ multi-dimensional TFT model training started ===")
    print(f"parameter settings:")
    for key, value in vars(args).items():
        print(f"{key}: {value}")

    # set paths
    script_dir = Path(__file__).parent.parent
    data_dir = script_dir / args.data_dir
    models_dir = script_dir / args.models_dir
    logs_dir = script_dir / args.logs_dir

    # create directories
    models_dir.mkdir(exist_ok=True)
    logs_dir.mkdir(exist_ok=True)

    print(f"\npath settings:")
    print(f"data directory: {data_dir}")
    print(f"model directory: {models_dir}")
    print(f"log directory: {logs_dir}")

    # load data
    print(f"\nloading data...")
    train_df = pd.read_csv(data_dir / "train_data.csv")
    val_df = pd.read_csv(data_dir / "val_data.csv")

    # convert timestamp
    train_df['Timeslot'] = pd.to_datetime(train_df['Timeslot'])
    val_df['Timeslot'] = pd.to_datetime(val_df['Timeslot'])

    print(f"training data: {train_df.shape}")
    print(f"validation data: {val_df.shape}")

    # load data information
    data_info = load_data_info(data_dir)
    print(f"\ndata information: {data_info}")

    # create datasets
    print(f"\ncreating datasets...")
    training, validation = create_datasets(
        train_df, val_df, data_info,
        max_encoder_length=args.max_encoder_length,
        max_prediction_length=args.max_prediction_length
    )

    # create data loaders
    print(f"\ncreating data loaders...")
    train_dataloader = training.to_dataloader(
        train=True,
        batch_size=args.batch_size,
        num_workers=0
    )
    val_dataloader = validation.to_dataloader(
        train=False,
        batch_size=args.batch_size,
        num_workers=0
    )

    print(f"training batch count: {len(train_dataloader)}")
    print(f"validation batch count: {len(val_dataloader)}")

    # set random seed
    pl.seed_everything(42)

    # create model
    print(f"\ncreating model...")
    model = create_model(training, args)

    # setup callbacks and logger
    print(f"\nsetting up training configuration...")
    callbacks, logger = setup_callbacks_and_logger(
        models_dir, logs_dir, args.max_epochs)

    # create trainer - use GPU and maximize memory usage
    trainer = pl.Trainer(
        max_epochs=args.max_epochs,
        accelerator="gpu",  # use GPU
        devices=1,
        logger=logger,
        callbacks=callbacks,
        gradient_clip_val=0.1,
        enable_checkpointing=True,
        enable_progress_bar=True,
        enable_model_summary=True,
        num_sanity_val_steps=2,
        precision=32,  # use single precision training to avoid overflow
        log_every_n_steps=1,  # log every step
        val_check_interval=1.0,  # validate every epoch
    )

    print(f"\nstarting training...")
    print(f"Max epochs: {args.max_epochs}")
    print(f"Device: {trainer.accelerator}")
    print(f"Target variables: {data_info['target_columns']}")

    # start training
    try:
        trainer.fit(
            model,
            train_dataloaders=train_dataloader,
            val_dataloaders=val_dataloader
        )

        print(f"\nTraining completed!")

        # save best model
        best_model_path = models_dir / "best_multi.ckpt"
        if trainer.checkpoint_callback.best_model_path:
            import shutil
            shutil.copy2(
                trainer.checkpoint_callback.best_model_path, best_model_path)
            print(f"Best model saved to: {best_model_path}")

        # Save training configuration
        config_info = {
            "args": vars(args),
            "data_info": data_info,
            "model_params": dict(model.hparams),
            "training_results": {
                "best_model_path": str(trainer.checkpoint_callback.best_model_path),
                "best_val_loss": float(trainer.checkpoint_callback.best_model_score),
                "total_epochs": trainer.current_epoch
            }
        }

        with open(models_dir / "multi_training_config.json", "w") as f:
            json.dump(config_info, f, indent=2, default=str)

        print(
            f"training configuration saved to: {models_dir / 'multi_training_config.json'}")

    except Exception as e:
        print(f"error during training: {e}")
        import traceback
        traceback.print_exc()

    print(f"\n=== multi-dimensional training process completed ===")


if __name__ == "__main__":
    main()
