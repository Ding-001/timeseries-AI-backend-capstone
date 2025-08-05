"""
数据处理配置文件
基于PostgreSQL宽表的特征配置
"""

import os

# 特征配置 - 基于iaq_wide_v2表的39个字段
FEATURE_CONFIG = {
    # 目标变量 (4个)
    "target_columns": ["co2", "temperature", "humidity", "occupancy"],
    
    # 时间特征 (作为known_reals - 预测时已知)
    "time_features": [
        "hour", "minute", "day_of_week", "is_weekend"
    ],
    
    # 学术日历特征 (作为known_categoricals - 预测时已知)
    "academic_features": [
        "academic_term",        # term1/term2/summer/break
        "academic_event",       # exam/study_break/normal
    ],
    
    # 节假日特征 (作为known_categoricals - 预测时已知)
    "holiday_features": [
        "is_public_holiday",    # boolean转为categorical
        "is_nsw_school_holiday", # boolean转为categorical
    ],
    
    # 天气特征 (作为known_reals - 预测时可通过天气预报获得)
    "weather_features": [
        "outdoor_temperature", "outdoor_humidity", "outdoor_co2",
        "wind_speed", "atmospheric_pressure", "uv_index"
    ],
    
    # 静态特征 (不随时间变化)
    "static_features": [
        "space_identifier", "level", "building_identifier"
    ],
    
    # 可选的衍生特征
    "derived_features": [
        "temp_indoor_outdoor_diff",
        "humidity_indoor_outdoor_diff", 
        "co2_indoor_outdoor_diff"
    ]
}

# 数据库配置
DATABASE_CONFIG = {
    "host": os.getenv("POSTGRES_SERVER", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", 5432)),
    "database": os.getenv("POSTGRES_DB", "app"), 
    "user": os.getenv("POSTGRES_USER", "postgres"),
    "password": os.getenv("POSTGRES_PASSWORD", "changethis"),
    "table_name": "iaq_wide_v2",
    "prediction_table": "iaq_predictions_v2"
}

# 数据质量检查配置
QUALITY_CONFIG = {
    "missing_threshold": 0.05,  # 缺失值比例阈值
    "outlier_method": "iqr",    # 异常值检测方法
    "outlier_threshold": 3.0,   # 异常值阈值
    
    # 数据范围检查
    "value_ranges": {
        "co2": (300, 2000),
        "temperature": (15, 30),
        "humidity": (20, 90),
        "occupancy": (0, 100)
    },
    
    # 时间连续性检查
    "time_gap_threshold": 2,    # 允许的最大时间间隔(小时)
    "min_sequence_length": 1440, # 最小序列长度(小时)
}