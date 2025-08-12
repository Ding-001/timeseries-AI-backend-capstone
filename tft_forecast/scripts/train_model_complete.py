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
    logger.info(f"   完整时间点数: {df_complete['time_idx'].nunique()}")
    
    # 检查每个房间的完整性
    for room in df_complete['space_identifier'].unique():
        room_count = len(df_complete[df_complete['space_identifier'] == room])
        logger.info(f"   房间 {room}: {room_count} 个时间点")
    
    # 最终NaN检查和强制清理
    numeric_cols = ['co2', 'temperature', 'humidity', 'occupancy']
    total_nan_before = 0
    for col in numeric_cols:
        nan_count = df_complete[col].isnull().sum()
        total_nan_before += nan_count
        if nan_count > 0:
            logger.warning(f"   发现 {col} 有 {nan_count} 个NaN值，强制用0填充")
            df_complete[col] = df_complete[col].fillna(0)
    
    # 验证清理结果
    total_nan_after = 0
    for col in numeric_cols:
        nan_count = df_complete[col].isnull().sum()
        total_nan_after += nan_count
        if nan_count > 0:
            logger.error(f"   {col} 仍有 {nan_count} 个NaN值！")
    
    logger.info(f"   NaN清理: {total_nan_before} -> {total_nan_after}")
    
    # 检查无穷大值
    for col in numeric_cols:
        inf_count = np.isinf(df_complete[col]).sum()
        if inf_count > 0:
            logger.warning(f"   发现 {col} 有 {inf_count} 个无穷大值，用均值替换")
            mean_val = df_complete[col][np.isfinite(df_complete[col])].mean()
            df_complete[col] = df_complete[col].replace([np.inf, -np.inf], mean_val)
    
    return df_complete

def prepare_data(days: int = 90) -> pd.DataFrame:
    """准备数据"""
    logger.info("🔄 开始数据加载和准备...")
    
    # 1. 加载原始数据
    loader = IAQDataLoader()
    df = loader.load_data(days=days)
    
    # 2. 基础预处理
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    # 3. 填补缺失时间点
    df_complete = fill_missing_timesteps(df_processed)
    
    # 4. 添加周期性特征
    df_complete['hour_sin'] = np.sin(2 * np.pi * df_complete['hour'] / 24)
    df_complete['hour_cos'] = np.cos(2 * np.pi * df_complete['hour'] / 24)
    df_complete['day_of_week_sin'] = np.sin(2 * np.pi * df_complete['day_of_week'] / 7)
    df_complete['day_of_week_cos'] = np.cos(2 * np.pi * df_complete['day_of_week'] / 7)
    
    # 5. 为occupancy添加微小噪声
    np.random.seed(42)
    df_complete['occupancy'] = df_complete['occupancy'] + np.random.normal(0, 0.001, len(df_complete))
    
    logger.info(f"✅ 数据准备完成: {df_complete.shape}")
    return df_complete

