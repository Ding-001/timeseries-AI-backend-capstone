#!/usr/bin/env python3
"""
IAQ多维度预测TFT模型训练脚本
适配多目标预测任务：Temp, CO2, Humidity, Occupancy
"""

import argparse
import os
import json
import pandas as pd
import numpy as np
import torch
import pytorch_lightning as pl
import warnings

# 抑制sklearn警告
warnings.filterwarnings("ignore", category=UserWarning, module="sklearn")
from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer
from pytorch_forecasting.data import GroupNormalizer, MultiNormalizer
from pytorch_forecasting.metrics import MAE, RMSE, QuantileLoss, SMAPE
from pytorch_lightning.callbacks import ModelCheckpoint, EarlyStopping, LearningRateMonitor
from pytorch_lightning.loggers import TensorBoardLogger
from pathlib import Path

def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='Train TFT model for IAQ multi-dimensional prediction')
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
    """加载数据信息"""
    info_file = data_dir / "data_info.json"
    if info_file.exists():
        with open(info_file, 'r') as f:
            return json.load(f)
    else:
        # 默认配置
        return {
            "target_columns": ["Temp", "CO2", "Humidity", "Occupancy"],
            "time_features": ["hour", "weekday", "is_public_holiday"],
            "categorical_features": ["unsw_term"],
            "static_features": ["SpaceIdentifier"]
        }

def create_datasets(train_df, val_df, data_info, max_encoder_length=168, max_prediction_length=24):
    """创建训练和验证数据集"""
    
    target_columns = data_info["target_columns"]
    time_varying_known_reals = data_info["time_features"]
    time_varying_known_categoricals = data_info["categorical_features"]
    
    print(f"Target variables: {target_columns}")
    print(f"Time-varying real features: {time_varying_known_reals}")
    print(f"Time-varying categorical features: {time_varying_known_categoricals}")
    
    # 数据清理：确保没有无限值或NaN
    for col in target_columns:
        train_df[col] = train_df[col].replace([np.inf, -np.inf], np.nan)
        val_df[col] = val_df[col].replace([np.inf, -np.inf], np.nan)
        train_df[col] = train_df[col].fillna(train_df[col].median())
        val_df[col] = val_df[col].fillna(val_df[col].median())
    
    # 创建多目标标准化器
    target_normalizer = MultiNormalizer([
        GroupNormalizer(groups=["SpaceIdentifier"]) 
        for _ in target_columns
    ])
    
    # 创建训练数据集
    training = TimeSeriesDataSet(
        train_df,
        time_idx="time_idx",
        target=target_columns,  # 多目标
        group_ids=["SpaceIdentifier"],
        min_encoder_length=max_encoder_length // 2,
        max_encoder_length=max_encoder_length,
        min_prediction_length=1,
        max_prediction_length=max_prediction_length,
        time_varying_known_reals=time_varying_known_reals,
        time_varying_unknown_reals=target_columns + [f"{col}_mask" for col in target_columns],
        static_categoricals=["SpaceIdentifier"],
        time_varying_known_categoricals=time_varying_known_categoricals,
        add_relative_time_idx=True,
        add_target_scales=True,
        add_encoder_length=True,
        target_normalizer=target_normalizer,
        allow_missing_timesteps=True,
    )
    
    print(f"Training dataset creation completed")
    print(f"  Sample count: {len(training)}")
    print(f"  目标数量: {len(target_columns)}")
    
    # 创建验证数据集
    validation = TimeSeriesDataSet.from_dataset(
        training, 
        val_df, 
        predict=True, 
        stop_randomization=True
    )
    
    print(f"验证数据集创建完成，样本数: {len(validation)}")
    
    return training, validation

def create_model(training_dataset, args):
    """创建TFT模型"""
    
    # 对于多目标预测，output_size应该是每个目标的分位数数量列表
    num_targets = len(training_dataset.target_names)
    
    model = TemporalFusionTransformer.from_dataset(
        training_dataset,
        learning_rate=args.learning_rate,
        hidden_size=args.hidden_size,
        attention_head_size=args.attention_head_size,
        dropout=args.dropout,
        hidden_continuous_size=args.hidden_size // 2,
        output_size=[7] * num_targets,  # 每个目标7个分位数输出
        loss=QuantileLoss() if args.loss_function == 'QuantileLoss' else SMAPE() if args.loss_function == 'SMAPE' else MAE(),
        log_interval=1,  # 每个batch都记录
        reduce_on_plateau_patience=4,
        optimizer="AdamW",
    )
    
    print(f"模型创建完成")
    print(f"  参数数量: {model.size()/1e3:.1f}k")
    print(f"  学习率: {args.learning_rate}")
    print(f"  隐藏层大小: {args.hidden_size}")
    print(f"  目标数量: {len(training_dataset.target_names)}")
    
    return model

