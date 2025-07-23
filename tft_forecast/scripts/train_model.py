#!/usr/bin/env python3
"""
TFT模型训练脚本
整合所有数据处理和模型训练组件
"""

import os
import sys
import torch
import pandas as pd
import numpy as np
from datetime import datetime
import logging
from typing import Dict, Any, Tuple

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from data.feature_engineering import AdvancedFeatureEngineer
from models.tft_model import TFTModel
from pytorch_forecasting.data import GroupNormalizer, MultiNormalizer
from pytorch_forecasting.data import TimeSeriesDataSet

# 设置日志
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
    """TFT训练管道"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化训练管道
        
        Args:
            config: 训练配置
        """
        self.config = config or {}
        self.loader = None
        self.preprocessor = None
        self.feature_engineer = None
        self.tft_model = None
        
        # 训练结果
        self.training_results = {}
        
        logger.info("✅ TFT训练管道初始化完成")
    
    def load_and_prepare_data(self, days: int = 90) -> pd.DataFrame:
        """
        加载和准备数据
        
        Args:
            days: 加载天数
            
        Returns:
            pd.DataFrame: 准备好的数据
        """
        logger.info("🔄 开始数据加载和准备...")
        
        # 1. 加载数据
        self.loader = IAQDataLoader()
        df = self.loader.load_data(days=days)
        logger.info(f"   数据加载完成: {df.shape}")
        
        # 2. 数据预处理
        self.preprocessor = IAQDataPreprocessor()
        df_processed = self.preprocessor.fit_transform(df)
        logger.info(f"   数据预处理完成: {df_processed.shape}")
        
        # 3. 特征工程（简化版，避免过度复杂化）
        logger.info("   执行基础特征工程...")
        
        # 添加周期性特征
        df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
        df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
        df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
        df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
        
        # 为occupancy添加微小噪声以解决零方差问题
        np.random.seed(42)  # 确保可重现性
        df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
        
        logger.info(f"✅ 数据准备完成: {df_processed.shape}")
        return df_processed
    
    def create_datasets(self, df: pd.DataFrame) -> Tuple[TimeSeriesDataSet, TimeSeriesDataSet]:
        """
        创建训练和验证数据集
        
        Args:
            df: 准备好的数据
            
        Returns:
            Tuple[TimeSeriesDataSet, TimeSeriesDataSet]: 训练集和验证集
        """
        logger.info("📊 创建训练和验证数据集...")
        
        # 按时间分割数据
        df_sorted = df.sort_values('timeslot')
        train_size = int(len(df_sorted) * 0.8)
        
        train_df = df_sorted.iloc[:train_size].copy()
        val_df = df_sorted.iloc[train_size:].copy()
        
        logger.info(f"   训练集大小: {len(train_df)}")
        logger.info(f"   验证集大小: {len(val_df)}")
        
        # 创建训练数据集
        train_dataset = TimeSeriesDataSet(
            train_df,
            time_idx="time_idx",
            target=['co2', 'temperature', 'humidity', 'occupancy'],
            group_ids=["space_identifier"],
            min_encoder_length=10,
            max_encoder_length=168,  # 7天历史
            min_prediction_length=1,
            max_prediction_length=72,  # 3天预测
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
        
        # 创建验证数据集
        val_dataset = TimeSeriesDataSet.from_dataset(train_dataset, val_df, predict=True, stop_randomization=True)
        
        logger.info("✅ 数据集创建完成")
        logger.info(f"   训练样本数: {len(train_dataset)}")
        logger.info(f"   验证样本数: {len(val_dataset)}")
        
        return train_dataset, val_dataset
    
    def train_model(self, train_dataset: TimeSeriesDataSet, val_dataset: TimeSeriesDataSet) -> Dict[str, Any]:
        """
        训练TFT模型
        
        Args:
            train_dataset: 训练数据集
            val_dataset: 验证数据集
            
        Returns:
            Dict[str, Any]: 训练结果
        """
        logger.info("🚀 开始模型训练...")
        
        # 创建数据加载器
        train_dataloader = train_dataset.to_dataloader(train=True, batch_size=64, num_workers=0)
        val_dataloader = val_dataset.to_dataloader(train=False, batch_size=64, num_workers=0)
        
        # 创建TFT模型
        from pytorch_forecasting import TemporalFusionTransformer
        from pytorch_forecasting.metrics import QuantileLoss
        
        tft = TemporalFusionTransformer.from_dataset(
            train_dataset,
            learning_rate=0.03,
            hidden_size=32,
            attention_head_size=4,
            dropout=0.1,
            hidden_continuous_size=16,
            output_size=7,  # 7个分位数
            loss=QuantileLoss(),
            reduce_on_plateau_patience=4,
        )
        
        logger.info(f"   模型参数数量: {sum(p.numel() for p in tft.parameters()):,}")
        
        # 设置训练器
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
            logger=False,  # 禁用默认日志记录器
        )
        
        # 开始训练
        start_time = datetime.now()
        try:
            trainer.fit(
                tft,
                train_dataloaders=train_dataloader,
                val_dataloaders=val_dataloader,
            )
        except Exception as e:
            logger.error(f"训练过程中出错: {e}")
            import traceback
            traceback.print_exc()
            raise
        end_time = datetime.now()
        
        training_time = (end_time - start_time).total_seconds()
        
        # 收集训练结果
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
        
        logger.info("✅ 模型训练完成")
        logger.info(f"   训练时间: {training_time:.1f} 秒")
        logger.info(f"   最终验证损失: {results['final_val_loss']:.4f}")
        logger.info(f"   训练轮数: {results['epochs_trained']}")
        
        # 保存模型
        model_path = f"tft_model_{datetime.now().strftime('%Y%m%d_%H%M%S')}.ckpt"
        trainer.save_checkpoint(model_path)
        results['model_path'] = model_path
        
        logger.info(f"📁 模型已保存: {model_path}")
        
        return results
    
    def run_training(self, days: int = 90) -> Dict[str, Any]:
        """
        运行完整的训练管道
        
        Args:
            days: 训练数据天数
            
        Returns:
            Dict[str, Any]: 训练结果
        """
        logger.info("🎯 开始TFT训练管道...")
        
        try:
            # 1. 数据准备
            df = self.load_and_prepare_data(days)
            
            # 2. 创建数据集
            train_dataset, val_dataset = self.create_datasets(df)
            
            # 3. 训练模型
            results = self.train_model(train_dataset, val_dataset)
            
            # 4. 保存结果
            self.training_results = results
            
            logger.info("✅ TFT训练管道完成")
            return results
            
        except Exception as e:
            logger.error(f"❌ 训练失败: {e}")
            raise

def main():
    """主函数"""
    print("=" * 50)
    print("TFT模型训练脚本")
    print("=" * 50)
    
    # 创建训练管道
    pipeline = TFTTrainingPipeline()
    
    # 运行训练
    try:
        results = pipeline.run_training(days=90)
        
        print("\n🎉 训练完成!")
        print(f"训练时间: {results['training_time_seconds']:.1f} 秒")
        print(f"最终验证损失: {results['final_val_loss']:.4f}")
        print(f"模型参数数量: {results['model_parameters']:,}")
        print(f"模型保存路径: {results['model_path']}")
        
    except Exception as e:
        print(f"\n❌ 训练失败: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())