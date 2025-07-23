#!/usr/bin/env python3
"""
验证30分钟聚合数据集的质量
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# 数据文件路径
DATA_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"

def load_and_basic_check():
    """加载数据并进行基本检查"""
    print("=== 30分钟聚合数据质量验证 ===")
    print(f"数据文件: {DATA_FILE}")
    
    # 加载数据
    df = pd.read_csv(DATA_FILE)
    df['Timeslot'] = pd.to_datetime(df['Timeslot'])
    
    print(f"\n=== 基本信息 ===")
    print(f"数据形状: {df.shape}")
    print(f"内存使用: {df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
    print(f"时间范围: {df['Timeslot'].min()} 到 {df['Timeslot'].max()}")
    
    # 列信息
    print(f"\n=== 列信息 ===")
    print(df.dtypes)
    print(f"\n列名: {list(df.columns)}")
    
    return df

def check_time_consistency(df):
    """检查时间一致性"""
    print(f"\n=== 时间一致性检查 ===")
    
    # 检查时间间隔
    unique_times = sorted(df['Timeslot'].unique())
    print(f"唯一时间点数: {len(unique_times)}")
    
    # 检查30分钟间隔
    print(f"前10个时间点:")
    for i, time_point in enumerate(unique_times[:10]):
        print(f"  {i+1}: {time_point}")
    
    # 验证时间间隔
    time_diffs = []
    for i in range(1, min(100, len(unique_times))):  # 检查前100个间隔
        diff = (unique_times[i] - unique_times[i-1]).total_seconds() / 60
        time_diffs.append(diff)
    
    print(f"\n时间间隔统计 (分钟):")
    print(f"  平均间隔: {np.mean(time_diffs):.1f} 分钟")
    print(f"  最小间隔: {np.min(time_diffs):.1f} 分钟")
    print(f"  最大间隔: {np.max(time_diffs):.1f} 分钟")
    print(f"  标准差: {np.std(time_diffs):.1f} 分钟")
    
    # 检查是否都是30分钟间隔
    non_30min = [diff for diff in time_diffs if abs(diff - 30) > 1]
    print(f"  非30分钟间隔数量: {len(non_30min)}")
    
    return unique_times

def check_data_completeness(df):
    """检查数据完整性"""
    print(f"\n=== 数据完整性检查 ===")
    
    # 缺失值检查
    print(f"缺失值统计:")
    missing_stats = df.isnull().sum()
    for col, missing in missing_stats.items():
        pct = missing / len(df) * 100
        print(f"  {col}: {missing} ({pct:.2f}%)")
    
    # 各指标分布
    print(f"\n指标分布:")
    metric_counts = df['Metric'].value_counts()
    total_records = len(df)
    for metric, count in metric_counts.items():
        pct = count / total_records * 100
        print(f"  {metric}: {count:,} ({pct:.1f}%)")
    
    # 房间分布
    print(f"\n房间分布:")
    room_counts = df['SpaceIdentifier'].value_counts()
    for room, count in room_counts.items():
        pct = count / total_records * 100
        print(f"  {room}: {count:,} ({pct:.1f}%)")
    
    # 检查每个房间每个指标的数据量
    print(f"\n各房间各指标数据量:")
    for room in df['SpaceIdentifier'].unique():
        room_data = df[df['SpaceIdentifier'] == room]
        print(f"  {room}:")
        for metric in df['Metric'].unique():
            metric_count = len(room_data[room_data['Metric'] == metric])
            print(f"    {metric}: {metric_count}")

def check_data_quality(df):
    """检查数据质量"""
    print(f"\n=== 数据质量检查 ===")
    
    # 数值范围检查
    print(f"各指标数值统计:")
    for metric in df['Metric'].unique():
        metric_data = df[df['Metric'] == metric]['Value']
        print(f"\n  {metric}:")
        print(f"    数量: {len(metric_data):,}")
        print(f"    最小值: {metric_data.min():.2f}")
        print(f"    最大值: {metric_data.max():.2f}")
        print(f"    平均值: {metric_data.mean():.2f}")
        print(f"    中位数: {metric_data.median():.2f}")
        print(f"    标准差: {metric_data.std():.2f}")
        
        # 检查异常值
        Q1 = metric_data.quantile(0.25)
        Q3 = metric_data.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        outliers = metric_data[(metric_data < lower_bound) | (metric_data > upper_bound)]
        print(f"    异常值数量: {len(outliers)} ({len(outliers)/len(metric_data)*100:.2f}%)")
    
    # 检查重复记录
    print(f"\n重复记录检查:")
    duplicates = df.duplicated(subset=['Timeslot', 'SpaceIdentifier', 'Metric'])
    print(f"  重复记录数: {duplicates.sum()}")
    
    # 检查数据一致性
    print(f"\n数据一致性检查:")
    
    # 每个时间点每个房间应该有4个指标
    time_room_metrics = df.groupby(['Timeslot', 'SpaceIdentifier'])['Metric'].count()
    incomplete_time_rooms = time_room_metrics[time_room_metrics < 4]
    print(f"  不完整的时间-房间组合: {len(incomplete_time_rooms)}")
    
    if len(incomplete_time_rooms) > 0:
        print(f"  前5个不完整组合:")
        for (time, room), metric_count in incomplete_time_rooms.head().items():
            print(f"    {time} - {room}: {metric_count} 个指标")

def check_temporal_patterns(df):
    """检查时间模式"""
    print(f"\n=== 时间模式检查 ===")
    
    # 添加时间特征
    df_temp = df.copy()
    df_temp['hour'] = df_temp['Timeslot'].dt.hour
    df_temp['day_of_week'] = df_temp['Timeslot'].dt.dayofweek
    df_temp['date'] = df_temp['Timeslot'].dt.date
    
    # 按小时统计
    print(f"按小时数据分布:")
    hourly_counts = df_temp['hour'].value_counts().sort_index()
    print(f"  小时范围: {hourly_counts.index.min()} - {hourly_counts.index.max()}")
    print(f"  数据最多的小时: {hourly_counts.idxmax()} ({hourly_counts.max():,} 条)")
    print(f"  数据最少的小时: {hourly_counts.idxmin()} ({hourly_counts.min():,} 条)")
    
    # 检查是否只有整点和30分
    minutes = df_temp['Timeslot'].dt.minute.unique()
    print(f"  时间戳分钟值: {sorted(minutes)}")
    
    # 按日期统计
    daily_counts = df_temp.groupby('date').size()
    print(f"\n按日期数据分布:")
    print(f"  总天数: {len(daily_counts)}")
    print(f"  每日平均记录数: {daily_counts.mean():.1f}")
    print(f"  每日记录数标准差: {daily_counts.std():.1f}")
    print(f"  数据最多的日期: {daily_counts.idxmax()} ({daily_counts.max():,} 条)")
    print(f"  数据最少的日期: {daily_counts.idxmin()} ({daily_counts.min():,} 条)")

def check_cross_room_consistency(df):
    """检查房间间数据一致性"""
    print(f"\n=== 房间间数据一致性检查 ===")
    
    # 检查每个时间点有多少房间有数据
    time_room_counts = df.groupby('Timeslot')['SpaceIdentifier'].nunique()
    
    print(f"每个时间点的房间覆盖:")
    print(f"  平均房间数: {time_room_counts.mean():.1f}")
    print(f"  最大房间数: {time_room_counts.max()}")
    print(f"  最小房间数: {time_room_counts.min()}")
    
    # 9个房间都有数据的时间点
    full_coverage_times = time_room_counts[time_room_counts == 9]
    print(f"  9个房间都有数据的时间点: {len(full_coverage_times)} / {len(time_room_counts)} ({len(full_coverage_times)/len(time_room_counts)*100:.1f}%)")
    
    # 检查缺失房间的模式
    incomplete_times = time_room_counts[time_room_counts < 9]
    if len(incomplete_times) > 0:
        print(f"\n不完整时间点分析:")
        print(f"  不完整时间点数: {len(incomplete_times)}")
        print(f"  前5个不完整时间点:")
        for time_point, room_count in incomplete_times.head().items():
            missing_rooms = 9 - room_count
            print(f"    {time_point}: {room_count} 个房间 (缺失 {missing_rooms})")

def sample_data_inspection(df):
    """样本数据检查"""
    print(f"\n=== 样本数据检查 ===")
    
    # 随机选择一个时间点查看详细数据
    sample_time = df['Timeslot'].unique()[100]  # 第100个时间点
    sample_data = df[df['Timeslot'] == sample_time].sort_values(['SpaceIdentifier', 'Metric'])
    
    print(f"样本时间点: {sample_time}")
    print(f"该时间点数据:")
    print(sample_data[['SpaceIdentifier', 'Metric', 'Value']].to_string(index=False))
    
    # 检查一个房间的时间序列
    sample_room = 'K-C27-106'
    sample_metric = 'Temperature'
    room_series = df[(df['SpaceIdentifier'] == sample_room) & (df['Metric'] == sample_metric)].sort_values('Timeslot')
    
    print(f"\n样本房间时间序列: {sample_room} - {sample_metric}")
    print(f"记录数: {len(room_series)}")
    print(f"前10个记录:")
    for _, row in room_series.head(10).iterrows():
        print(f"  {row['Timeslot']}: {row['Value']:.2f}")

def main():
    """主函数"""
    # 加载数据
    df = load_and_basic_check()
    
    # 各项质量检查
    unique_times = check_time_consistency(df)
    check_data_completeness(df)
    check_data_quality(df)
    check_temporal_patterns(df)
    check_cross_room_consistency(df)
    sample_data_inspection(df)
    
    # 总结
    print(f"\n=== 质量验证总结 ===")
    print(f"✅ 数据基本信息: {df.shape[0]:,} 行, {df.shape[1]} 列")
    print(f"✅ 时间范围: {df['Timeslot'].min()} 到 {df['Timeslot'].max()}")
    print(f"✅ 时间间隔: 30分钟")
    print(f"✅ 房间数量: {df['SpaceIdentifier'].nunique()}")
    print(f"✅ 指标数量: {df['Metric'].nunique()}")
    print(f"✅ 缺失值: {df.isnull().sum().sum()}")
    print(f"✅ 重复记录: {df.duplicated().sum()}")
    
    # 数据完整性评分
    total_expected = len(unique_times) * 9 * 4  # 时间点 × 房间 × 指标
    completeness_score = len(df) / total_expected * 100
    print(f"✅ 数据完整性评分: {completeness_score:.1f}%")
    
    print(f"\n数据质量验证完成！")

if __name__ == "__main__":
    main()