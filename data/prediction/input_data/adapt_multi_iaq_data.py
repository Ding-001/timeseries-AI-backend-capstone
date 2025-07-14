#!/usr/bin/env python3
"""
多维度IAQ数据适配脚本：保留所有维度（温度、CO2、湿度、占用率）
"""

import pandas as pd
import numpy as np
from pathlib import Path
import os
import holidays
import json

def create_time_features(df):
    """
    创建时间特征，适配现有训练脚本的期望格式
    """
    # 从hour_of_day和day_of_week重新构建datetime
    base_time = pd.Timestamp('2024-12-31 13:00:00')
    
    # 根据time_idx计算实际时间
    df['Timeslot'] = base_time + pd.to_timedelta(df['time_idx'], unit='h')
    
    # 提取时间特征
    df['hour'] = df['hour_of_day']
    df['weekday'] = df['day_of_week']
    df['month'] = df['month']
    
    # 创建澳洲节假日标记
    aus_holidays = holidays.Australia(years=range(2024, 2026))
    df['is_public_holiday'] = df['Timeslot'].dt.date.isin(aus_holidays).astype(int)
    
    # 创建UNSW学期标记 (简化版本)
    df['unsw_term'] = 'term1'  # 可根据实际情况调整
    
    return df

def map_entity_to_space(df, room_mapping_path):
    """
    将entity_id映射回SpaceIdentifier
    """
    room_mapping = pd.read_csv(room_mapping_path)
    df = df.merge(room_mapping, on='entity_id', how='left')
    df = df.rename(columns={'room_name': 'SpaceIdentifier'})
    return df

def prepare_multi_target_data(input_file, room_mapping_file):
    """
    准备多目标预测数据 - 包含所有IAQ维度
    """
    print(f"处理文件: {input_file}")
    
    # 读取数据
    df = pd.read_csv(input_file)
    print(f"原始数据形状: {df.shape}")
    print(f"原始数据列: {df.columns.tolist()}")
    
    # 映射entity_id到SpaceIdentifier
    df = map_entity_to_space(df, room_mapping_file)
    
    # 创建时间特征
    df = create_time_features(df)
    
    # 重命名目标列以保持一致性
    target_columns = ['Temp', 'CO2', 'Humidity', 'Occupancy']
    renamed_columns = {}
    
    for col in target_columns:
        if col in df.columns:
            if col == 'Temp':
                renamed_columns[col] = 'Temp'
            else:
                renamed_columns[col] = col
    
    df = df.rename(columns=renamed_columns)
    
    # 创建mask列用于处理缺失值
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in df.columns:
            df[f'{col}_mask'] = df[col].notna().astype(int)
    
    # 选择最终的列
    final_columns = [
        'SpaceIdentifier', 'time_idx', 'Timeslot',
        'hour', 'weekday', 'month', 'is_public_holiday', 'unsw_term'
    ]
    
    # 添加目标列和mask列
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in df.columns:
            final_columns.append(col)
            final_columns.append(f'{col}_mask')
    
    df_final = df[final_columns].copy()
    
    # 处理缺失值
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in df_final.columns:
            # 用前向填充和后向填充处理缺失值
            df_final[col] = df_final.groupby('SpaceIdentifier')[col].fillna(method='ffill').fillna(method='bfill')
            # 如果仍有缺失值，用0填充
            df_final[col] = df_final[col].fillna(0)
    
    print(f"处理后数据形状: {df_final.shape}")
    print(f"处理后数据列: {df_final.columns.tolist()}")
    
    # 数据质量检查
    print(f"目标列统计:")
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in df_final.columns:
            print(f"  {col}:")
            print(f"    均值: {df_final[col].mean():.3f}")
            print(f"    标准差: {df_final[col].std():.3f}")
            print(f"    范围: [{df_final[col].min():.3f}, {df_final[col].max():.3f}]")
    
    print(f"房间数: {df_final['SpaceIdentifier'].nunique()}")
    print(f"时间范围: {df_final['time_idx'].min()} - {df_final['time_idx'].max()}")
    
    return df_final

