"""
TFT模型使用示例
使用预处理好的IAQ数据训练Temporal Fusion Transformer模型
"""

import pandas as pd
import numpy as np
import torch
from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer
from pytorch_forecasting.data import GroupNormalizer
from pytorch_forecasting.metrics import SMAPE, MAE, RMSE
from pytorch_lightning import Trainer
from pytorch_lightning.callbacks import EarlyStopping, LearningRateMonitor
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

def create_tft_dataset(data_path, max_encoder_length=168, max_prediction_length=24):
    """
    创建TFT数据集
    
    Args:
        data_path: 数据文件路径
        max_encoder_length: 编码器最大长度（用于预测的历史数据长度）
        max_prediction_length: 预测长度
    """
    
    print(f"读取数据: {data_path}")
    df = pd.read_csv(data_path)
    
    print(f"数据形状: {df.shape}")
    print(f"列名: {df.columns.tolist()}")
    
    # 数据集配置
    training = TimeSeriesDataSet(
        df,
        time_idx="time_idx",
        target="Temp",
        group_ids=["entity_id"],
        min_encoder_length=max_encoder_length // 2,
        max_encoder_length=max_encoder_length,
        min_prediction_length=1,
        max_prediction_length=max_prediction_length,
        static_categoricals=["entity_id"],
        static_reals=[],
        time_varying_known_categoricals=[],
        time_varying_known_reals=[
            "hour_of_day", 
            "day_of_week", 
            "month", 
            "is_weekend", 
            "is_business_hour"
        ],
        time_varying_unknown_categoricals=[],
        time_varying_unknown_reals=[
            "Temp",  # 目标变量
            "CO2", 
            "Humidity", 
            "Occupancy"
        ],
        target_normalizer=GroupNormalizer(
            groups=["entity_id"], 
            transformation="softplus"
        ),
        add_relative_time_idx=True,
        add_target_scales=True,
        add_encoder_length=True,
        allow_missing_timesteps=True,
    )
    
    return training

def create_tft_model(training_dataset, learning_rate=0.03):
    """
    创建TFT模型
    """
    
    tft = TemporalFusionTransformer.from_dataset(
        training_dataset,
        learning_rate=learning_rate,
        hidden_size=64,
        attention_head_size=4,
        dropout=0.1,
        hidden_continuous_size=32,
        output_size=7,  # 7个分位数
        loss=SMAPE(),
        log_interval=10,
        reduce_on_plateau_patience=4,
    )
    
    return tft

def train_tft_model(train_path, val_path, test_path, 
                   max_encoder_length=168, max_prediction_length=24,
                   max_epochs=50):
    """
    训练TFT模型
    """
    
    print("=== TFT模型训练开始 ===")
    
    # 1. 准备训练数据
    print("\n1. 准备训练数据...")
    training_dataset = create_tft_dataset(
        train_path, 
        max_encoder_length=max_encoder_length,
        max_prediction_length=max_prediction_length
    )
    
    # 2. 准备验证数据
    print("\n2. 准备验证数据...")
    val_df = pd.read_csv(val_path)
    validation_dataset = TimeSeriesDataSet.from_dataset(
        training_dataset, 
        val_df, 
        predict=True, 
        stop_randomization=True
    )
    
    # 3. 创建数据加载器
    print("\n3. 创建数据加载器...")
    train_dataloader = training_dataset.to_dataloader(
        train=True, 
        batch_size=64, 
        num_workers=0
    )
    val_dataloader = validation_dataset.to_dataloader(
        train=False, 
        batch_size=64, 
        num_workers=0
    )
    
    # 4. 创建模型
    print("\n4. 创建TFT模型...")
    tft = create_tft_model(training_dataset)
    
    print(f"模型参数数量: {tft.size()}")
    
    # 5. 配置训练器
    print("\n5. 配置训练器...")
    early_stop_callback = EarlyStopping(
        monitor="val_loss", 
        min_delta=1e-4, 
        patience=10, 
        verbose=False, 
        mode="min"
    )
    
    lr_logger = LearningRateMonitor()
    
    trainer = Trainer(
        max_epochs=max_epochs,
        accelerator="auto",
        enable_model_summary=True,
        gradient_clip_val=0.1,
        callbacks=[early_stop_callback, lr_logger],
        limit_train_batches=0.3,  # 限制训练批次以加快演示
        limit_val_batches=0.3,
    )
    
    # 6. 开始训练
    print("\n6. 开始训练...")
    trainer.fit(
        tft,
        train_dataloaders=train_dataloader,
        val_dataloaders=val_dataloader,
    )
    
    # 7. 评估模型
    print("\n7. 评估模型...")
    
    # 在验证集上评估
    val_predictions = tft.predict(val_dataloader, return_y=True)
    val_mae = MAE()(val_predictions.output, val_predictions.y)
    val_rmse = RMSE()(val_predictions.output, val_predictions.y)
    
    print(f"验证集 MAE: {val_mae:.4f}")
    print(f"验证集 RMSE: {val_rmse:.4f}")
    
    # 8. 测试集评估
    if test_path:
        print("\n8. 测试集评估...")
        test_df = pd.read_csv(test_path)
        test_dataset = TimeSeriesDataSet.from_dataset(
            training_dataset, 
            test_df, 
            predict=True, 
            stop_randomization=True
        )
        test_dataloader = test_dataset.to_dataloader(
            train=False, 
            batch_size=64, 
            num_workers=0
        )
        
        test_predictions = tft.predict(test_dataloader, return_y=True)
        test_mae = MAE()(test_predictions.output, test_predictions.y)
        test_rmse = RMSE()(test_predictions.output, test_predictions.y)
        
        print(f"测试集 MAE: {test_mae:.4f}")
        print(f"测试集 RMSE: {test_rmse:.4f}")
    
    print("\n=== 模型训练完成 ===")
    
    return tft, trainer

