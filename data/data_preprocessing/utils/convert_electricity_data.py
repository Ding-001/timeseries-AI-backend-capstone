#!/usr/bin/env python3
"""
电力数据Excel转CSV转换脚本
将F21_C27_K17 Electricity data 2023_2025.xlsx转换为标准化的传感器数据CSV格式
用于模拟传感器数据发送
"""

import pandas as pd
import re
from datetime import datetime
import numpy as np

def extract_sensor_info(column_name):
    """从列名中提取传感器信息"""
    if column_name == 'Timestamp':
        return None, None, None
    
    # 解析列名格式: "C27.ID1304_C27#Real Energy Into the Load#kWh"
    # 或 "SUB11.ID0450_SUB11#Real Energy Into the Load#kWh"
    pattern = r'([^.]+)\.([^_]+)_([^#]+)#([^#]+)#(.+)'
    match = re.match(pattern, column_name)
    
    if match:
        prefix = match.group(1)
        sensor_id = match.group(2)
        location = match.group(3)
        sensor_type = match.group(4)
        unit = match.group(5)
        
        # 构建完整的传感器标识符
        full_sensor_id = f"{prefix}.{sensor_id}"
        
        return full_sensor_id, sensor_type, unit
    else:
        # 处理特殊格式或未知格式
        return column_name, "Unknown Sensor Type", "Unknown Unit"

def determine_building_from_sheet(sheet_name):
    """从工作表名确定建筑标识符"""
    if 'F21' in sheet_name:
        return 'F21'
    elif 'C27' in sheet_name:
        return 'C27'
    elif 'K17' in sheet_name:
        return 'K17'
    else:
        return 'Unknown'

def convert_electricity_excel_to_csv():
    """主转换函数"""
    excel_path = 'F21_C27_K17 Electricity data 2023_2025.xlsx'
    output_path = 'Electricity_Sensor_Data_2023_2025.csv'
    
    print("开始转换电力数据...")
    print(f"输入文件: {excel_path}")
    print(f"输出文件: {output_path}")
    
    # 读取Excel文件
    excel_file = pd.ExcelFile(excel_path)
    all_sheets = excel_file.sheet_names
    print(f"发现 {len(all_sheets)} 个工作表: {all_sheets}")
    
    all_data = []
    total_records = 0
    
    # 处理每个工作表
    for i, sheet_name in enumerate(all_sheets):
        print(f"\n处理工作表 {i+1}/{len(all_sheets)}: {sheet_name}")
        
        # 读取工作表数据
        df = pd.read_excel(excel_path, sheet_name=sheet_name)
        
        # 确定建筑标识符
        building_id = determine_building_from_sheet(sheet_name)
        
        # 获取时间列和传感器列
        timestamp_col = 'Timestamp'
        sensor_columns = [col for col in df.columns if col != timestamp_col]
        
        print(f"  建筑: {building_id}")
        print(f"  记录数: {len(df)}")
        print(f"  传感器数: {len(sensor_columns)}")
        
        # 转换为长表格式
        for sensor_col in sensor_columns:
            # 提取传感器信息
            sensor_id, sensor_type, unit = extract_sensor_info(sensor_col)
            
            if sensor_id is None:
                continue
                
            # 创建传感器数据记录
            sensor_data = pd.DataFrame({
                'BuildingIdentifier': building_id,
                'SensorIdentifier': sensor_id,
                'SensorType': sensor_type,
                'Timestamp': df[timestamp_col],
                'Value': df[sensor_col],
                'Unit': unit
            })
            
            # 过滤掉空值
            sensor_data = sensor_data.dropna(subset=['Value'])
            
            all_data.append(sensor_data)
            total_records += len(sensor_data)
            
            print(f"    传感器 {sensor_id}: {len(sensor_data)} 条有效记录")
    
    # 合并所有数据
    print(f"\n合并所有数据...")
    final_df = pd.concat(all_data, ignore_index=True)
    
    # 标准化时间格式
    print("标准化时间格式...")
    final_df['Timestamp'] = pd.to_datetime(final_df['Timestamp']).dt.strftime('%Y-%m-%dT%H:%M:%S')
    
    # 按时间和建筑排序
    final_df = final_df.sort_values(['Timestamp', 'BuildingIdentifier', 'SensorIdentifier'])
    
    # 保存CSV文件
    print(f"保存CSV文件: {output_path}")
    final_df.to_csv(output_path, index=False, encoding='utf-8')
    
    # 生成统计报告
    print(f"\n=== 转换完成统计 ===")
    print(f"总记录数: {len(final_df):,}")
    print(f"时间范围: {final_df['Timestamp'].min()} 到 {final_df['Timestamp'].max()}")
    print(f"建筑数: {final_df['BuildingIdentifier'].nunique()}")
    print(f"传感器数: {final_df['SensorIdentifier'].nunique()}")
    
    print(f"\n=== 各建筑统计 ===")
    for building in final_df['BuildingIdentifier'].unique():
        building_data = final_df[final_df['BuildingIdentifier'] == building]
        print(f"{building}: {len(building_data):,} 条记录, {building_data['SensorIdentifier'].nunique()} 个传感器")
    
    print(f"\n=== 传感器类型统计 ===")
    type_counts = final_df['SensorType'].value_counts()
    for sensor_type, count in type_counts.items():
        print(f"{sensor_type}: {count:,} 条记录")
    
    # 数据质量检查
    print(f"\n=== 数据质量检查 ===")
    null_values = final_df['Value'].isnull().sum()
    print(f"空值数量: {null_values}")
    print(f"数值范围: {final_df['Value'].min():.2f} - {final_df['Value'].max():.2f}")
    
    print(f"\n✅ 转换完成！CSV文件已保存到: {output_path}")
    return output_path

if __name__ == "__main__":
    convert_electricity_excel_to_csv()