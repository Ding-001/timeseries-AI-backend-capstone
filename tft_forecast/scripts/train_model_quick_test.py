#!/usr/bin/env python3
"""
快速测试训练脚本
使用小参数配置验证完整流程
"""

import os
import sys
import logging
from datetime import datetime

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 应用测试配置
from config.test_config import apply_test_config, get_test_model_config, get_test_training_config, get_test_data_config

# 应用快速测试配置
apply_test_config()

# 现在导入其他模块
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

# 配置日志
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
    """快速测试训练"""
    logger.info("Starting TFT quick test training")
    
    # 获取测试配置
    model_config = get_test_model_config()
    training_config = get_test_training_config()
    data_config = get_test_data_config()
    
    logger.info("📋 快速测试配置:")
    logger.info(f"   编码器长度: {model_config['max_encoder_length']}小时")
    logger.info(f"   预测长度: {model_config['max_prediction_length']}小时")
    logger.info(f"   最大轮数: {training_config['max_epochs']}")
    logger.info(f"   批处理大小: {model_config['batch_size']}")
    
    try:
        # 1. 数据加载和预处理
        logger.info("Loading data...")
        loader = IAQDataLoader()
        
        # 使用较少的训练数据
        df = loader.load_data(days=data_config['train_days'])
        logger.info(f"   原始数据: {len(df)} 条记录")
        
        # 数据预处理
        preprocessor = IAQDataPreprocessor()
        df_processed = preprocessor.fit_transform(df)
        logger.info(f"   预处理后: {len(df_processed)} 条记录")
        
        # 2. 特征工程（简化版）
        logger.info("🔧 特征工程...")
        
        # 添加基本周期性特征
        df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
        df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
        df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
        df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
        
        # 为occupancy添加微小噪声
        np.random.seed(42)
        df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
        
        logger.info(f"   特征工程完成: {df_processed.shape[1]} 个特征")
        
        # 3. 创建时间序列数据集
        logger.info("Creating time series dataset...")
        
        target_columns = data_config['target_columns']
        
        # 创建训练数据集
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
            allow_missing_timesteps=True,  # 允许缺失时间步
        )
        
        # 创建验证数据集
        validation = TimeSeriesDataSet.from_dataset(training, df_processed, predict=True, stop_randomization=True)
        
        logger.info(f"   训练数据集: {len(training)} 个样本")
        logger.info(f"   验证数据集: {len(validation)} 个样本")
        
        # 4. 创建数据加载器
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
        
        # 5. 创建和训练模型
        logger.info("🧠 创建TFT模型...")
        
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
        
        logger.info(f"   模型参数数量: {sum(p.numel() for p in tft.parameters())}")
        
        # 6. 配置训练器
        logger.info("Configuring trainer...")
        
        trainer = pl.Trainer(
            max_epochs=training_config['max_epochs'],
            gradient_clip_val=training_config['gradient_clip_val'],
            accelerator=training_config['accelerator'],
            precision=training_config['precision'],
            enable_progress_bar=training_config['enable_progress_bar'],
            enable_model_summary=training_config['enable_model_summary'],
            logger=None,  # 完全禁用日志记录器
            enable_checkpointing=False,  # 禁用自动检查点以避免冲突
        )
        
        # 7. 开始训练
        logger.info("🚀 开始快速训练...")
        start_time = datetime.now()
        
        trainer.fit(
            tft,
            train_dataloaders=train_dataloader,
            val_dataloaders=val_dataloader,
        )
        
        end_time = datetime.now()
        training_duration = end_time - start_time
        
        logger.info(f"✅ 快速训练完成!")
        logger.info(f"   训练耗时: {training_duration}")
        logger.info(f"   最终验证损失: {getattr(trainer, 'callback_metrics', {}).get('val_loss', 'N/A')}")
        
        # 8. 保存模型和数据集
        logger.info("💾 保存模型文件...")
        
        # 创建检查点目录
        os.makedirs('checkpoints', exist_ok=True)
        
        # 保存模型 (手动保存，因为禁用了自动检查点)
        model_path = 'checkpoints/quick_test_model.ckpt'
        torch.save(tft.state_dict(), model_path)
        
        # 保存数据集（用于预测）
        with open('checkpoints/quick_test_training_dataset.pkl', 'wb') as f:
            pickle.dump(training, f)
        
        with open('checkpoints/quick_test_validation_dataset.pkl', 'wb') as f:
            pickle.dump(validation, f)
        
        logger.info("✅ 模型文件保存完成")
        
        # 9. 生成训练报告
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
        
        # 保存报告
        report_file = f'quick_test_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(report_file, 'w') as f:
            import json
            json.dump(quick_test_report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"📊 快速测试报告已保存: {report_file}")
        
        return quick_test_report
        
    except Exception as e:
        logger.error(f"❌ 快速测试训练失败: {e}")
        raise

def main():
    """主函数"""
    try:
        # 运行快速测试训练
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