def setup_callbacks_and_logger(models_dir, logs_dir, max_epochs):
    """设置回调函数和日志记录器"""
    
    # 模型检查点回调
    checkpoint_callback = ModelCheckpoint(
        dirpath=models_dir,
        filename="multi-tft-{epoch:02d}-{val_loss:.2f}",
        monitor="val_loss",
        mode="min",
        save_top_k=3,
        save_last=True,
    )
    
    # 早停回调
    early_stop_callback = EarlyStopping(
        monitor="val_loss",
        min_delta=1e-4,
        patience=10,
        verbose=True,
        mode="min"
    )
    
    # 学习率监控
    lr_monitor = LearningRateMonitor(logging_interval="step")
    
    # TensorBoard日志记录器
    logger = TensorBoardLogger(
        save_dir=logs_dir,
        name="multi_iaq_tft",
        version=None
    )
    
    callbacks = [checkpoint_callback, early_stop_callback, lr_monitor]
    
    return callbacks, logger

def main():
    """主训练函数"""
    args = parse_args()
    
    print("=== IAQ多维度TFT模型训练开始 ===")
    print(f"参数设置:")
    for key, value in vars(args).items():
        print(f"  {key}: {value}")
    
    # 设置路径
    script_dir = Path(__file__).parent.parent
    data_dir = script_dir / args.data_dir
    models_dir = script_dir / args.models_dir
    logs_dir = script_dir / args.logs_dir
    
    # 创建目录
    models_dir.mkdir(exist_ok=True)
    logs_dir.mkdir(exist_ok=True)
    
    print(f"\n路径设置:")
    print(f"  数据目录: {data_dir}")
    print(f"  模型目录: {models_dir}")
    print(f"  日志目录: {logs_dir}")
    
    # 加载数据
    print(f"\n加载数据...")
    train_df = pd.read_csv(data_dir / "train_data.csv")
    val_df = pd.read_csv(data_dir / "val_data.csv")
    
    # 转换时间戳
    train_df['Timeslot'] = pd.to_datetime(train_df['Timeslot'])
    val_df['Timeslot'] = pd.to_datetime(val_df['Timeslot'])
    
    print(f"训练数据: {train_df.shape}")
    print(f"验证数据: {val_df.shape}")
    
    # 加载数据信息
    data_info = load_data_info(data_dir)
    print(f"\n数据信息: {data_info}")
    
    # 创建数据集
    print(f"\n创建数据集...")
    training, validation = create_datasets(
        train_df, val_df, data_info,
        max_encoder_length=args.max_encoder_length,
        max_prediction_length=args.max_prediction_length
    )
    
    # 创建数据加载器
    print(f"\n创建数据加载器...")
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
    
    print(f"训练批次数: {len(train_dataloader)}")
    print(f"验证批次数: {len(val_dataloader)}")
    
    # 设置随机种子
    pl.seed_everything(42)
    
    # 创建模型
    print(f"\n创建模型...")
    model = create_model(training, args)
    
    # 设置回调和日志
    print(f"\n设置训练配置...")
    callbacks, logger = setup_callbacks_and_logger(models_dir, logs_dir, args.max_epochs)
    
    # 创建训练器 - 使用GPU训练并充分利用显存
    trainer = pl.Trainer(
        max_epochs=args.max_epochs,
        accelerator="gpu",  # 使用GPU
        devices=1,  # 使用1个GPU
        logger=logger,
        callbacks=callbacks,
        gradient_clip_val=0.1,
        enable_checkpointing=True,
        enable_progress_bar=True,
        enable_model_summary=True,
        num_sanity_val_steps=2,
        precision=32,  # 使用单精度训练避免溢出
        log_every_n_steps=1,  # 每步都记录日志
        val_check_interval=1.0,  # 每个epoch验证一次
    )
    
    print(f"\nStarting training...")
    print(f"Max epochs: {args.max_epochs}")
    print(f"Device: {trainer.accelerator}")
    print(f"Target variables: {data_info['target_columns']}")
    
    # Start training
    try:
        trainer.fit(
            model,
            train_dataloaders=train_dataloader,
            val_dataloaders=val_dataloader
        )
        
        print(f"\nTraining completed!")
        
        # Save best model
        best_model_path = models_dir / "best_multi.ckpt"
        if trainer.checkpoint_callback.best_model_path:
            import shutil
            shutil.copy2(trainer.checkpoint_callback.best_model_path, best_model_path)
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
        
        print(f"训练配置已保存到: {models_dir / 'multi_training_config.json'}")
        
    except Exception as e:
        print(f"训练过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
        
    print(f"\n=== 多维度训练流程结束 ===")

if __name__ == "__main__":
    main()