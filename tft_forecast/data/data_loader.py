"""
PostgreSQL数据加载器
从iaq_wide_v2表加载训练数据
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta
import logging
from typing import Optional, Tuple, Dict, Any
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.data_config import DATABASE_CONFIG, FEATURE_CONFIG, QUALITY_CONFIG

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IAQDataLoader:
    """IAQ数据加载器 - 从PostgreSQL宽表加载数据"""
    
    def __init__(self, db_config: Dict[str, Any] = None):
        """
        初始化数据加载器
        
        Args:
            db_config: 数据库配置，如果None则使用默认配置
        """
        self.db_config = db_config or DATABASE_CONFIG
        self.feature_config = FEATURE_CONFIG
        self.quality_config = QUALITY_CONFIG
        
        # 创建数据库连接
        self.engine = self._create_engine()
        
        # 合并所有特征列
        self.all_features = self._get_all_feature_columns()
        
        logger.info(f"IAQ data loader initialized successfully")
        logger.info(f"   数据库: {self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}")
        logger.info(f"   表名: {self.db_config['table_name']}")
        logger.info(f"   特征数量: {len(self.all_features)}")
    
    def _create_engine(self):
        """创建数据库连接引擎"""
        connection_string = (
            f"postgresql://{self.db_config['user']}:{self.db_config['password']}"
            f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
        )
        return create_engine(connection_string, future=True)
    
    def _get_all_feature_columns(self) -> list:
        """获取所有需要的特征列"""
        all_columns = []
        
        # 基础列
        all_columns.extend(['id', 'timeslot', 'space_identifier', 'level', 'building_identifier'])
        
        # 目标变量
        all_columns.extend(self.feature_config['target_columns'])
        
        # 时间特征
        all_columns.extend(self.feature_config['time_features'])
        
        # 学术特征
        all_columns.extend(self.feature_config['academic_features'])
        
        # 节假日特征
        all_columns.extend(self.feature_config['holiday_features'])
        
        # 天气特征
        all_columns.extend(self.feature_config['weather_features'])
        
        # 衍生特征（可选）
        if 'derived_features' in self.feature_config:
            all_columns.extend(self.feature_config['derived_features'])
        
        return all_columns
    
    def _get_smart_time_range(self, days: int) -> Tuple[str, str]:
        """
        智能选择时间范围：优先使用最近N天，如果数据不足则使用数据库全部范围
        
        Args:
            days: 期望的天数
            
        Returns:
            Tuple[str, str]: (WHERE子句, 描述文本)
        """
        try:
            # 首先尝试最近N天的查询
            recent_query = f"SELECT COUNT(*) as count FROM {self.db_config['table_name']} WHERE timeslot >= NOW() - INTERVAL '{days} days'"
            
            with self.engine.connect() as connection:
                recent_count = pd.read_sql_query(text(recent_query), connection).iloc[0]['count']
            
            # 设置最小记录数阈值（基于90天完整数据的合理期望）
            # 90天 × 24小时 × 2条记录/小时 × 9个房间 × 0.8(容忍20%缺失)
            expected_records_per_room = days * 24 * 2  # 每个房间每天48条记录
            
            # 获取实际房间数量
            room_count_query = f"SELECT COUNT(DISTINCT space_identifier) as room_count FROM {self.db_config['table_name']}"
            with self.engine.connect() as connection:
                actual_room_count = pd.read_sql_query(text(room_count_query), connection).iloc[0]['room_count']
            
            # 计算合理阈值：期望记录数 × 实际房间数 × 容忍率
            min_records_threshold = int(expected_records_per_room * actual_room_count * 0.8)
            
            if recent_count >= min_records_threshold:
                # 最近N天数据足够，使用最近N天
                where_clause = f"WHERE timeslot >= NOW() - INTERVAL '{days} days'"
                description = f"最近{days}天 (数据量: {recent_count})"
                logger.info(f"   Recent {days} days data sufficient: {recent_count} records")
            else:
                # 最近N天数据不足，使用数据库全部范围
                time_range_query = f"""
                SELECT 
                    MIN(timeslot) as min_time,
                    MAX(timeslot) as max_time,
                    COUNT(*) as total_count
                FROM {self.db_config['table_name']}
                """
                
                with self.engine.connect() as connection:
                    time_info = pd.read_sql_query(text(time_range_query), connection).iloc[0]
                
                where_clause = f"WHERE timeslot >= '{time_info['min_time']}' AND timeslot <= '{time_info['max_time']}'"
                description = f"全部数据范围 {time_info['min_time']} 到 {time_info['max_time']} (数据量: {time_info['total_count']})"
                logger.info(f"   WARNING Recent {days} days data insufficient ({recent_count} < {min_records_threshold}), using full data range")
                logger.info(f"   Total data: {time_info['total_count']} records")
            
            return where_clause, description
            
        except Exception as e:
            logger.error(f"Smart time range selection failed: {e}")
            # 回退到简单的最近N天查询
            where_clause = f"WHERE timeslot >= NOW() - INTERVAL '{days} days'"
            description = f"最近{days}天 (回退模式)"
            return where_clause, description
    
    def load_data(self, 
                  start_date: Optional[str] = None,
                  end_date: Optional[str] = None,
                  days: int = 90) -> pd.DataFrame:
        """
        加载指定时间范围的数据
        智能选择：优先使用最近N天，如果数据不足则使用数据库全部范围
        
        Args:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            days: 如果未指定日期范围，则加载最近N天的数据
            
        Returns:
            pd.DataFrame: 加载的数据
        """
        logger.info(f"🔄 开始加载数据...")
        
        # 构建查询条件
        if start_date and end_date:
            where_clause = f"WHERE timeslot >= '{start_date}' AND timeslot <= '{end_date}'"
            logger.info(f"   时间范围: {start_date} 到 {end_date}")
        else:
            # 智能选择时间范围
            where_clause, actual_range = self._get_smart_time_range(days)
            logger.info(f"   时间范围: {actual_range}")
        
        # 构建SQL查询
        columns_str = ', '.join(self.all_features)
        query = f"""
        SELECT {columns_str}
        FROM {self.db_config['table_name']}
        {where_clause}
        ORDER BY space_identifier, timeslot
        """
        
        logger.info(f"   执行查询: {query[:100]}...")
        
        try:
            # 执行查询
            with self.engine.connect() as connection:
                df = pd.read_sql_query(text(query), connection)
            
            logger.info(f"✅ 数据加载完成")
            logger.info(f"   数据形状: {df.shape}")
            logger.info(f"   时间范围: {df['timeslot'].min()} 到 {df['timeslot'].max()}")
            logger.info(f"   房间数量: {df['space_identifier'].nunique()}")
            
            return df
            
        except Exception as e:
            logger.error(f"❌ 数据加载失败: {e}")
            raise
    
    def load_latest_data(self, hours: int = 48) -> pd.DataFrame:
        """
        加载最新的数据用于预测
        
        Args:
            hours: 加载最近N小时的数据
            
        Returns:
            pd.DataFrame: 最新数据
        """
        logger.info(f"🔄 加载最新{hours}小时数据用于预测...")
        
        where_clause = f"WHERE timeslot >= NOW() - INTERVAL '{hours} hours'"
        columns_str = ', '.join(self.all_features)
        
        query = f"""
        SELECT {columns_str}
        FROM {self.db_config['table_name']}
        {where_clause}
        ORDER BY space_identifier, timeslot DESC
        """
        
        try:
            with self.engine.connect() as connection:
                df = pd.read_sql_query(text(query), connection)
            logger.info(f"✅ 最新数据加载完成: {df.shape}")
            return df
            
        except Exception as e:
            logger.error(f"❌ 最新数据加载失败: {e}")
            raise
    
    def get_data_info(self) -> Dict[str, Any]:
        """获取数据基本信息"""
        logger.info("🔍 获取数据基本信息...")
        
        try:
            with self.engine.connect() as connection:
                # 获取总记录数
                count_query = f"SELECT COUNT(*) as total_records FROM {self.db_config['table_name']}"
                total_records = pd.read_sql_query(text(count_query), connection).iloc[0]['total_records']
                
                # 获取时间范围
                time_query = f"""
                SELECT 
                    MIN(timeslot) as min_time,
                    MAX(timeslot) as max_time
                FROM {self.db_config['table_name']}
                """
                time_info = pd.read_sql_query(text(time_query), connection).iloc[0]
                
                # 获取房间信息
                room_query = f"""
                SELECT 
                    space_identifier,
                    COUNT(*) as record_count
                FROM {self.db_config['table_name']}
                GROUP BY space_identifier
                ORDER BY space_identifier
                """
                room_info = pd.read_sql_query(text(room_query), connection)
            
            info = {
                "total_records": int(total_records),
                "time_range": {
                    "min_time": time_info['min_time'],
                    "max_time": time_info['max_time']
                },
                "rooms": room_info.to_dict('records'),
                "room_count": len(room_info),
                "features": self.all_features,
                "feature_count": len(self.all_features)
            }
            
            logger.info(f"✅ 数据信息获取完成")
            logger.info(f"   总记录数: {info['total_records']:,}")
            logger.info(f"   时间范围: {info['time_range']['min_time']} 到 {info['time_range']['max_time']}")
            logger.info(f"   房间数量: {info['room_count']}")
            
            return info
            
        except Exception as e:
            logger.error(f"Failed to get data information: {e}")
            raise
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.engine.connect() as connection:
                result = pd.read_sql_query(text("SELECT 1 as test"), connection)
            logger.info("Database connection test successful")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False

def main():
    """Test data loader"""
    print("=== IAQ Data Loader Test ===")
    
    # Create data loader
    loader = IAQDataLoader()
    
    # Test connection
    if not loader.test_connection():
        print("Database connection failed, please check configuration")
        return
    
    # Get data information
    data_info = loader.get_data_info()
    
    # Load small amount of data for testing
    print("\\nLoading last 3 days data test...")
    try:
        df = loader.load_data(days=3)
        print(f"Test data loading successful: {df.shape}")
        print(f"   Column names: {list(df.columns)}")
        print(f"   Data preview:")
        print(df.head())
        
        # Check data quality
        print(f"\\nData quality check:")
        print(f"   Missing values:")
        missing = df.isnull().sum()
        for col, count in missing[missing > 0].items():
            print(f"     {col}: {count}")
        
        if missing.sum() == 0:
            print("   No missing values")
        
    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    main()