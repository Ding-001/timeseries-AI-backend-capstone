# 时区转换工具函数

import datetime
from typing import List, Dict, Any, Optional
import pytz

def convert_utc_to_sydney(utc_dt: datetime.datetime) -> datetime.datetime:
    """
    将UTC时间转换为悉尼时间
    
    Args:
        utc_dt: UTC时间的datetime对象
        
    Returns:
        转换后的悉尼时间datetime对象
    """
    if utc_dt is None:
        return None
    
    # 设置时区信息
    sydney_tz = pytz.timezone('Australia/Sydney')
    utc_tz = pytz.UTC
    
    # 如果输入的datetime没有时区信息，假设它是UTC
    if utc_dt.tzinfo is None:
        utc_dt = utc_tz.localize(utc_dt)
    elif utc_dt.tzinfo != utc_tz:
        # 如果有其他时区信息，先转换为UTC
        utc_dt = utc_dt.astimezone(utc_tz)
    
    # 转换为悉尼时间
    sydney_dt = utc_dt.astimezone(sydney_tz)
    return sydney_dt


def format_sydney_time(sydney_dt: datetime.datetime) -> str:
    """
    将悉尼时间格式化为用户友好的字符串
    
    Args:
        sydney_dt: 悉尼时间的datetime对象
        
    Returns:
        格式化的时间字符串
    """
    if sydney_dt is None:
        return "N/A"
    
    # 格式化为: 2025-01-01 00:15:00 AEDT
    return sydney_dt.strftime('%Y-%m-%d %H:%M:%S %Z')


def process_sql_result_timezone(sql_result: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    处理SQL查询结果，将所有时间字段转换为悉尼时间
    
    Args:
        sql_result: SQL查询结果列表
        
    Returns:
        处理后的结果列表，时间字段转换为悉尼时间字符串
    """
    if not sql_result:
        return sql_result
    
    processed_result = []
    
    for row in sql_result:
        processed_row = {}
        
        for key, value in row.items():
            # 检查是否为时间字段
            if key in ['ts', 'created_at', 'timeslot'] and isinstance(value, datetime.datetime):
                # 转换为悉尼时间并格式化为字符串
                sydney_time = convert_utc_to_sydney(value)
                processed_row[key] = format_sydney_time(sydney_time)
            else:
                # 非时间字段保持原样
                processed_row[key] = value
        
        processed_result.append(processed_row)
    
    return processed_result