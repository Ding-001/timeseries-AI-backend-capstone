import os
import sys
import subprocess
import warnings
import tempfile
import pandas as pd
from typing import Optional

warnings.filterwarnings("ignore")

def preprocess_excel_optimized(file_path: str) -> Optional[pd.DataFrame]:
    """
    优化版本的Excel预处理函数
    - 减少多进程开销
    - 简化流程
    - 添加错误处理和超时
    """
    print(f"🔄 开始处理Excel文件: {file_path}")
    
    try:
        # 直接读取Excel文件，不使用多进程
        excel_file = pd.ExcelFile(file_path)
        sheet_names = ["CO2", "Humidity", "Occupancy", "Temp1", "Temp2"]
        
        print(f"📄 可用的Sheet: {excel_file.sheet_names}")
        
        processed_data = {}
        
        # 逐个处理sheet，避免多进程开销
        for sheet_name in sheet_names:
            if sheet_name not in excel_file.sheet_names:
                print(f"⚠️ Sheet '{sheet_name}' 不存在，跳过")
                continue
                
            print(f"📊 处理Sheet: {sheet_name}")
            
            try:
                # 直接读取sheet
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                
                if df.empty:
                    print(f"⚠️ Sheet '{sheet_name}' 为空，跳过")
                    continue
                
                # 简化的清洗处理
                df = process_sheet_optimized(df, sheet_name)
                
                if df is not None and not df.empty:
                    processed_data[sheet_name] = df
                    print(f"✅ Sheet '{sheet_name}' 处理完成: {len(df)} 条记录")
                else:
                    print(f"⚠️ Sheet '{sheet_name}' 处理后为空")
                    
            except Exception as e:
                print(f"❌ 处理Sheet '{sheet_name}' 失败: {e}")
                continue
        
        if not processed_data:
            print("❌ 没有成功处理的Sheet")
            return None
        
        # 合并为长表
        print("🔗 合并数据为长表格式...")
        long_df = merge_to_long_format(processed_data)
        
        if long_df is not None and not long_df.empty:
            print(f"✅ 预处理完成: {len(long_df)} 条记录")
            return long_df
        else:
            print("❌ 合并后数据为空")
            return None
            
    except Exception as e:
        print(f"❌ Excel文件处理失败: {e}")
        return None

def process_sheet_optimized(df: pd.DataFrame, sheet_name: str) -> Optional[pd.DataFrame]:
    """优化的单Sheet处理函数"""
    try:
        df = df.copy()
        
        # 删除不需要的列
        if "BuildingIdentifier" in df.columns:
            df = df.drop(columns=["BuildingIdentifier"])
        
        # 时间处理 - 简化版本
        if "Timeslot" in df.columns:
            try:
                df["Timeslot"] = pd.to_datetime(df["Timeslot"], utc=True)
                df["Timeslot"] = df["Timeslot"].dt.tz_convert("Australia/Sydney")
            except Exception as e:
                print(f"⚠️ 时间转换失败: {e}")
                return None
        
        # 数据清洗 - 简化版本
        df = clean_sheet_optimized(df, sheet_name)
        
        # Level提取 - 优化版本
        if "SpaceIdentifier" in df.columns and "Level" not in df.columns:
            df["Level"] = extract_level_optimized(df["SpaceIdentifier"])
        
        # 过滤空值
        essential_columns = ["Timeslot", "SpaceIdentifier"]
        df = df.dropna(subset=essential_columns)
        
        return df
        
    except Exception as e:
        print(f"❌ Sheet处理异常: {e}")
        return None