def analyze_model_results(tft, val_dataloader):
    """
    分析模型结果
    """
    
    print("\n=== 模型结果分析 ===")
    
    # 1. 变量重要性分析
    print("\n1. 变量重要性分析:")
    interpretation = tft.interpret_output(val_dataloader.dataset[:100])
    
    # 编码器变量重要性
    encoder_importance = interpretation["encoder_variables"]
    print("编码器变量重要性:")
    for var, importance in encoder_importance.items():
        print(f"  {var}: {importance:.4f}")
    
    # 解码器变量重要性  
    decoder_importance = interpretation["decoder_variables"]
    print("解码器变量重要性:")
    for var, importance in decoder_importance.items():
        print(f"  {var}: {importance:.4f}")
    
    # 2. 注意力权重
    print("\n2. 注意力权重分析:")
    attention_weights = interpretation["attention"]
    print(f"注意力权重形状: {attention_weights.shape}")
    
    return interpretation

def save_model_and_results(tft, trainer, output_dir="./tft_model_output"):
    """
    保存模型和结果
    """
    
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    # 保存模型
    model_path = os.path.join(output_dir, "tft_model.ckpt")
    trainer.save_checkpoint(model_path)
    
    print(f"模型已保存到: {model_path}")

def main():
    """
    主函数 - 运行完整的TFT训练流程
    """
    
    print("=== TFT温度预测模型训练 ===")
    
    # 文件路径
    train_path = "tft_data_temp_train.csv"
    val_path = "tft_data_temp_val.csv"
    test_path = "tft_data_temp_test.csv"
    
    # 检查文件是否存在
    for path in [train_path, val_path, test_path]:
        if not os.path.exists(path):
            print(f"错误: 文件 {path} 不存在")
            return
    
    # 训练参数
    max_encoder_length = 168  # 7天的数据 (24小时 * 7天)
    max_prediction_length = 24  # 预测未来24小时
    max_epochs = 30
    
    try:
        # 训练模型
        tft, trainer = train_tft_model(
            train_path=train_path,
            val_path=val_path,
            test_path=test_path,
            max_encoder_length=max_encoder_length,
            max_prediction_length=max_prediction_length,
            max_epochs=max_epochs
        )
        
        # 分析结果
        val_df = pd.read_csv(val_path)
        training_dataset = create_tft_dataset(train_path, max_encoder_length, max_prediction_length)
        validation_dataset = TimeSeriesDataSet.from_dataset(training_dataset, val_df, predict=True, stop_randomization=True)
        val_dataloader = validation_dataset.to_dataloader(train=False, batch_size=64, num_workers=0)
        
        analyze_model_results(tft, val_dataloader)
        
        # 保存模型
        save_model_and_results(tft, trainer)
        
        print("\n=== 训练完成 ===")
        
    except Exception as e:
        print(f"训练过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import os
    main()