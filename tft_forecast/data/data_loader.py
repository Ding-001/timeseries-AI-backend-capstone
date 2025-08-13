"""
PostgreSQL Data Loader
Load training data from iaq_wide_v2 table
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta
import logging
from typing import Optional, Tuple, Dict, Any
import sys
import os

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.data_config import DATABASE_CONFIG, FEATURE_CONFIG, QUALITY_CONFIG

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IAQDataLoader:
    """IAQ Data Loader - Load data from PostgreSQL wide table"""
    
    def __init__(self, db_config: Dict[str, Any] = None):
        """
        Initialize data loader
        
        Args:
            db_config: Database configuration, use default if None
        """
        self.db_config = db_config or DATABASE_CONFIG
        self.feature_config = FEATURE_CONFIG
        self.quality_config = QUALITY_CONFIG
        
        # Create database connection
        self.engine = self._create_engine()
        
        # Merge all feature columns
        self.all_features = self._get_all_feature_columns()
        
        logger.info(f"IAQ data loader initialized successfully")
        logger.info(f"   Database: {self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}")
        logger.info(f"   Table name: {self.db_config['table_name']}")
        logger.info(f"   Feature count: {len(self.all_features)}")
    
    def _create_engine(self):
        """Create database connection engine"""
        connection_string = (
            f"postgresql://{self.db_config['user']}:{self.db_config['password']}"
            f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
        )
        return create_engine(connection_string, future=True)
    
    def _get_all_feature_columns(self) -> list:
        """Get all required feature columns"""
        all_columns = []
        
        # Basic columns
        all_columns.extend(['id', 'timeslot', 'space_identifier', 'level', 'building_identifier'])
        
        # Target variables
        all_columns.extend(self.feature_config['target_columns'])
        
        # Time features
        all_columns.extend(self.feature_config['time_features'])
        
        # Academic features
        all_columns.extend(self.feature_config['academic_features'])
        
        # Holiday features
        all_columns.extend(self.feature_config['holiday_features'])
        
        # Weather features
        all_columns.extend(self.feature_config['weather_features'])
        
        # Derived features (optional)
        if 'derived_features' in self.feature_config:
            all_columns.extend(self.feature_config['derived_features'])
        
        return all_columns
    
    def _get_smart_time_range(self, days: int) -> Tuple[str, str]:
        """
        Smart time range selection: prioritize recent N days, use full database range if insufficient data
        
        Args:
            days: Expected number of days
            
        Returns:
            Tuple[str, str]: (WHERE clause, description text)
        """
        try:
            # First try querying recent N days
            recent_query = f"SELECT COUNT(*) as count FROM {self.db_config['table_name']} WHERE timeslot >= NOW() - INTERVAL '{days} days'"
            
            with self.engine.connect() as connection:
                recent_count = pd.read_sql_query(text(recent_query), connection).iloc[0]['count']
            
            # Set minimum record threshold (based on reasonable expectation of 90-day complete data)
            # 90 days × 24 hours × 2 records/hour × 9 rooms × 0.8 (tolerate 20% missing)
            expected_records_per_room = days * 24 * 2  # 48 records per room per day
            
            # Get actual room count
            room_count_query = f"SELECT COUNT(DISTINCT space_identifier) as room_count FROM {self.db_config['table_name']}"
            with self.engine.connect() as connection:
                actual_room_count = pd.read_sql_query(text(room_count_query), connection).iloc[0]['room_count']
            
            # Calculate reasonable threshold: expected records × actual rooms × tolerance rate
            min_records_threshold = int(expected_records_per_room * actual_room_count * 0.8)
            
            if recent_count >= min_records_threshold:
                # Recent N days data is sufficient, use recent N days
                where_clause = f"WHERE timeslot >= NOW() - INTERVAL '{days} days'"
                description = f"Recent {days} days (data count: {recent_count})"
                logger.info(f"   Recent {days} days data sufficient: {recent_count} records")
            else:
                # Recent N days data is insufficient, use full database range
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
                description = f"Full data range {time_info['min_time']} to {time_info['max_time']} (data count: {time_info['total_count']})"
                logger.info(f"   WARNING Recent {days} days data insufficient ({recent_count} < {min_records_threshold}), using full data range")
                logger.info(f"   Total data: {time_info['total_count']} records")
            
            return where_clause, description
            
        except Exception as e:
            logger.error(f"Smart time range selection failed: {e}")
            # Fallback to simple recent N days query
            where_clause = f"WHERE timeslot >= NOW() - INTERVAL '{days} days'"
            description = f"Recent {days} days (fallback mode)"
            return where_clause, description
    
    def load_data(self, 
                  start_date: Optional[str] = None,
                  end_date: Optional[str] = None,
                  days: int = 90) -> pd.DataFrame:
        """
        Load data for specified time range
        Smart selection: prioritize recent N days, use full database range if insufficient data
        
        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            days: If date range not specified, load recent N days data
            
        Returns:
            pd.DataFrame: Loaded data
        """
        logger.info(f"Loading data started...")
        
        # Build query conditions
        if start_date and end_date:
            where_clause = f"WHERE timeslot >= '{start_date}' AND timeslot <= '{end_date}'"
            logger.info(f"   Time range: {start_date} to {end_date}")
        else:
            # Smart time range selection
            where_clause, actual_range = self._get_smart_time_range(days)
            logger.info(f"   Time range: {actual_range}")
        
        # Build SQL query
        columns_str = ', '.join(self.all_features)
        query = f"""
        SELECT {columns_str}
        FROM {self.db_config['table_name']}
        {where_clause}
        ORDER BY space_identifier, timeslot
        """
        
        logger.info(f"   Executing query: {query[:100]}...")
        
        try:
            # Execute query
            with self.engine.connect() as connection:
                df = pd.read_sql_query(text(query), connection)
            
            logger.info(f"Data loading completed")
            logger.info(f"   Data shape: {df.shape}")
            logger.info(f"   Time range: {df['timeslot'].min()} to {df['timeslot'].max()}")
            logger.info(f"   Room count: {df['space_identifier'].nunique()}")
            
            return df
            
        except Exception as e:
            logger.error(f"Data loading failed: {e}")
            raise
    
    def load_latest_data(self, hours: int = 48) -> pd.DataFrame:
        """
        Load latest data for prediction
        
        Args:
            hours: Load recent N hours data
            
        Returns:
            pd.DataFrame: Latest data
        """
        logger.info(f"Loading latest {hours} hours data for prediction...")
        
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
            logger.info(f"Latest data loading completed: {df.shape}")
            return df
            
        except Exception as e:
            logger.error(f"Latest data loading failed: {e}")
            raise
    
    def get_data_info(self) -> Dict[str, Any]:
        """Get basic data information"""
        logger.info("Getting basic data information...")
        
        try:
            with self.engine.connect() as connection:
                # Get total record count
                count_query = f"SELECT COUNT(*) as total_records FROM {self.db_config['table_name']}"
                total_records = pd.read_sql_query(text(count_query), connection).iloc[0]['total_records']
                
                # Get time range
                time_query = f"""
                SELECT 
                    MIN(timeslot) as min_time,
                    MAX(timeslot) as max_time
                FROM {self.db_config['table_name']}
                """
                time_info = pd.read_sql_query(text(time_query), connection).iloc[0]
                
                # Get room information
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
            
            logger.info(f"Data information retrieval completed")
            logger.info(f"   Total records: {info['total_records']:,}")
            logger.info(f"   Time range: {info['time_range']['min_time']} to {info['time_range']['max_time']}")
            logger.info(f"   Room count: {info['room_count']}")
            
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