"""
ETL模块配置设置
"""
import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """ETL模块配置"""
    
    # 数据库配置 (使用项目现有的数据库)
    DATABASE_URL: str = "postgresql://postgres:changethis@localhost:5433/app"
    
    # Kafka配置 (使用项目现有的Kafka服务)
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC: str = "iaq_stream_v2"  # 新的topic，避免冲突
    KAFKA_GROUP_ID: str = "etl_consumer_group_v3"
    KAFKA_BATCH_SIZE: int = 100  # 恢复正常批次大小
    KAFKA_TIMEOUT_MS: int = 30000
    
    # ETL配置
    ETL_BATCH_SIZE: int = 100  # 恢复正常批次大小
    ETL_INTERVAL_SECONDS: int = 30  # 30秒间隔，正常处理
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # 数据源配置
    DATA_ROOT_PATH: str = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set"
    IAQ_DATA_FILE: str = "C27_2025_IAQ_data_final_long.csv"
    ELECTRICITY_DATA_FILE: str = "Electricity_Sensor_Data_2023_2025.csv"
    
    # 数据验证配置
    MAX_CO2_VALUE: float = 5000.0
    MIN_CO2_VALUE: float = 300.0
    MAX_HUMIDITY_VALUE: float = 100.0
    MIN_HUMIDITY_VALUE: float = 0.0
    MAX_TEMP_VALUE: float = 50.0
    MIN_TEMP_VALUE: float = -10.0
    
    # 新表名配置（避免与现有表冲突）
    IAQ_FACT_TABLE: str = "iaq_fact_v2"
    IAQ_WIDE_TABLE: str = "iaq_wide_v2"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 全局设置实例
settings = Settings()