def main():
    print("=== 多维度IAQ数据适配开始 ===")
    
    # 设置路径
    script_dir = Path(__file__).parent  # 当前就在input_data目录
    tft_data_dir = Path("/data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/TFT_data")
    output_dir = script_dir  # 输出到当前目录（input_data）
    
    print(f"TFT数据目录: {tft_data_dir}")
    print(f"输出目录: {output_dir}")
    
    # 创建输出目录
    output_dir.mkdir(exist_ok=True)
    
    # 检查输入文件
    input_files = {
        "train": tft_data_dir / "tft_data_temp_improved_train.csv",
        "val": tft_data_dir / "tft_data_temp_improved_val.csv",
        "test": tft_data_dir / "tft_data_temp_improved_test.csv"
    }
    
    room_mapping_file = tft_data_dir / "tft_data_temp_improved_room_mapping.csv"
    
    # 检查所有文件是否存在
    all_files_exist = all(f.exists() for f in input_files.values()) and room_mapping_file.exists()
    
    if not all_files_exist:
        print("❌ 缺少必要的输入文件")
        for name, file in input_files.items():
            print(f"  {name}: {file.exists()} - {file}")
        print(f"  room_mapping: {room_mapping_file.exists()} - {room_mapping_file}")
        return
    
    print("所有输入文件存在，开始处理...")
    
    # 处理各个数据集
    datasets = {}
    
    for name, input_file in input_files.items():
        print(f"\\n处理{name}集...")
        df = prepare_multi_target_data(input_file, room_mapping_file)
        datasets[name] = df
        
        # 保存处理后的数据
        output_file = output_dir / f"{name}_data.csv"
        df.to_csv(output_file, index=False)
        print(f"{name}集保存到: {output_file}")
    
    print(f"\\n保存数据到 {output_dir}...")
    
    # 创建数据信息文件
    target_columns = []
    for col in ['Temp', 'CO2', 'Humidity', 'Occupancy']:
        if col in datasets['train'].columns:
            target_columns.append(col)
    
    data_info = {
        "target_columns": target_columns,
        "time_features": ["hour", "weekday", "is_public_holiday"],
        "categorical_features": ["unsw_term"],
        "static_features": ["SpaceIdentifier"],
        "data_shape": {
            "train": list(datasets['train'].shape),
            "val": list(datasets['val'].shape),
            "test": list(datasets['test'].shape)
        },
        "time_range": {
            "min_time_idx": int(datasets['train']['time_idx'].min()),
            "max_time_idx": int(datasets['test']['time_idx'].max())
        },
        "rooms": list(datasets['train']['SpaceIdentifier'].unique())
    }
    
    with open(output_dir / "data_info.json", "w") as f:
        json.dump(data_info, f, indent=2)
    
    print("数据适配完成！")
    
    print(f"\\n=== 数据质量检查 ===")
    
    for name, df in datasets.items():
        print(f"\\n{name}集:")
        print(f"  形状: {df.shape}")
        print(f"  缺失值:")
        missing_counts = df.isnull().sum()
        for col, count in missing_counts[missing_counts > 0].items():
            print(f"    {col}: {count}")
        if missing_counts.sum() == 0:
            print("    无缺失值")
        
        # 目标列统计
        for col in target_columns:
            if col in df.columns:
                print(f"  {col}统计:")
                print(f"    均值: {df[col].mean():.3f}")
                print(f"    标准差: {df[col].std():.3f}")
                print(f"    范围: [{df[col].min():.3f}, {df[col].max():.3f}]")
    
    print(f"\\n数据信息已保存到 {output_dir / 'data_info.json'}")
    print("=== 多维度数据适配完成 ===")

if __name__ == "__main__":
    main()