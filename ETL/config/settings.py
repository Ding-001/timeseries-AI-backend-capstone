"""ETL module configuration settings"""
import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """ETL module configuration"""

    # database configuration (using the existing database in the project)
    DATABASE_URL: str = "postgresql://postgres:changethis@db:5432/app"

    # Kafka configuration (using the existing Kafka service in the project)
    KAFKA_BOOTSTRAP_SERVERS: str = "kafka:29092"
    KAFKA_TOPIC: str = "iaq_stream_v2"  # new topic to avoid conflicts
    KAFKA_GROUP_ID: str = "etl_consumer_group_v3"
    KAFKA_BATCH_SIZE: int = 100  # back to normal batch size
    KAFKA_TIMEOUT_MS: int = 30000

    # ETL configuration
    ETL_BATCH_SIZE: int = 100  # back to normal batch size
    ETL_INTERVAL_SECONDS: int = 30  # 30 seconds interval, normal processing

    # logging configuration
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # data source configuration
    DATA_ROOT_PATH: str = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set"
    IAQ_DATA_FILE: str = "C27_2025_IAQ_data_final_long.csv"
    ELECTRICITY_DATA_FILE: str = "Electricity_Sensor_Data_2023_2025.csv"

    # data validation configuration
    MAX_CO2_VALUE: float = 5000.0
    MIN_CO2_VALUE: float = 300.0
    MAX_HUMIDITY_VALUE: float = 100.0
    MIN_HUMIDITY_VALUE: float = 0.0
    MAX_TEMP_VALUE: float = 50.0
    MIN_TEMP_VALUE: float = -10.0

    # new table name configuration (to avoid conflicts with existing tables)
    IAQ_FACT_TABLE: str = "iaq_fact_v2"
    IAQ_WIDE_TABLE: str = "iaq_wide_v2"

    class Config:
        env_file = ".env"
        case_sensitive = True


# global settings instance
settings = Settings()
