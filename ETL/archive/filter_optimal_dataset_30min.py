#!/usr/bin/env python3
"""
根据分析结果过滤出最优数据集并聚合到30分钟
- 9个房间: K-C27-106, K-C27-107, K-C27-108, K-C27-109, K-C27-110, K-C27-G02, K-C27-G03, K-C27-G07, K-C27-G18
- 时间范围: 2025-01-04 13:00:00 到 2025-04-14 13:30:00
- 从统一温度后的长表数据中过滤并聚合到30分钟间隔
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys

# 文件路径
INPUT_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"
OUTPUT_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"

# 目标房间和时间范围
TARGET_ROOMS = [
    'K-C27-106', 'K-C27-107', 'K-C27-108', 'K-C27-109', 'K-C27-110',
    'K-C27-G02', 'K-C27-G03', 'K-C27-G07', 'K-C27-G18'
]

START_TIME = '2025-01-04 13:00:00'
END_TIME = '2025-04-14 13:30:00'

def round_time_to_30min(dt):
    """将时间向下取整到30分钟间隔"""
    minutes = dt.minute
    rounded_minutes = (minutes // 30) * 30
    return dt.replace(minute=rounded_minutes, second=0, microsecond=0)

def filter_and_aggregate_dataset():
    """过滤并聚合最优数据集到30分钟间隔"""
    print("=== 过滤并聚合最优9房间84天数据集到30分钟间隔 ===")
    print(f"输入文件: {INPUT_FILE}")
    print(f"输出文件: {OUTPUT_FILE}")
    print(f"目标房间: {TARGET_ROOMS}")
    print(f"时间范围: {START_TIME} 到 {END_TIME}")
    
    # 分块读取以节省内存
    chunk_size = 500000
    filtered_data = []
    total_processed = 0
    total_filtered = 0
    
    print(f"\n开始分块处理...")
    
    for chunk_num, chunk in enumerate(pd.read_csv(INPUT_FILE, chunksize=chunk_size)):
        print(f"处理第 {chunk_num + 1} 块数据 ({len(chunk):,} 行)...")
        
        # 转换时间列
        chunk['Timeslot'] = pd.to_datetime(chunk['Timeslot'])
        
        # 过滤条件
        room_filter = chunk['SpaceIdentifier'].isin(TARGET_ROOMS)
        time_filter = (chunk['Timeslot'] >= START_TIME) & (chunk['Timeslot'] <= END_TIME)
        
        # 应用过滤条件
        filtered_chunk = chunk[room_filter & time_filter]
        
        if len(filtered_chunk) > 0:
            filtered_data.append(filtered_chunk)
            total_filtered += len(filtered_chunk)
            print(f"  过滤后保留: {len(filtered_chunk):,} 行")
        
        total_processed += len(chunk)
        print(f"  累计处理: {total_processed:,} 行, 累计保留: {total_filtered:,} 行")
        
        # 可选：限制处理的块数以避免内存问题
        if chunk_num >= 20:  # 处理前21块数据应该足够
            print("已处理足够数据，停止读取")
            break
    
    if not filtered_data:
        print("错误: 没有找到符合条件的数据")
        return
    
    # 合并所有过滤后的数据
    print(f"\n合并 {len(filtered_data)} 个数据块...")
    raw_data = pd.concat(filtered_data, ignore_index=True)
    
    print(f"过滤后原始数据统计:")
    print(f"  总记录数: {len(raw_data):,}")
    print(f"  时间范围: {raw_data['Timeslot'].min()} 到 {raw_data['Timeslot'].max()}")
    print(f"  房间数: {raw_data['SpaceIdentifier'].nunique()}")
    print(f"  指标分布: {dict(raw_data['Metric'].value_counts())}")
    
    # 开始30分钟聚合
    print(f"\n开始30分钟聚合...")
    
    # 创建30分钟时间间隔
    raw_data['TimeInterval'] = raw_data['Timeslot'].apply(round_time_to_30min)
    
    # 转换数值列
    raw_data['Value'] = pd.to_numeric(raw_data['Value'], errors='coerce')
    
    # 按时间间隔、房间、指标聚合
    print("按30分钟间隔聚合数据...")
    aggregated = raw_data.groupby(['TimeInterval', 'SpaceIdentifier', 'Level', 'BuildingIdentifier', 'Metric']).agg({
        'Value': 'mean'  # 使用平均值聚合
    }).reset_index()
    
    # 重命名时间列
    aggregated = aggregated.rename(columns={'TimeInterval': 'Timeslot'})
    
    # 按时间和房间排序
    aggregated = aggregated.sort_values(['Timeslot', 'SpaceIdentifier', 'Metric'])
    
    print(f"\n=== 聚合结果统计 ===")
    print(f"聚合后数据量: {len(aggregated):,} 行")
    print(f"时间范围: {aggregated['Timeslot'].min()} 到 {aggregated['Timeslot'].max()}")
    print(f"房间数量: {aggregated['SpaceIdentifier'].nunique()}")
    print(f"指标分布:")
    metric_counts = aggregated['Metric'].value_counts()
    for metric, count in metric_counts.items():
        print(f"  {metric}: {count:,} 条")
    
    # 计算预期的数据量
    time_span = aggregated['Timeslot'].max() - aggregated['Timeslot'].min()
    expected_intervals = int(time_span.total_seconds() / (30 * 60)) + 1
    expected_total = expected_intervals * len(TARGET_ROOMS) * 4  # 4个指标
    
    print(f"\n数据完整性检查:")
    print(f"时间间隔数: {aggregated['Timeslot'].nunique()}")
    print(f"预期间隔数: {expected_intervals}")
    print(f"实际记录数: {len(aggregated):,}")
    print(f"预期记录数: {expected_total:,}")
    print(f"数据完整率: {len(aggregated)/expected_total*100:.1f}%")
    
    # 检查缺失值
    print(f"\n数据质量检查:")
    missing_values = aggregated['Value'].isna().sum()
    print(f"缺失值数量: {missing_values:,} ({missing_values/len(aggregated)*100:.2f}%)")
    
    # 移除缺失值行
    if missing_values > 0:
        print("移除缺失值...")
        aggregated = aggregated.dropna(subset=['Value'])
        print(f"移除缺失值后: {len(aggregated):,} 行")
    
    # 各指标数值范围
    print(f"\n各指标数值范围:")
    for metric in aggregated['Metric'].unique():
        metric_data = aggregated[aggregated['Metric'] == metric]['Value']
        if len(metric_data) > 0:
            print(f"  {metric}: {metric_data.min():.2f} ~ {metric_data.max():.2f} (均值: {metric_data.mean():.2f})")
    
    # 按房间统计
    print(f"\n按房间数据量统计:")
    room_counts = aggregated['SpaceIdentifier'].value_counts()
    for room, count in room_counts.items():
        print(f"  {room}: {count:,} 条")
    
    # 检查每个房间每个时间点的数据完整性
    print(f"\n检查各房间数据完整性:")
    for room in TARGET_ROOMS:
        room_data = aggregated[aggregated['SpaceIdentifier'] == room]
        room_metrics = room_data['Metric'].value_counts()
        
        print(f"  {room}: {len(room_data):,} 条")
        for metric in ['CO2', 'Temperature', 'Humidity', 'Occupancy']:
            count = room_metrics.get(metric, 0)
            print(f"    {metric}: {count}")
    
    # 保存聚合后的数据
    print(f"\n保存聚合数据到: {OUTPUT_FILE}")
    aggregated.to_csv(OUTPUT_FILE, index=False)
    
    # 验证保存的文件
    print(f"\n验证保存的文件...")
    saved_data = pd.read_csv(OUTPUT_FILE)
    print(f"保存文件行数: {len(saved_data):,}")
    print(f"保存文件列数: {len(saved_data.columns)}")
    
    file_size_mb = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
    print(f"文件大小: {file_size_mb:.2f} MB")
    
    # 显示样本数据
    print(f"\n样本数据（前10行）:")
    print(aggregated.head(10)[['BuildingIdentifier', 'SpaceIdentifier', 'Level', 'Timeslot', 'Metric', 'Value']])
    
    # 显示时间分布样本
    print(f"\n时间分布样本（前10个时间点）:")
    unique_times = sorted(aggregated['Timeslot'].unique())[:10]
    for time_point in unique_times:
        time_data = aggregated[aggregated['Timeslot'] == time_point]
        rooms_at_time = time_data['SpaceIdentifier'].nunique()
        metrics_at_time = time_data['Metric'].nunique()
        print(f"  {time_point}: {rooms_at_time}个房间, {metrics_at_time}种指标, {len(time_data)}条记录")
    
    print(f"\n=== 30分钟聚合完成 ===")
    print(f"聚合数据集已保存到: {OUTPUT_FILE}")
    print(f"包含 {len(TARGET_ROOMS)} 个房间，84天时间范围，30分钟间隔的聚合数据")
    
    return aggregated

def main():
    """主函数"""
    try:
        import os
        
        # 过滤并聚合数据
        aggregated_data = filter_and_aggregate_dataset()
        
        print(f"\n=== 最终统计 ===")
        print(f"30分钟聚合数据准备完成，可用于ETL管道测试")
        
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()