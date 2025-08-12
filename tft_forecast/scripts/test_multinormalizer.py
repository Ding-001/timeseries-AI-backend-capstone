#!/usr/bin/env python3
"""
简单测试MultiNormalizer配置问题
"""

import os
import sys
import pandas as pd
import numpy as np

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
from pytorch_forecasting.data import GroupNormalizer, MultiNormalizer
from pytorch_forecasting.data import TimeSeriesDataSet
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_multinormalizer():
    """测试MultiNormalizer配置"""
    logger.info("Testing MultiNormalizer configuration...")
    
    # 1. 加载少量数据进行测试
    loader = IAQDataLoader()
    df = loader.load_data(days=7)  # 只用7天数据测试
    
    # 2. 基础预处理
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    # 3. 添加周期性特征
    df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
    df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
    df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
    df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
    
    # 4. 添加噪声给occupancy
    np.random.seed(42)
    df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
    
    logger.info(f"数据形状: {df_processed.shape}")
    logger.info(f"目标变量统计:")
    targets = ['co2', 'temperature', 'humidity', 'occupancy']
    for target in targets:
        if target in df_processed.columns:
            logger.info(f"  {target}: mean={df_processed[target].mean():.3f}, std={df_processed[target].std():.3f}, min={df_processed[target].min():.3f}, max={df_processed[target].max():.3f}")
    
    # 5. 检查NaN值
    logger.info("检查NaN值:")
    for col in targets:
        if col in df_processed.columns:
            nan_count = df_processed[col].isnull().sum()
            inf_count = np.isinf(df_processed[col]).sum()
            logger.info(f"  {col}: NaN={nan_count}, Inf={inf_count}")
    
    # 6. 尝试不同的normalizer配置
    test_configs = [
        {
            'name': '默认GroupNormalizer',
            'normalizer': MultiNormalizer([
                GroupNormalizer(groups=["space_identifier"])
                for _ in targets
            ])
        },
        {
            'name': '标准化GroupNormalizer',
            'normalizer': MultiNormalizer([
                GroupNormalizer(groups=["space_identifier"], transformation="standard")
                for _ in targets
            ])
        },
        {
            'name': '不使用MultiNormalizer',
            'normalizer': GroupNormalizer(groups=["space_identifier"])
        }
    ]
    
    for config in test_configs:
        logger.info(f"\n测试配置: {config['name']}")
        try:
            # 创建数据集
            dataset = TimeSeriesDataSet(
                df_processed,
                time_idx="time_idx",
                target=targets,
                group_ids=["space_identifier"],
                min_encoder_length=6,
                max_encoder_length=12,
                min_prediction_length=1,
                max_prediction_length=6,
                static_categoricals=["space_identifier"],
                time_varying_known_reals=[
                    'hour', 'minute', 'day_of_week', 'is_weekend',
                    'hour_sin', 'hour_cos', 'day_of_week_sin', 'day_of_week_cos'
                ],
                time_varying_unknown_reals=targets,
                target_normalizer=config['normalizer'],
                add_relative_time_idx=True,
                add_target_scales=True,
                add_encoder_length=True,
                allow_missing_timesteps=True,
            )
            
            logger.info(f"  Successfully created dataset, length: {len(dataset)}")
            
            # 尝试创建一个dataloader
            dataloader = dataset.to_dataloader(train=True, batch_size=32, num_workers=0)
            
            # 尝试获取一个batch
            batch = next(iter(dataloader))
            logger.info(f"  Successfully obtained batch, batch size: {len(batch)}")
            
            break  # 如果成功，退出循环
            
        except Exception as e:
            logger.error(f"  Configuration failed: {e}")
            if "NA" in str(e) or "NaN" in str(e):
                logger.error(f"  发现NaN相关错误，具体信息: {str(e)}")
            continue
    
    logger.info("MultiNormalizer测试完成")

if __name__ == "__main__":
    test_multinormalizer()