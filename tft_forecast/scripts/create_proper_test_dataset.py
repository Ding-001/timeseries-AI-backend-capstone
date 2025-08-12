#!/usr/bin/env python3
"""
创建正确的测试数据集
使用与训练时相同的数据划分逻辑，创建真正的测试集
"""

import os
import sys
import pickle
import logging
from datetime import datetime

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.data_loader import IAQDataLoader
from data.preprocessor import IAQDataPreprocessor
import numpy as np
import pandas as pd
from pytorch_forecasting import TimeSeriesDataSet

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def prepare_data(days: int = 90) -> pd.DataFrame:
    """准备数据（与训练时完全相同的逻辑）"""
    logger.info(f"Preparing data ({days} days)...")
    
    # 1. 数据加载
    loader = IAQDataLoader()
    df = loader.load_data(days=days)
    
    logger.info(f"   原始数据: {len(df)} 条记录")
    logger.info(f"   时间范围: {df['timeslot'].min()} 到 {df['timeslot'].max()}")
    
    # 2. 数据预处理
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    logger.info(f"   预处理后: {len(df_processed)} 条记录")
    
    # 3. 特征工程（完全复刻训练逻辑）
    # 添加周期性时间特征
    df_processed['hour_sin'] = np.sin(2 * np.pi * df_processed['hour'] / 24)
    df_processed['hour_cos'] = np.cos(2 * np.pi * df_processed['hour'] / 24)
    df_processed['day_of_week_sin'] = np.sin(2 * np.pi * df_processed['day_of_week'] / 7)
    df_processed['day_of_week_cos'] = np.cos(2 * np.pi * df_processed['day_of_week'] / 7)
    
    # 为occupancy添加微小噪声（与训练完全相同）
    np.random.seed(42)  # 固定种子，确保一致性
    df_processed['occupancy'] = df_processed['occupancy'] + np.random.normal(0, 0.001, len(df_processed))
    
    return df_processed


def split_data(df: pd.DataFrame):
    """使用与训练时完全相同的数据划分逻辑"""
    logger.info("Recreating training-time data split...")
    
    # 按时间排序
    df_sorted = df.sort_values(['timeslot', 'space_identifier']).reset_index(drop=True)
    total_len = len(df_sorted)
    
    logger.info(f"   总数据量: {total_len} 条记录")
    
    # 复制训练时的划分逻辑
    min_required_for_7day_pred = 360  # 7.5天数据以支持7天预测
    
    # 测试集：预留足够做7天预测的数据（每个房间都要满足）
    test_len = (min_required_for_7day_pred + 200) * 9  # 每个房间560个时间点，约12天
    
    # 验证集：预留足够做7天预测的数据（每个房间都要满足）  
    val_len = (min_required_for_7day_pred + 300) * 9   # 每个房间660个时间点，约14天
    
    # 训练集：使用剩余的所有数据（最大化训练数据）
    train_len = total_len - val_len - test_len
    
    # 划分数据
    train_df = df_sorted.iloc[:train_len].copy()
    val_df = df_sorted.iloc[train_len:train_len + val_len].copy()
    test_df = df_sorted.iloc[train_len + val_len:].copy()
    
    logger.info(f"   训练集: {len(train_df)} 条记录 ({len(train_df)/total_len*100:.1f}%)")
    logger.info(f"   验证集: {len(val_df)} 条记录 ({len(val_df)/total_len*100:.1f}%)")
    logger.info(f"   测试集: {len(test_df)} 条记录 ({len(test_df)/total_len*100:.1f}%)")
    
    # 计算每个房间的实际数据长度
    rooms = df_sorted['space_identifier'].nunique()
    test_per_room = len(test_df) // rooms
    
    logger.info(f"   每个房间测试数据: {test_per_room} 个时间点 ({test_per_room/48:.1f}天)")
    logger.info(f"   测试时间范围: {test_df['timeslot'].min()} 到 {test_df['timeslot'].max()}")
    
    return train_df, val_df, test_df


def create_test_dataset(train_df: pd.DataFrame, test_df: pd.DataFrame):
    """创建正确的测试数据集"""
    logger.info("🔧 创建测试数据集...")
    
    # 加载已保存的训练数据集配置
    with open("checkpoints/training_dataset.pkl", 'rb') as f:
        train_dataset = pickle.load(f)
    
    logger.info(f"   使用训练数据集配置: encoder_length={train_dataset.max_encoder_length}")
    
    # 使用相同配置创建测试数据集
    test_dataset = TimeSeriesDataSet.from_dataset(
        train_dataset, 
        test_df, 
        predict=True, 
        stop_randomization=True
    )
    
    logger.info(f"   测试数据集创建完成")
    logger.info(f"   测试样本数: {len(test_dataset)}")
    
    # 检查每个房间的样本数
    if hasattr(test_dataset, 'index'):
        room_counts = {}
        for item in test_dataset.index:
            if hasattr(item, '__iter__') and len(item) > 0:
                room_id = item[0] if isinstance(item[0], (int, str)) else str(item[0])
                room_counts[room_id] = room_counts.get(room_id, 0) + 1
        
        logger.info(f"   各房间样本分布:")
        for room_id, count in room_counts.items():
            logger.info(f"     房间 {room_id}: {count} 个样本")
    
    return test_dataset


def main():
    """主函数"""
    print("Creating proper test dataset...")
    print("=" * 60)
    
    try:
        # 1. 准备数据（使用与训练相同的流程）
        df = prepare_data(days=90)
        
        # 2. 使用训练时的划分逻辑
        train_df, val_df, test_df = split_data(df)
        
        # 3. 创建测试数据集
        test_dataset = create_test_dataset(train_df, test_df)
        
        # 4. 保存真正的测试数据集
        test_dataset_path = "checkpoints/test_dataset.pkl"
        with open(test_dataset_path, 'wb') as f:
            pickle.dump(test_dataset, f)
        
        logger.info(f"Test dataset saved: {test_dataset_path}")
        
        # 5. 输出摘要
        print("\\n" + "=" * 60)
        print("Test dataset creation completed!")
        print("=" * 60)
        print(f"\\n📊 数据集摘要:")
        print(f"   原始测试数据: {len(test_df)} 条记录")
        print(f"   时间序列样本: {len(test_dataset)} 个")
        print(f"   时间范围: {test_df['timeslot'].min()} 到 {test_df['timeslot'].max()}")
        
        # 6. 建议
        if len(test_dataset) > 50:
            print(f"\\n💡 建议: 测试样本数量充足，可以进行可靠的评估")
        else:
            print(f"\\n⚠️ 注意: 测试样本数量较少，评估结果可能不够稳定")
        
        print(f"\\n📁 文件位置: {test_dataset_path}")
        print(f"\\n🔄 现在可以使用新的测试数据集运行评估")
        
    except Exception as e:
        logger.error(f"❌ 创建测试数据集失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())