def split_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """智能数据划分 - 最大化利用数据支持30天预测"""
    logger.info("📊 智能划分数据集...")
    
    # 按时间排序
    df_sorted = df.sort_values('timeslot')
    total_len = len(df_sorted)
    
    # 计算7天预测的最小需求
    min_required_for_7day_pred = 24 + 336  # min_encoder + max_prediction = 360个时间点
    
    logger.info(f"   总数据长度: {total_len}")
    logger.info(f"   7天预测最小需求: {min_required_for_7day_pred} 个时间点")
    
    # 策略：确保验证集和测试集都有足够数据做7天预测
    # 倒推：从末尾预留足够的验证集和测试集
    
    # 测试集：预留足够做7天预测的数据（每个房间都要满足）
    test_len = (min_required_for_7day_pred + 200) * 9  # 每个房间560个时间点，约12天
    
    # 验证集：预留足够做7天预测的数据（每个房间都要满足）  
    val_len = (min_required_for_7day_pred + 300) * 9   # 每个房间660个时间点，约14天
    
    # 训练集：使用剩余的所有数据（最大化训练数据）
    train_len = total_len - val_len - test_len
    
    # 确保训练集也有足够数据
    if train_len < min_required_for_7day_pred:
        logger.error(f"   数据总量不足，无法支持7天预测")
        raise ValueError("数据总量不足，无法支持7天预测")
    
    # 划分数据
    train_df = df_sorted.iloc[:train_len].copy()
    val_df = df_sorted.iloc[train_len:train_len + val_len].copy()
    test_df = df_sorted.iloc[train_len + val_len:].copy()
    
    logger.info(f"   训练集: {len(train_df)} 条记录 ({len(train_df)/total_len*100:.1f}%)")
    logger.info(f"   验证集: {len(val_df)} 条记录 ({len(val_df)/total_len*100:.1f}%)")
    logger.info(f"   测试集: {len(test_df)} 条记录 ({len(test_df)/total_len*100:.1f}%)")
    
    # 计算每个房间的实际数据长度
    rooms = df_sorted['space_identifier'].nunique()
    train_per_room = len(train_df) // rooms
    val_per_room = len(val_df) // rooms
    test_per_room = len(test_df) // rooms
    
    logger.info(f"   每个房间训练数据: {train_per_room} 个时间点 ({train_per_room/48:.1f}天)")
    logger.info(f"   每个房间验证数据: {val_per_room} 个时间点 ({val_per_room/48:.1f}天)")
    logger.info(f"   每个房间测试数据: {test_per_room} 个时间点 ({test_per_room/48:.1f}天)")
    
    # 显示时间范围
    logger.info(f"   训练时间范围: {train_df['timeslot'].min()} 到 {train_df['timeslot'].max()}")
    logger.info(f"   验证时间范围: {val_df['timeslot'].min()} 到 {val_df['timeslot'].max()}")
    logger.info(f"   测试时间范围: {test_df['timeslot'].min()} 到 {test_df['timeslot'].max()}")
    
    # 验证是否满足7天预测要求
    if val_per_room >= min_required_for_7day_pred and test_per_room >= min_required_for_7day_pred:
        logger.info("✅ 数据划分满足7天预测要求")
    else:
        logger.warning("⚠️ 数据划分可能不满足7天预测要求")
    
    return train_df, val_df, test_df

def create_datasets(train_df: pd.DataFrame, val_df: pd.DataFrame, test_df: pd.DataFrame) -> Tuple[TimeSeriesDataSet, TimeSeriesDataSet, TimeSeriesDataSet]:
    """创建PyTorch Forecasting数据集"""
    logger.info("📋 创建PyTorch Forecasting数据集...")
    
    # 阶段1：7天预测 - 快速验证和调试
    max_encoder_length = 672  # 14天历史 (14天 × 48个30分钟间隔)
    max_prediction_length = 336  # 7天预测 (7天 × 48个30分钟间隔)
    min_encoder_length = 24  # 最小12小时历史（尽可能小，保证灵活性）
    
    # 创建训练数据集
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
    
    # 创建验证和测试数据集
    val_dataset = TimeSeriesDataSet.from_dataset(train_dataset, val_df, predict=True, stop_randomization=True)
    test_dataset = TimeSeriesDataSet.from_dataset(train_dataset, test_df, predict=True, stop_randomization=True)
    
    logger.info(f"✅ 数据集创建完成")
    logger.info(f"   训练样本数: {len(train_dataset)}")
    logger.info(f"   验证样本数: {len(val_dataset)}")
    logger.info(f"   测试样本数: {len(test_dataset)}")
    
    return train_dataset, val_dataset, test_dataset

