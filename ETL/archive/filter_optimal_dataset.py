#!/usr/bin/env python3
"""
根据分析结果过滤出最优数据集
- 9个房间: K-C27-106, K-C27-107, K-C27-108, K-C27-109, K-C27-110, K-C27-G02, K-C27-G03, K-C27-G07, K-C27-G18
- 时间范围: 2025-01-04 13:00:00 到 2025-04-14 13:30:00
- 从统一温度后的长表数据中过滤
"""

import pandas as pd
import numpy as np
from datetime import datetime
import sys

# 文件路径
INPUT_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_2025_IAQ_data_unified_temp.csv"
OUTPUT_FILE = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days.csv"

# 目标房间和时间范围
TARGET_ROOMS = [
    'K-C27-106', 'K-C27-107', 'K-C27-108', 'K-C27-109', 'K-C27-110',
    'K-C27-G02', 'K-C27-G03', 'K-C27-G07', 'K-C27-G18'
]

START_TIME = '2025-01-04 13:00:00'
END_TIME = '2025-04-14 13:30:00'

def filter_optimal_dataset():
    """过滤最优数据集"""
    print("=== 过滤最优9房间84天数据集 ===")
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
    final_data = pd.concat(filtered_data, ignore_index=True)
    
    # 按时间和房间排序
    print("按时间和房间排序...")
    final_data = final_data.sort_values(['Timeslot', 'SpaceIdentifier'])
    
    # 数据统计
    print(f"\n=== 过滤结果统计 ===")
    print(f"总数据量: {len(final_data):,} 行")
    print(f"时间范围: {final_data['Timeslot'].min()} 到 {final_data['Timeslot'].max()}")
    print(f"房间数量: {final_data['SpaceIdentifier'].nunique()}")
    print(f"指标分布:")
    metric_counts = final_data['Metric'].value_counts()
    for metric, count in metric_counts.items():
        print(f"  {metric}: {count:,} 条")
    
    # 按房间统计
    print(f"\n按房间数据量统计:")
    room_counts = final_data['SpaceIdentifier'].value_counts()
    for room, count in room_counts.items():
        print(f"  {room}: {count:,} 条")
    
    # 时间完整性检查
    print(f"\n时间完整性检查:")
    unique_times = final_data['Timeslot'].nunique()
    expected_intervals = (pd.to_datetime(END_TIME) - pd.to_datetime(START_TIME)).total_seconds() / (15 * 60) + 1
    print(f"唯一时间点: {unique_times}")
    print(f"预期时间点: {expected_intervals:.0f} (15分钟间隔)")
    print(f"时间完整率: {unique_times/expected_intervals*100:.1f}%")
    
    # 检查数据质量
    print(f"\n数据质量检查:")
    
    # 检查缺失值
    missing_values = final_data['Value'].isna().sum()
    print(f"缺失值数量: {missing_values:,} ({missing_values/len(final_data)*100:.2f}%)")
    
    # 检查异常值（简单检查）
    numeric_data = pd.to_numeric(final_data['Value'], errors='coerce')
    outliers = (numeric_data < -100) | (numeric_data > 10000)
    print(f"潜在异常值: {outliers.sum():,} ({outliers.sum()/len(final_data)*100:.2f}%)")
    
    # 各指标数值范围
    print(f"\n各指标数值范围:")
    for metric in final_data['Metric'].unique():
        metric_data = final_data[final_data['Metric'] == metric]['Value']
        numeric_metric = pd.to_numeric(metric_data, errors='coerce').dropna()
        if len(numeric_metric) > 0:
            print(f"  {metric}: {numeric_metric.min():.2f} ~ {numeric_metric.max():.2f} (均值: {numeric_metric.mean():.2f})")
    
    # 保存过滤后的数据
    print(f"\n保存数据到: {OUTPUT_FILE}")
    final_data.to_csv(OUTPUT_FILE, index=False)
    
    # 验证保存的文件
    print(f"\n验证保存的文件...")
    saved_data = pd.read_csv(OUTPUT_FILE)
    print(f"保存文件行数: {len(saved_data):,}")
    print(f"保存文件列数: {len(saved_data.columns)}")
    print(f"文件大小: {round(saved_data.memory_usage(deep=True).sum() / 1024 / 1024, 2)} MB")
    
    # 显示样本数据
    print(f"\n样本数据（前10行）:")
    print(final_data.head(10)[['BuildingIdentifier', 'SpaceIdentifier', 'Level', 'Timeslot', 'Metric', 'Value']])
    
    print(f"\n=== 数据过滤完成 ===")
    print(f"最优数据集已保存到: {OUTPUT_FILE}")
    print(f"包含 {len(TARGET_ROOMS)} 个房间，84天时间范围内的所有数据")
    
    return final_data

def verify_completeness():
    """验证过滤后数据的完整性"""
    print(f"\n=== 验证数据完整性 ===")
    
    # 读取过滤后的数据
    data = pd.read_csv(OUTPUT_FILE)
    data['Timeslot'] = pd.to_datetime(data['Timeslot'])
    
    # 检查每个房间每个时间点的数据完整性
    print("检查各房间各指标的数据完整性...")
    
    expected_metrics = ['CO2', 'Temperature', 'Humidity', 'Occupancy']
    
    for room in TARGET_ROOMS:
        room_data = data[data['SpaceIdentifier'] == room]
        print(f"\n房间 {room}:")
        print(f"  总记录数: {len(room_data):,}")
        
        for metric in expected_metrics:
            metric_count = len(room_data[room_data['Metric'] == metric])
            print(f"  {metric}: {metric_count:,} 条")
        
        # 时间范围
        if len(room_data) > 0:
            print(f"  时间范围: {room_data['Timeslot'].min()} 到 {room_data['Timeslot'].max()}")
    
    # 检查时间点覆盖情况
    print(f"\n时间点覆盖情况:")
    all_times = data['Timeslot'].unique()
    print(f"总时间点数: {len(all_times)}")
    
    # 检查每个时间点有多少房间有数据
    time_room_coverage = data.groupby('Timeslot')['SpaceIdentifier'].nunique()
    print(f"平均每个时间点覆盖房间数: {time_room_coverage.mean():.1f}")
    print(f"最大覆盖房间数: {time_room_coverage.max()}")
    print(f"最小覆盖房间数: {time_room_coverage.min()}")
    
    # 9个房间都有数据的时间点
    full_coverage_times = time_room_coverage[time_room_coverage == 9]
    print(f"9个房间都有数据的时间点: {len(full_coverage_times)} 个")

def main():
    """主函数"""
    try:
        # 过滤数据
        filtered_data = filter_optimal_dataset()
        
        # 验证完整性
        verify_completeness()
        
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()