def clean_sheet_optimized(df: pd.DataFrame, sheet_name: str) -> pd.DataFrame:
    """优化的数据清洗函数"""
    df = df.copy()
    
    try:
        if sheet_name == "CO2":
            value_col = "PropertyValue"
            df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
            # 简单的范围过滤，不使用复杂的median填充
            df[value_col] = df[value_col].where((df[value_col] >= 300) & (df[value_col] <= 1200))
            
        elif sheet_name == "Humidity":
            value_col = "PropertyValue"
            df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
            df[value_col] = df[value_col].where((df[value_col] >= 5) & (df[value_col] <= 95))
            
        elif sheet_name in ["Temp1", "Temp2"]:
            value_col = "PropertyValue"
            df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
            df[value_col] = df[value_col].where((df[value_col] >= 0) & (df[value_col] <= 40))
            
        elif sheet_name == "Occupancy":
            value_col = "Percentage Full"
            df[value_col] = pd.to_numeric(df[value_col], errors='coerce')
            df[value_col] = df[value_col].fillna(0)
            
    except Exception as e:
        print(f"⚠️ 清洗Sheet '{sheet_name}' 时出错: {e}")
    
    return df

def extract_level_optimized(space_ids: pd.Series) -> pd.Series:
    """优化的Level提取函数 - 完全向量化"""
    try:
        # 分割字符串
        split_result = space_ids.str.split("-", expand=True)
        
        if split_result.shape[1] < 3:
            # 如果分割结果不足3列，返回Unknown
            return pd.Series(["Unknown"] * len(space_ids), index=space_ids.index)
        
        # 获取第三部分 (房间号部分)
        room_part = split_result[2].fillna("")
        
        # 向量化条件判断
        conditions = [
            room_part.str.startswith("LG"),
            room_part.str.startswith("G") & ~room_part.str.startswith("LG"),
            room_part.str.startswith("L") & (room_part.str.len() > 1),
            room_part.str[0].str.isdigit()
        ]
        
        choices = [
            "LG",
            "G", 
            room_part,
            "L" + room_part.str[0]
        ]
        
        result = pd.Series(["Unknown"] * len(space_ids), index=space_ids.index)
        
        # 逐个应用条件，避免复杂的嵌套np.where
        for condition, choice in zip(conditions, choices):
            result = result.where(~condition, choice)
        
        return result
        
    except Exception as e:
        print(f"⚠️ Level提取失败: {e}")
        return pd.Series(["Unknown"] * len(space_ids), index=space_ids.index)

def merge_to_long_format(processed_data: dict) -> Optional[pd.DataFrame]:
    """合并为长表格式"""
    try:
        long_df_list = []
        
        for sheet_name, df in processed_data.items():
            if df.empty:
                continue
                
            # 确定值列名
            if sheet_name == "Occupancy":
                value_col = "Percentage Full"
            else:
                value_col = "PropertyValue"
            
            if value_col not in df.columns:
                print(f"⚠️ Sheet '{sheet_name}' 缺少值列 '{value_col}'")
                continue
            
            # 选择必要的列
            required_cols = ["Timeslot", "SpaceIdentifier", "Level", value_col]
            available_cols = [col for col in required_cols if col in df.columns]
            
            if len(available_cols) < 3:  # 至少需要时间、空间、值
                print(f"⚠️ Sheet '{sheet_name}' 缺少必要列")
                continue
            
            temp_df = df[available_cols].copy()
            temp_df = temp_df.rename(columns={value_col: "Value"})
            temp_df["Metric"] = sheet_name
            
            # 过滤空值
            temp_df = temp_df.dropna(subset=["Timeslot", "SpaceIdentifier", "Value"])
            
            if not temp_df.empty:
                long_df_list.append(temp_df)
        
        if not long_df_list:
            return None
        
        # 合并所有DataFrame
        merged_df = pd.concat(long_df_list, ignore_index=True)
        
        # 排序
        merged_df = merged_df.sort_values(
            ["Timeslot", "SpaceIdentifier", "Metric"]
        ).reset_index(drop=True)
        
        return merged_df
        
    except Exception as e:
        print(f"❌ 合并长表失败: {e}")
        return None

# 向后兼容的接口
def preprocess_excel(file_path: str) -> pd.DataFrame:
    """向后兼容的接口，调用优化版本"""
    return preprocess_excel_optimized(file_path)