def train_model(train_dataset: TimeSeriesDataSet, val_dataset: TimeSeriesDataSet, train_df: pd.DataFrame = None) -> Tuple[TemporalFusionTransformer, Dict[str, Any]]:
    """训练TFT模型"""
    logger.info("🚀 开始模型训练...")
    
    # 清理旧的checkpoint和日志（确保每次都是全新训练）
    import shutil
    if os.path.exists("checkpoints"):
        logger.info("🧹 清理旧的checkpoint...")
        shutil.rmtree("checkpoints")
    if os.path.exists("logs"):
        logger.info("🧹 清理旧的训练日志...")
        shutil.rmtree("logs")
    os.makedirs("checkpoints", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    
    # 创建数据加载器 - 7天预测可以用更大的batch_size
    train_dataloader = train_dataset.to_dataloader(train=True, batch_size=128, num_workers=0)
    val_dataloader = val_dataset.to_dataloader(train=False, batch_size=128, num_workers=0)
    
    # 创建模型
    tft = TemporalFusionTransformer.from_dataset(
        train_dataset,
        learning_rate=0.03,
        hidden_size=64,  # 增加模型复杂度
        attention_head_size=8,  # 增加注意力头数
        dropout=0.1,
        hidden_continuous_size=32,  # 增加连续变量处理能力
        output_size=[7] * len(['co2', 'temperature', 'humidity', 'occupancy']),  # 每个目标7个分位数
        loss=QuantileLoss(),
        logging_metrics=[MAE(), RMSE(), SMAPE(), MAPE()],
        reduce_on_plateau_patience=4,
    )
    
    logger.info(f"   模型参数数量: {sum(p.numel() for p in tft.parameters()):,}")
    
    # 创建训练器
    trainer = pl.Trainer(
        max_epochs=50,
        accelerator="auto",
        devices="auto",
        gradient_clip_val=0.1,
        callbacks=[
            pl.callbacks.EarlyStopping(monitor="val_loss", patience=10, mode="min"),
            pl.callbacks.ModelCheckpoint(
                monitor="val_loss", 
                save_top_k=1,  # 只保存最好的模型
                mode="min",
                dirpath="checkpoints",  # 固定目录
                filename="best_model",  # 固定文件名，会自动覆盖
                save_last=False,  # 不保存最后一个
                every_n_epochs=1,
                verbose=True
            ),
        ],
        logger=pl.loggers.CSVLogger(save_dir="logs", name="tft_training"),
        enable_progress_bar=True,
    )
    
    # 训练
    start_time = datetime.now()
    trainer.fit(tft, train_dataloader, val_dataloader)
    end_time = datetime.now()
    
    training_time = (end_time - start_time).total_seconds()
    
    # 加载最佳模型
    best_model = TemporalFusionTransformer.load_from_checkpoint(trainer.checkpoint_callback.best_model_path)
    
    # 模型已经自动保存在checkpoints目录
    logger.info("📁 模型保存位置: checkpoints/best_model.ckpt")
    logger.info("📊 训练日志位置: logs/tft_training/version_0/metrics.csv")
    
    # 保存数据集（包含所有encoder和normalizer信息）
    logger.info("💾 保存数据集文件...")
    with open("checkpoints/training_dataset.pkl", 'wb') as f:
        pickle.dump(train_dataset, f)
    logger.info("✅ 训练数据集已保存: checkpoints/training_dataset.pkl")
    
    with open("checkpoints/validation_dataset.pkl", 'wb') as f:
        pickle.dump(val_dataset, f)
    logger.info("✅ 验证数据集已保存: checkpoints/validation_dataset.pkl")
    
    # 保存简单的训练信息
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
    
    logger.info("✅ 模型训练完成")
    logger.info(f"   训练时间: {training_time:.1f} 秒")
    logger.info(f"   最佳验证损失: {results['best_val_loss']:.4f}")
    logger.info(f"   训练轮数: {results['epochs_trained']}")
    logger.info(f"   最佳模型: {results['best_model_path']}")
    
    return best_model, results

def generate_training_report(training_results: Dict[str, Any], evaluation_results: Dict[str, Any]) -> None:
    """生成训练报告（包含图表和指标）"""
    logger.info("📊 生成训练报告...")
    
    # 创建报告目录
    report_dir = f"training_reports/{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    os.makedirs(report_dir, exist_ok=True)
    
    # 1. 读取训练日志
    metrics_df = pd.read_csv("logs/tft_training/version_0/metrics.csv")
    
    # 2. 生成训练曲线图
    plt.figure(figsize=(12, 8))
    
    # 2.1 损失曲线
    plt.subplot(2, 2, 1)
    if 'train_loss' in metrics_df.columns:
        plt.plot(metrics_df['epoch'], metrics_df['train_loss'], 'b-', label='训练损失', linewidth=2)
    if 'val_loss' in metrics_df.columns:
        plt.plot(metrics_df['epoch'], metrics_df['val_loss'], 'r-', label='验证损失', linewidth=2)
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.title('训练和验证损失曲线')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 2.2 MAE曲线
    plt.subplot(2, 2, 2)
    mae_cols = [col for col in metrics_df.columns if 'MAE' in col and 'step' not in col]
    for col in mae_cols:
        if col in metrics_df.columns:
            plt.plot(metrics_df['epoch'], metrics_df[col], label=col, linewidth=2)
    plt.xlabel('Epoch')
    plt.ylabel('MAE')
    plt.title('平均绝对误差(MAE)曲线')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 2.3 学习率曲线（如果有）
    plt.subplot(2, 2, 3)
    lr_cols = [col for col in metrics_df.columns if 'lr' in col.lower()]
    if lr_cols:
        for col in lr_cols:
            plt.plot(metrics_df['epoch'], metrics_df[col], label='学习率', linewidth=2)
        plt.xlabel('Epoch')
        plt.ylabel('Learning Rate')
        plt.title('学习率变化曲线')
        plt.yscale('log')
    else:
        plt.text(0.5, 0.5, '无学习率数据', ha='center', va='center')
    plt.grid(True, alpha=0.3)
    
    # 2.4 训练时间
    plt.subplot(2, 2, 4)
    epochs = list(range(len(metrics_df)))
    epoch_times = [training_results['training_time_seconds'] / len(metrics_df)] * len(metrics_df)
    plt.bar(epochs, epoch_times, alpha=0.7)
    plt.xlabel('Epoch')
    plt.ylabel('时间 (秒)')
    plt.title(f'平均每Epoch训练时间: {epoch_times[0]:.1f}秒')
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f"{report_dir}/training_curves.png", dpi=300, bbox_inches='tight')
    plt.close()
    
    # 3. 生成评估指标柱状图
    plt.figure(figsize=(12, 6))
    
    # 3.1 各目标变量的MAE
    plt.subplot(1, 3, 1)
    targets = ['co2', 'temperature', 'humidity', 'occupancy']
    mae_values = []
    for target in targets:
        if f'{target}_mae' in evaluation_results:
            mae_values.append(evaluation_results[f'{target}_mae'])
        else:
            mae_values.append(0)
    plt.bar(targets, mae_values, color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'])
    plt.xlabel('目标变量')
    plt.ylabel('MAE')
    plt.title('各目标变量的平均绝对误差')
    plt.xticks(rotation=45)
    
    # 3.2 各目标变量的RMSE
    plt.subplot(1, 3, 2)
    rmse_values = []
    for target in targets:
        if f'{target}_rmse' in evaluation_results:
            rmse_values.append(evaluation_results[f'{target}_rmse'])
        else:
            rmse_values.append(0)
    plt.bar(targets, rmse_values, color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'])
    plt.xlabel('目标变量')
    plt.ylabel('RMSE')
    plt.title('各目标变量的均方根误差')
    plt.xticks(rotation=45)
    
    # 3.3 各目标变量的MAPE
    plt.subplot(1, 3, 3)
    mape_values = []
    for target in targets:
        if f'{target}_mape' in evaluation_results:
            mape_values.append(evaluation_results[f'{target}_mape'])
        else:
            mape_values.append(0)
    plt.bar(targets, mape_values, color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728'])
    plt.xlabel('目标变量')
    plt.ylabel('MAPE (%)')
    plt.title('各目标变量的平均绝对百分比误差')
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    plt.savefig(f"{report_dir}/evaluation_metrics.png", dpi=300, bbox_inches='tight')
    plt.close()
    
    # 4. 生成文本报告
    with open(f"{report_dir}/training_report.txt", 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("TFT模型训练报告\n")
        f.write("=" * 60 + "\n\n")
        
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("## 训练信息\n")
        f.write("-" * 40 + "\n")
        f.write(f"训练时间: {training_results['training_time_seconds']:.1f} 秒\n")
        f.write(f"训练轮数: {training_results['epochs_trained']}\n")
        f.write(f"最佳验证损失: {training_results['best_val_loss']:.4f}\n")
        f.write(f"模型参数数量: {training_results.get('model_parameters', 'N/A'):,}\n")
        f.write(f"训练样本数: {training_results.get('training_samples', 'N/A')}\n")
        f.write(f"验证样本数: {training_results.get('validation_samples', 'N/A')}\n\n")
        
        f.write("## 测试集评估结果\n")
        f.write("-" * 40 + "\n")
        f.write(f"整体MAE: {evaluation_results.get('overall_mae', 0):.4f}\n")
        f.write(f"整体RMSE: {evaluation_results.get('overall_rmse', 0):.4f}\n")
        f.write(f"整体MAPE: {evaluation_results.get('overall_mape', 0):.2f}%\n\n")
        
        f.write("## 各目标变量性能\n")
        f.write("-" * 40 + "\n")
        for target in targets:
            f.write(f"\n{target.upper()}:\n")
            f.write(f"  MAE: {evaluation_results.get(f'{target}_mae', 0):.4f}\n")
            f.write(f"  RMSE: {evaluation_results.get(f'{target}_rmse', 0):.4f}\n")
            f.write(f"  MAPE: {evaluation_results.get(f'{target}_mape', 0):.2f}%\n")
        
        f.write("\n## 文件位置\n")
        f.write("-" * 40 + "\n")
        f.write(f"模型文件: checkpoints/best_model.ckpt\n")
        f.write(f"训练日志: logs/tft_training/version_0/metrics.csv\n")
        f.write(f"训练曲线图: {report_dir}/training_curves.png\n")
        f.write(f"评估指标图: {report_dir}/evaluation_metrics.png\n")
        f.write(f"本报告: {report_dir}/training_report.txt\n")
    
    # 5. 保存JSON格式的结果（便于程序读取）
    all_results = {
        'training_results': training_results,
        'evaluation_results': evaluation_results,
        'report_generated': datetime.now().isoformat(),
        'report_location': report_dir
    }
    
    with open(f"{report_dir}/results.json", 'w') as f:
        json.dump(all_results, f, indent=2)
    
    logger.info(f"✅ 训练报告已生成: {report_dir}/")
    logger.info(f"   - 训练曲线图: training_curves.png")
    logger.info(f"   - 评估指标图: evaluation_metrics.png")
    logger.info(f"   - 文本报告: training_report.txt")
    logger.info(f"   - JSON结果: results.json")

def evaluate_model(model: TemporalFusionTransformer, test_dataset: TimeSeriesDataSet) -> Dict[str, Any]:
    """在测试集上评估模型（使用与临时测试脚本相同的逻辑）"""
    logger.info("📊 测试集评估...")
    
    # 创建测试数据加载器
    test_dataloader = test_dataset.to_dataloader(train=False, batch_size=64, num_workers=0)
    
    # 使用模型的predict方法（与predictor.py中相同的方式）
    predictions = model.predict(test_dataloader, mode="prediction")
    
    # 收集实际值 - 现在明确知道y[0]是list格式
    actuals = []
    for x, y in test_dataloader:
        # y[0] 是包含4个目标变量tensor的列表
        # 需要将列表转换为正确的tensor格式: [num_targets, batch_size, pred_length]
        y_targets = torch.stack(y[0])  # 从list转为tensor
        actuals.append(y_targets)
    
    # 连接所有batch: [num_targets, total_batch_size, pred_length]
    y_true_tensor = torch.cat(actuals, dim=1)  # 在batch维度上连接
    
    # 转换为numpy并调整维度顺序为: [batch_size, pred_length, num_targets]
    y_true = y_true_tensor.permute(1, 2, 0).cpu().numpy()
    
    # 处理预测值（参考predictor.py的成功实现）
    if isinstance(predictions, list):
        predictions = torch.stack(predictions) if len(predictions) > 0 else torch.empty(0)
    
    if not isinstance(predictions, torch.Tensor):
        raise ValueError(f"预期得到torch.Tensor，但得到 {type(predictions)}")
    
    logger.info(f"   预测形状: {predictions.shape}")
    logger.info(f"   实际值形状: {y_true.shape}")
    
    # 处理预测格式 - 基于实际shape调整逻辑
    if len(predictions.shape) == 3:
        # 当前输出: [4, 6, 168] = [num_targets, batch_size, pred_length]
        # 实际值: [6, 168, 4] = [batch_size, pred_length, num_targets]
        if predictions.shape[0] == 4:  # num_targets = 4
            # 转换为 [batch_size, pred_length, num_targets]
            y_pred = predictions.permute(1, 2, 0).cpu().numpy()
        else:
            # 其他情况
            y_pred = predictions.cpu().numpy()
    elif len(predictions.shape) == 4:
        # 格式: [batch_size, prediction_length, num_targets, num_quantiles]
        # 取中位数（索引3）
        y_pred = predictions[:, :, :, 3].cpu().numpy()  
    else:
        raise ValueError(f"不支持的预测结果形状: {predictions.shape}")
    
    logger.info(f"   处理后预测形状: {y_pred.shape}")
    logger.info(f"   处理后实际值形状: {y_true.shape}")
    
    # 确保维度匹配
    if y_true.shape != y_pred.shape:
        logger.error(f"   ⚠️ 形状不匹配: 实际值{y_true.shape} vs 预测值{y_pred.shape}")
        # 尝试重新整理维度
        if y_true.shape[0] == y_pred.shape[0] and y_true.shape[1] == y_pred.shape[1]:
            # 只是最后一个维度不同，可能是targets维度
            min_targets = min(y_true.shape[2], y_pred.shape[2])
            y_true = y_true[:, :, :min_targets]
            y_pred = y_pred[:, :, :min_targets]
            logger.info(f"   🔧 调整后形状: 实际值{y_true.shape}, 预测值{y_pred.shape}")
        else:
            raise ValueError(f"无法处理的形状不匹配: 实际值{y_true.shape} vs 预测值{y_pred.shape}")
    
    # 计算整体指标
    mae_scores = []
    rmse_scores = []
    mape_scores = []
    
    target_names = ['co2', 'temperature', 'humidity', 'occupancy']
    evaluation_results = {}
    
    # 确保不超过实际的target数量
    actual_num_targets = min(len(target_names), y_true.shape[2])
    
    for i in range(actual_num_targets):
        target = target_names[i]
        true_values = y_true[:, :, i].flatten()
        pred_values = y_pred[:, :, i].flatten()
        
        logger.info(f"   处理目标 {target}: 实际值{len(true_values)}个, 预测值{len(pred_values)}个")
        
        # 移除NaN值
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
            logger.warning(f"   ⚠️ {target}: 无有效数据点")
    
    # 整体指标
    if mae_scores:
        evaluation_results['overall_mae'] = float(np.mean(mae_scores))
        evaluation_results['overall_rmse'] = float(np.mean(rmse_scores))
        evaluation_results['overall_mape'] = float(np.mean(mape_scores))
        
        logger.info("📈 整体测试集性能:")
        logger.info(f"   平均MAE: {evaluation_results['overall_mae']:.4f}")
        logger.info(f"   平均RMSE: {evaluation_results['overall_rmse']:.4f}")
        logger.info(f"   平均MAPE: {evaluation_results['overall_mape']:.2f}%")
    else:
        logger.error("❌ 无法计算任何评估指标")
        evaluation_results['overall_mae'] = float('nan')
        evaluation_results['overall_rmse'] = float('nan')
        evaluation_results['overall_mape'] = float('nan')
    
    return evaluation_results

def generate_training_report(training_results: Dict[str, Any], evaluation_results: Dict[str, Any]) -> str:
    """
    生成训练报告（包含图表和指标）
    
    Args:
        training_results: 训练结果字典
        evaluation_results: 评估结果字典
        
    Returns:
        str: 报告目录路径
    """
    logger.info("📊 生成训练报告...")
    
    # 创建报告目录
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
        
        # 1. 训练曲线图
        if 'train_losses' in training_results and 'val_losses' in training_results:
            fig, axes = plt.subplots(2, 2, figsize=(15, 10))
            fig.suptitle('训练过程监控', fontsize=16, y=0.98)
            
            # 训练损失
            axes[0, 0].plot(training_results['train_losses'], label='训练损失', color='blue')
            axes[0, 0].plot(training_results['val_losses'], label='验证损失', color='orange')
            axes[0, 0].set_title('损失曲线')
            axes[0, 0].set_xlabel('轮次')
            axes[0, 0].set_ylabel('损失值')
            axes[0, 0].legend()
            axes[0, 0].grid(True, alpha=0.3)
            
            # MAE曲线
            if 'train_mae' in training_results and 'val_mae' in training_results:
                axes[0, 1].plot(training_results['train_mae'], label='训练MAE', color='green')
                axes[0, 1].plot(training_results['val_mae'], label='验证MAE', color='red')
                axes[0, 1].set_title('MAE曲线')
                axes[0, 1].set_xlabel('轮次')
                axes[0, 1].set_ylabel('MAE')
                axes[0, 1].legend()
                axes[0, 1].grid(True, alpha=0.3)
            
            # 学习率曲线
            if 'learning_rates' in training_results:
                axes[1, 0].plot(training_results['learning_rates'], label='学习率', color='purple')
                axes[1, 0].set_title('学习率变化')
                axes[1, 0].set_xlabel('轮次')
                axes[1, 0].set_ylabel('学习率')
                axes[1, 0].set_yscale('log')
                axes[1, 0].legend()
                axes[1, 0].grid(True, alpha=0.3)
            
            # 训练时间
            if 'epoch_times' in training_results:
                axes[1, 1].bar(range(len(training_results['epoch_times'])), 
                              training_results['epoch_times'], color='brown', alpha=0.7)
                axes[1, 1].set_title('每轮训练时间')
                axes[1, 1].set_xlabel('轮次')
                axes[1, 1].set_ylabel('时间 (秒)')
                axes[1, 1].grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(f"{report_dir}/training_curves.png", dpi=300, bbox_inches='tight')
            plt.close()
            
        # 2. 评估指标柱状图
        targets = ['co2', 'temperature', 'humidity', 'occupancy']
        metrics = ['mae', 'rmse', 'mape']
        
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        fig.suptitle('测试集性能指标', fontsize=16)
        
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
                axes[i].set_title(f'{metric.upper()} 指标')
                axes[i].set_ylabel(metric.upper())
                axes[i].grid(True, alpha=0.3)
                
                # 添加数值标签
                for bar, value in zip(bars, metric_values):
                    height = bar.get_height()
                    axes[i].text(bar.get_x() + bar.get_width()/2., height,
                               f'{value:.3f}', ha='center', va='bottom')
        
        plt.tight_layout()
        plt.savefig(f"{report_dir}/evaluation_metrics.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"   ✅ 图表已保存到: {report_dir}/")
        
    except ImportError:
        logger.warning("   ⚠️ matplotlib未安装，跳过图表生成")
    except Exception as e:
        logger.error(f"   ❌ 图表生成失败: {e}")
    
    # 3. 生成文本报告
    report_file = f"{report_dir}/training_report.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("TFT模型训练报告\n")
        f.write("=" * 50 + "\n\n")
        
        f.write(f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("训练配置:\n")
        f.write("-" * 30 + "\n")
        f.write(f"训练时间: {training_results.get('training_time_seconds', 'N/A'):.1f} 秒\n")
        f.write(f"训练轮数: {training_results.get('epochs_trained', 'N/A')}\n")
        f.write(f"模型参数: {training_results.get('model_parameters', 'N/A'):,}\n")
        f.write(f"最佳验证损失: {training_results.get('best_val_loss', 'N/A'):.4f}\n")
        f.write(f"最终训练损失: {training_results.get('final_train_loss', 'N/A'):.4f}\n")
        f.write(f"最佳模型路径: {training_results.get('best_model_path', 'N/A')}\n\n")
        
        f.write("测试集评估结果:\n")
        f.write("-" * 30 + "\n")
        f.write(f"整体平均MAE: {evaluation_results.get('overall_mae', 'N/A'):.4f}\n")
        f.write(f"整体平均RMSE: {evaluation_results.get('overall_rmse', 'N/A'):.4f}\n")
        f.write(f"整体平均MAPE: {evaluation_results.get('overall_mape', 'N/A'):.2f}%\n\n")
        
        f.write("各目标变量详细指标:\n")
        f.write("-" * 30 + "\n")
        targets = ['co2', 'temperature', 'humidity', 'occupancy']
        for target in targets:
            f.write(f"{target.upper()}:\n")
            f.write(f"  MAE: {evaluation_results.get(f'{target}_mae', 'N/A'):.4f}\n")
            f.write(f"  RMSE: {evaluation_results.get(f'{target}_rmse', 'N/A'):.4f}\n")
            f.write(f"  MAPE: {evaluation_results.get(f'{target}_mape', 'N/A'):.2f}%\n")
        
        f.write("\n模型性能分析:\n")
        f.write("-" * 30 + "\n")
        if evaluation_results.get('overall_mape', 0) < 10:
            f.write("✅ 模型性能优秀 (MAPE < 10%)\n")
        elif evaluation_results.get('overall_mape', 0) < 20:
            f.write("✅ 模型性能良好 (MAPE < 20%)\n")
        else:
            f.write("⚠️ 模型性能需要改进 (MAPE >= 20%)\n")
        
        if training_results.get('epochs_trained', 0) < 10:
            f.write("⚠️ 训练轮数较少，可能需要更多训练\n")
        
        f.write("\n建议:\n")
        f.write("-" * 30 + "\n")
        f.write("1. 监控过拟合：验证损失是否持续下降\n")
        f.write("2. 调整超参数：学习率、批大小、网络结构\n")
        f.write("3. 增加数据：更多历史数据可能提高性能\n")
        f.write("4. 特征工程：考虑添加更多相关特征\n")
    
    # 4. 保存JSON格式结果
    json_file = f"{report_dir}/results.json"
    combined_results = {
        'training_results': training_results,
        'evaluation_results': evaluation_results,
        'report_timestamp': datetime.now().isoformat()
    }
    
    import json
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(combined_results, f, ensure_ascii=False, indent=2)
    
    logger.info(f"✅ 训练报告生成完成: {report_dir}/")
    logger.info(f"   📄 文本报告: {report_file}")
    logger.info(f"   📊 JSON结果: {json_file}")
    
    return report_dir

def main():
    """主函数"""
    print("=" * 60)
    print("TFT Model Training Script - Complete Solution B")
    print("=" * 60)
    
    try:
        # 1. 准备数据
        df = prepare_data(days=90)
        
        # 2. 划分数据
        train_df, val_df, test_df = split_data(df)
        
        # 3. 创建数据集
        train_dataset, val_dataset, test_dataset = create_datasets(train_df, val_df, test_df)
        
        # 4. 训练模型
        model, training_results = train_model(train_dataset, val_dataset, train_df)
        
        # 5. 测试集评估
        evaluation_results = evaluate_model(model, test_dataset)
        
        # 6. 生成训练报告
        report_dir = generate_training_report(training_results, evaluation_results)
        
        # 7. 输出完整结果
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