"""
TFT模型定义
基于PyTorch Forecasting的Temporal Fusion Transformer实现
针对30天IAQ预测优化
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

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.model_config import MODEL_CONFIG, TRAINING_CONFIG, VALIDATION_CONFIG
from config.data_config import FEATURE_CONFIG

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TFTModel:
    """TFT模型封装类"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化TFT模型
        
        Args:
            config: 模型配置
        """
        self.model_config = config or MODEL_CONFIG
        self.training_config = TRAINING_CONFIG
        self.validation_config = VALIDATION_CONFIG
        self.feature_config = FEATURE_CONFIG
        
        self.model = None
        self.training_dataset = None
        self.validation_dataset = None
        self.trainer = None
        
        logger.info("✅ TFT模型初始化完成")
        logger.info(f"   编码器长度: {self.model_config['max_encoder_length']}")
        logger.info(f"   预测长度: {self.model_config['max_prediction_length']}")
        logger.info(f"   目标变量: {self.feature_config['target_columns']}")
    
    def create_dataset(self, df: pd.DataFrame, mode: str = 'train') -> TimeSeriesDataSet:
        """
        创建PyTorch Forecasting数据集
        
        Args:
            df: 预处理后的数据框
            mode: 数据集模式 ('train', 'val', 'test')
            
        Returns:
            TimeSeriesDataSet: 数据集对象
        """
        logger.info(f"📊 创建{mode}数据集...")
        
        # 确保数据按时间和房间排序
        df = df.sort_values(['space_identifier', 'timeslot']).reset_index(drop=True)
        
        # 简化特征配置，先让基本功能工作
        static_categoricals = ["space_identifier"]
        
        time_varying_known_categoricals = []
        
        # 基本时间特征
        time_varying_known_reals = [
            col for col in ['hour', 'minute', 'day_of_week', 'is_weekend'] 
            if col in df.columns
        ]
        
        # 添加周期性特征
        cyclical_features = [col for col in df.columns if 'sin' in col or 'cos' in col]
        time_varying_known_reals.extend(cyclical_features)
        
        # 目标变量和基本衍生特征
        time_varying_unknown_reals = [
            col for col in self.feature_config['target_columns'] 
            if col in df.columns
        ]
        
        # 添加一些基本的统计特征
        basic_derived_features = [
            col for col in df.columns 
            if any(pattern in col for pattern in [
                'rolling_mean', 'diff_1', 'indoor_outdoor_diff'
            ])
        ]
        time_varying_unknown_reals.extend(basic_derived_features)
        
        # 去重并确保特征存在
        time_varying_known_reals = list(set([col for col in time_varying_known_reals if col in df.columns]))
        time_varying_unknown_reals = list(set([col for col in time_varying_unknown_reals if col in df.columns]))
        
        # 移除目标变量中的重复
        for target in self.feature_config['target_columns']:
            if target in time_varying_known_reals:
                time_varying_known_reals.remove(target)
        
        logger.info(f"   静态分类特征: {len(static_categoricals)}")
        logger.info(f"   时间分类特征: {len(time_varying_known_categoricals)}")
        logger.info(f"   已知连续特征: {len(time_varying_known_reals)}")
        logger.info(f"   未知连续特征: {len(time_varying_unknown_reals)}")
        
        # 根据数据量调整编码器和预测长度
        max_time_idx = df['time_idx'].max()
        available_length = max_time_idx + 1
        
        # 为测试调整长度
        if available_length < 100:
            # 数据量很少，使用最小配置
            max_encoder_length = int(max(5, min(10, available_length // 3)))
            max_prediction_length = int(max(2, min(5, available_length // 6)))
            min_encoder_length = int(max(2, min(5, max_encoder_length)))
            logger.info(f"   数据量不足，调整为测试配置:")
            logger.info(f"   编码器长度: {max_encoder_length}")
            logger.info(f"   预测长度: {max_prediction_length}")
        else:
            # 使用配置文件中的长度
            max_encoder_length = self.model_config['max_encoder_length']
            max_prediction_length = self.model_config['max_prediction_length']
            min_encoder_length = self.validation_config['min_encoder_length']
        
        # 智能目标变量处理：检查方差并处理低方差变量
        active_targets = []
        zero_variance_targets = []
        
        # 获取配置参数
        min_variance_threshold = self.model_config.get('min_variance_threshold', 1e-10)
        enable_noise_injection = self.model_config.get('enable_noise_injection', True)
        noise_std = self.model_config.get('noise_std', 0.001)
        zero_variance_allowed = self.model_config.get('zero_variance_targets', ['occupancy'])
        
        for target in self.feature_config['target_columns']:
            if target in df.columns:
                variance = df[target].var()
                unique_values = df[target].nunique()
                
                # 如果方差过小或只有一个唯一值
                if variance < min_variance_threshold or unique_values == 1:
                    zero_variance_targets.append(target)
                    logger.warning(f"   目标变量 {target} 方差过小 (var={variance:.2e}, unique={unique_values})")
                    
                    # 检查是否允许为此目标变量添加噪声
                    if enable_noise_injection and target in zero_variance_allowed:
                        logger.info(f"   为 {target} 添加微小噪声以保持训练兼容性")
                        # 添加微小的随机噪声，确保可重现性
                        np.random.seed(42)  # 设置随机种子确保可重现
                        noise = np.random.normal(0, noise_std, len(df))
                        df[target] = df[target] + noise
                        variance = df[target].var()
                        logger.info(f"   {target} 添加噪声后方差: {variance:.2e}")
                        active_targets.append(target)
                    else:
                        # 对于其他低方差变量，暂时跳过
                        logger.warning(f"   跳过目标变量 {target}（方差过小且不允许添加噪声）")
                else:
                    active_targets.append(target)
        
        if not active_targets:
            raise ValueError("没有有效的目标变量（所有目标变量的方差都太小）")
        
        logger.info(f"   活跃目标变量: {active_targets}")
        if zero_variance_targets:
            logger.info(f"   零方差目标变量: {zero_variance_targets}")
            logger.info(f"   噪声注入策略: enabled={enable_noise_injection}, std={noise_std}")
        
        # 创建数据集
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
        
        logger.info(f"✅ {mode}数据集创建完成")
        logger.info(f"   数据集长度: {len(dataset)}")
        
        return dataset
    
    def create_model(self, training_dataset: TimeSeriesDataSet) -> TemporalFusionTransformer:
        """
        创建TFT模型
        
        Args:
            training_dataset: 训练数据集
            
        Returns:
            TemporalFusionTransformer: TFT模型
        """
        logger.info("🧠 创建TFT模型...")
        
        # 基于现有成功配置的模型参数
        model = TemporalFusionTransformer.from_dataset(
            training_dataset,
            # 模型架构
            hidden_size=self.model_config['hidden_size'],
            attention_head_size=self.model_config['attention_head_size'],
            dropout=self.model_config['dropout'],
            hidden_continuous_size=self.model_config['hidden_size'],
            
            # 输出配置
            output_size=len(self.feature_config['target_columns']),
            loss=QuantileLoss(quantiles=[0.02, 0.1, 0.25, 0.5, 0.75, 0.9, 0.98]),
            
            # 优化器配置
            learning_rate=self.model_config['learning_rate'],
            weight_decay=self.training_config.get('weight_decay', 0.0),
            optimizer=self.training_config['optimizer'],
            
            # 学习率调度
            reduce_on_plateau_patience=self.training_config['reduce_lr_patience'],
            reduce_on_plateau_reduction=self.training_config.get('reduce_on_plateau_reduction', 2.0),
            reduce_on_plateau_min_lr=self.training_config.get('reduce_on_plateau_min_lr', 1e-05),
            
            # 日志记录
            log_interval=10,
            log_val_interval=5,
            
            # 其他配置
            share_single_variable_networks=False,
            logging_metrics=nn.ModuleList([SMAPE(), MAE(), MAPE()]),
        )
        
        logger.info("✅ TFT模型创建完成")
        logger.info(f"   模型参数数量: {sum(p.numel() for p in model.parameters()):,}")
        
        return model
    
    def setup_trainer(self) -> pl.Trainer:
        """
        设置训练器
        
        Returns:
            pl.Trainer: PyTorch Lightning训练器
        """
        logger.info("⚙️ 设置训练器...")
        
        # 早停回调
        early_stop_callback = pl.callbacks.EarlyStopping(
            monitor="val_loss",
            min_delta=1e-4,
            patience=self.training_config['early_stopping_patience'],
            verbose=True,
            mode="min",
        )
        
        # 学习率监控
        lr_monitor = pl.callbacks.LearningRateMonitor(logging_interval="step")
        
        # 模型检查点
        checkpoint_callback = pl.callbacks.ModelCheckpoint(
            monitor="val_loss",
            mode="min",
            save_top_k=1,
            save_last=True,
            filename="tft-{epoch:02d}-{val_loss:.4f}",
        )
        
        # 创建训练器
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
        
        logger.info("✅ 训练器设置完成")
        logger.info(f"   最大epochs: {self.training_config['max_epochs']}")
        logger.info(f"   设备: {'GPU' if torch.cuda.is_available() else 'CPU'}")
        
        return trainer
    
    def split_dataset(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        分割数据集
        
        Args:
            df: 完整数据框
            
        Returns:
            Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]: 训练集、验证集、测试集
        """
        logger.info("📊 分割数据集...")
        
        # 按时间顺序分割
        df_sorted = df.sort_values('timeslot')
        
        # 计算分割点
        total_len = len(df_sorted)
        train_len = int(total_len * (1 - self.validation_config['validation_split'] - self.validation_config['test_split']))
        val_len = int(total_len * self.validation_config['validation_split'])
        
        # 分割
        train_df = df_sorted.iloc[:train_len].copy()
        val_df = df_sorted.iloc[train_len:train_len + val_len].copy()
        test_df = df_sorted.iloc[train_len + val_len:].copy()
        
        logger.info(f"   训练集: {len(train_df)} 条记录")
        logger.info(f"   验证集: {len(val_df)} 条记录")
        logger.info(f"   测试集: {len(test_df)} 条记录")
        
        return train_df, val_df, test_df
    
    def train(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        训练模型
        
        Args:
            df: 训练数据
            
        Returns:
            Dict[str, Any]: 训练结果
        """
        logger.info("🚀 开始训练TFT模型...")
        
        # 分割数据
        train_df, val_df, test_df = self.split_dataset(df)
        
        # 创建数据集
        self.training_dataset = self.create_dataset(train_df, mode='train')
        self.validation_dataset = self.create_dataset(val_df, mode='val')
        
        # 创建数据加载器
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
        
        # 创建模型
        self.model = self.create_model(self.training_dataset)
        
        # 设置训练器
        self.trainer = self.setup_trainer()
        
        # 开始训练
        logger.info("🎯 开始模型训练...")
        start_time = datetime.now()
        
        self.trainer.fit(
            self.model,
            train_dataloaders=train_dataloader,
            val_dataloaders=val_dataloader,
        )
        
        end_time = datetime.now()
        training_time = (end_time - start_time).total_seconds()
        
        # 获取最佳模型
        best_model_path = self.trainer.checkpoint_callback.best_model_path
        if best_model_path:
            self.model = TemporalFusionTransformer.load_from_checkpoint(best_model_path)
        
        # 收集训练结果
        training_results = {
            'training_time_seconds': training_time,
            'best_val_loss': float(self.trainer.callback_metrics.get('val_loss', 0)),
            'best_model_path': best_model_path,
            'total_epochs': self.trainer.current_epoch,
            'model_size_mb': self._get_model_size_mb(),
            'training_samples': len(self.training_dataset),
            'validation_samples': len(self.validation_dataset),
        }
        
        logger.info("✅ 模型训练完成")
        logger.info(f"   训练时间: {training_time:.1f} 秒")
        logger.info(f"   最佳验证损失: {training_results['best_val_loss']:.4f}")
        logger.info(f"   训练轮数: {training_results['total_epochs']}")
        
        return training_results
    
    def predict(self, df: pd.DataFrame, mode: str = 'prediction') -> Dict[str, Any]:
        """
        执行预测
        
        Args:
            df: 预测数据
            mode: 预测模式 ('prediction', 'validation')
            
        Returns:
            Dict[str, Any]: 预测结果
        """
        logger.info(f"🔮 开始{mode}预测...")
        
        if self.model is None:
            raise ValueError("模型未训练，请先调用train()方法")
        
        # 创建预测数据集
        predict_dataset = self.create_dataset(df, mode='predict')
        
        # 创建数据加载器
        predict_dataloader = predict_dataset.to_dataloader(
            train=False,
            batch_size=self.model_config['batch_size'],
            num_workers=self.validation_config['num_workers']
        )
        
        # 执行预测
        predictions = self.model.predict(predict_dataloader, mode="prediction")
        
        # 处理预测结果
        prediction_results = self._process_predictions(predictions, df)
        
        logger.info(f"✅ {mode}预测完成")
        logger.info(f"   预测样本数: {len(prediction_results['predictions'])}")
        
        return prediction_results
    
    def _process_predictions(self, predictions: torch.Tensor, df: pd.DataFrame) -> Dict[str, Any]:
        """
        处理预测结果
        
        Args:
            predictions: 原始预测张量
            df: 输入数据框
            
        Returns:
            Dict[str, Any]: 处理后的预测结果
        """
        # 转换为numpy数组
        pred_array = predictions.cpu().numpy()
        
        # 获取预测维度信息
        batch_size, pred_length, num_targets = pred_array.shape
        
        # 创建预测结果字典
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
        """获取模型大小（MB）"""
        if self.model is None:
            return 0.0
        
        param_size = sum(p.numel() * p.element_size() for p in self.model.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in self.model.buffers())
        size_mb = (param_size + buffer_size) / (1024 * 1024)
        
        return size_mb
    
    def save_model(self, filepath: str) -> Dict[str, Any]:
        """
        保存模型
        
        Args:
            filepath: 保存路径
            
        Returns:
            Dict[str, Any]: 保存信息
        """
        logger.info(f"💾 保存模型到: {filepath}")
        
        if self.model is None:
            raise ValueError("模型未训练，无法保存")
        
        # 保存模型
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
        
        logger.info("✅ 模型保存完成")
        return save_info
    
    def load_model(self, filepath: str) -> Dict[str, Any]:
        """
        加载模型
        
        Args:
            filepath: 模型路径
            
        Returns:
            Dict[str, Any]: 加载信息
        """
        logger.info(f"📁 加载模型从: {filepath}")
        
        # 加载模型
        checkpoint = torch.load(filepath, map_location='cpu')
        
        # 恢复配置
        self.model_config = checkpoint['model_config']
        self.training_config = checkpoint['training_config']
        self.feature_config = checkpoint['feature_config']
        self.training_dataset = checkpoint['training_dataset']
        self.validation_dataset = checkpoint['validation_dataset']
        
        # 创建模型并加载权重
        self.model = self.create_model(self.training_dataset)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        
        load_info = {
            'filepath': filepath,
            'model_size_mb': self._get_model_size_mb(),
            'load_time': datetime.now().isoformat(),
            'model_type': 'TemporalFusionTransformer',
            'pytorch_version': torch.__version__,
        }
        
        logger.info("✅ 模型加载完成")
        return load_info

def main():
    """测试TFT模型"""
    print("=== TFT模型测试 ===")
    
    # 导入数据处理模块
    from data.data_loader import IAQDataLoader
    from data.preprocessor import IAQDataPreprocessor
    from data.feature_engineering import AdvancedFeatureEngineer
    
    # 加载和处理数据
    loader = IAQDataLoader()
    df = loader.load_data(days=90)
    
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    feature_engineer = AdvancedFeatureEngineer()
    df_engineered = feature_engineer.engineer_features(df_processed)
    
    print(f"\n📊 数据准备完成:")
    print(f"   数据形状: {df_engineered.shape}")
    print(f"   时间范围: {df_engineered['timeslot'].min()} 到 {df_engineered['timeslot'].max()}")
    print(f"   房间数量: {df_engineered['space_identifier'].nunique()}")
    
    # 创建TFT模型
    tft_model = TFTModel()
    
    # 测试数据集创建
    try:
        dataset = tft_model.create_dataset(df_engineered, mode='train')
        print(f"\n✅ 数据集创建成功")
        print(f"   数据集长度: {len(dataset)}")
        print(f"   编码器长度: {dataset.max_encoder_length}")
        print(f"   预测长度: {dataset.max_prediction_length}")
    except Exception as e:
        print(f"\n❌ 数据集创建失败: {e}")
        print("   这可能是因为数据量不足或时间序列太短")
        return
    
    # 如果数据量足够，可以尝试训练
    if len(dataset) > 10:
        print(f"\n🎯 数据量足够，可以开始训练")
        print(f"   建议增加数据量到至少1000个样本以获得更好的效果")
    else:
        print(f"\n⚠️ 数据量不足，无法进行有效训练")
        print(f"   当前样本数: {len(dataset)}")
        print(f"   建议样本数: >1000")

if __name__ == "__main__":
    main()