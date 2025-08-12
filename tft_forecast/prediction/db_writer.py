#!/usr/bin/env python3
"""
Database writing module
Responsible for creating prediction tables and writing prediction results
"""

import os
import sys
import logging
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.data_config import DATABASE_CONFIG

logger = logging.getLogger(__name__)

class PredictionDBWriter:
    """Prediction results database writer"""
    
    def __init__(self):
        """Initialize database writer"""
        self.db_config = DATABASE_CONFIG
        self.engine = self._create_engine()
        self.prediction_table = self.db_config.get('prediction_table', 'iaq_predictions_v2')
        
        logger.info("Prediction database writer initialization completed")
        logger.info(f"   Database: {self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}")
        logger.info(f"   Prediction table: {self.prediction_table}")
    
    def _create_engine(self):
        """Create database engine"""
        connection_string = (
            f"postgresql://{self.db_config['user']}:{self.db_config['password']}"
            f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
        )
        return create_engine(connection_string, future=True)
    
    def create_prediction_table(self) -> bool:
        """Create prediction table (if not exists)"""
        logger.info(f"Checking/creating prediction table: {self.prediction_table}")
        
        # 检查表是否存在
        check_query = f"""
        SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_name = '{self.prediction_table}'
        );
        """
        
        try:
            with self.engine.connect() as connection:
                result = connection.execute(text(check_query))
                table_exists = result.fetchone()[0]
                
                if table_exists:
                    logger.info(f"Prediction table '{self.prediction_table}' already exists")
                    return True
                
                # 创建预测表
                logger.info(f"Creating prediction table '{self.prediction_table}'...")
                
                create_table_sql = f"""
                CREATE TABLE {self.prediction_table} (
                    id SERIAL PRIMARY KEY,
                    timeslot TIMESTAMP NOT NULL,
                    space_identifier VARCHAR(50) NOT NULL,
                    level VARCHAR(10),
                    building_identifier VARCHAR(50),
                    co2 NUMERIC(10, 2),
                    humidity NUMERIC(10, 2),
                    temperature NUMERIC(10, 2),
                    occupancy NUMERIC(10, 2),
                    year INTEGER,
                    month INTEGER,
                    day INTEGER,
                    hour INTEGER,
                    minute INTEGER,
                    day_of_week INTEGER,
                    is_weekend BOOLEAN,
                    academic_term VARCHAR(20),
                    academic_week INTEGER,
                    is_study_break BOOLEAN,
                    is_exam_period BOOLEAN,
                    academic_event VARCHAR(200),
                    is_public_holiday BOOLEAN,
                    holiday_name VARCHAR(100),
                    is_nsw_school_holiday BOOLEAN,
                    outdoor_temperature NUMERIC(5, 2),
                    outdoor_humidity NUMERIC(5, 2),
                    outdoor_co2 NUMERIC(10, 2),
                    weather_condition VARCHAR(50),
                    wind_speed NUMERIC(5, 2),
                    atmospheric_pressure NUMERIC(6, 2),
                    uv_index NUMERIC(3, 1),
                    temp_indoor_outdoor_diff NUMERIC(5, 2),
                    humidity_indoor_outdoor_diff NUMERIC(5, 2),
                    co2_indoor_outdoor_diff NUMERIC(10, 2),
                    time_of_day_category VARCHAR(20),
                    occupancy_category VARCHAR(20),
                    source VARCHAR(50),
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    -- 预测元数据
                    prediction_date TIMESTAMP NOT NULL,
                    prediction_horizon_hours INTEGER NOT NULL
                );
                """
                
                connection.execute(text(create_table_sql))
                connection.commit()
                
                # 创建索引
                indexes = [
                    f"CREATE INDEX idx_predictions_timeslot ON {self.prediction_table}(timeslot);",
                    f"CREATE INDEX idx_predictions_space ON {self.prediction_table}(space_identifier);",
                    f"CREATE INDEX idx_predictions_date ON {self.prediction_table}(prediction_date);",
                    f"CREATE INDEX idx_predictions_space_time ON {self.prediction_table}(space_identifier, timeslot);"
                ]
                
                for index_sql in indexes:
                    connection.execute(text(index_sql))
                
                connection.commit()
                logger.info(f"Prediction table '{self.prediction_table}' created successfully")
                return True
                
        except SQLAlchemyError as e:
            logger.error(f"Failed to create prediction table: {e}")
            return False
    
    def clear_predictions(self) -> bool:
        """清空现有预测数据（覆盖策略）"""
        logger.info(f"Clearing prediction table '{self.prediction_table}'...")
        
        try:
            with self.engine.connect() as connection:
                delete_sql = f"DELETE FROM {self.prediction_table}"
                result = connection.execute(text(delete_sql))
                connection.commit()
                
                deleted_rows = result.rowcount
                logger.info(f"Deleted {deleted_rows} rows of old prediction data")
                return True
                
        except SQLAlchemyError as e:
            logger.error(f"Failed to clear prediction table: {e}")
            return False
    
    def write_predictions(self, 
                         predictions_df: pd.DataFrame,
                         prediction_date: datetime,
                         prediction_horizon_hours: int = 168,
                         clear_existing: bool = True) -> bool:
        """
        写入预测结果到数据库
        
        Args:
            predictions_df: 预测结果DataFrame
            prediction_date: 预测生成时间
            prediction_horizon_hours: 预测时间跨度（小时）
            clear_existing: 是否清空现有数据
        
        Returns:
            bool: 写入是否成功
        """
        logger.info(f"Starting to write prediction results...")
        logger.info(f"   Prediction data volume: {len(predictions_df)}")
        logger.info(f"   Prediction time: {prediction_date}")
        logger.info(f"   Prediction span: {prediction_horizon_hours} hours")
        
        try:
            # 1. 确保预测表存在
            if not self.create_prediction_table():
                return False
            
            # 2. 清空现有数据（如果需要）
            if clear_existing:
                if not self.clear_predictions():
                    return False
            
            # 3. 准备数据
            df_to_write = predictions_df.copy()
            
            # 添加预测元数据
            df_to_write['prediction_date'] = prediction_date
            df_to_write['prediction_horizon_hours'] = prediction_horizon_hours
            df_to_write['source'] = 'TFT_prediction'
            df_to_write['created_at'] = datetime.now()
            df_to_write['updated_at'] = datetime.now()
            
            # 确保包含所有必需字段
            expected_columns = ['timeslot', 'space_identifier', 'level', 'building_identifier', 
                              'co2', 'temperature', 'humidity', 'occupancy', 'prediction_date', 
                              'prediction_horizon_hours', 'source', 'created_at', 'updated_at']
            
            # 只保留存在的列
            available_columns = [col for col in expected_columns if col in df_to_write.columns]
            df_to_write = df_to_write[available_columns]
            
            # 调试信息：打印DataFrame列信息
            logger.info(f"DataFrame shape: {df_to_write.shape}")
            logger.info(f"DataFrame columns: {list(df_to_write.columns)}")
            
            # 4. 写入数据库
            logger.info(f"Writing {len(df_to_write)} prediction records...")
            
            df_to_write.to_sql(
                self.prediction_table,
                self.engine,
                if_exists='append',
                index=False,
                method='multi',
                chunksize=1000
            )
            
            logger.info("Prediction results written successfully")
            
            # 5. 验证写入结果
            with self.engine.connect() as connection:
                count_query = f"SELECT COUNT(*) as count FROM {self.prediction_table}"
                result = connection.execute(text(count_query))
                total_count = result.fetchone()[0]
                
                logger.info(f"Prediction table current record count: {total_count}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to write prediction results: {e}")
            return False
    
    def get_prediction_summary(self) -> Dict[str, Any]:
        """获取预测表摘要信息"""
        try:
            with self.engine.connect() as connection:
                # 基本统计
                basic_stats_query = f"""
                SELECT 
                    COUNT(*) as total_records,
                    COUNT(DISTINCT space_identifier) as unique_spaces,
                    MIN(timeslot) as earliest_prediction,
                    MAX(timeslot) as latest_prediction,
                    MAX(prediction_date) as last_prediction_date
                FROM {self.prediction_table}
                """
                
                basic_result = connection.execute(text(basic_stats_query))
                basic_stats = dict(basic_result.fetchone()._mapping)
                
                # 按房间统计
                space_stats_query = f"""
                SELECT 
                    space_identifier,
                    COUNT(*) as record_count,
                    MIN(timeslot) as first_time,
                    MAX(timeslot) as last_time
                FROM {self.prediction_table}
                GROUP BY space_identifier
                ORDER BY space_identifier
                """
                
                space_result = connection.execute(text(space_stats_query))
                space_stats = [dict(row._mapping) for row in space_result.fetchall()]
                
                return {
                    'basic_stats': basic_stats,
                    'space_stats': space_stats
                }
                
        except Exception as e:
            logger.error(f"Failed to get prediction summary: {e}")
            return {}
    
    def __del__(self):
        """清理资源"""
        if hasattr(self, 'engine'):
            self.engine.dispose()

# 测试函数
def test_db_writer():
    """测试数据库写入器"""
    logging.basicConfig(level=logging.INFO)
    
    writer = PredictionDBWriter()
    
    # 测试创建表
    success = writer.create_prediction_table()
    print(f"Create table: {'successful' if success else 'failed'}")
    
    # 获取摘要
    summary = writer.get_prediction_summary()
    if summary:
        print("\\nPrediction table summary:")
        print(f"Basic statistics: {summary.get('basic_stats', {})}")

if __name__ == "__main__":
    test_db_writer()