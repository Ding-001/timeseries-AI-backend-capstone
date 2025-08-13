"""
PostgreSQL data loader
loads training data from iaq_wide_v2 table
"""

from config.data_config import DATABASE_CONFIG, FEATURE_CONFIG, QUALITY_CONFIG
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta
import logging
from typing import Optional, Tuple, Dict, Any
import sys
import os

# add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# set logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IAQDataLoader:
    """IAQ data loader - loads data from PostgreSQL wide table"""

    def __init__(self, db_config: Dict[str, Any] = None):
        """
        initialize data loader

        Args:
            db_config: database configuration, if None then use default config
        """
        self.db_config = db_config or DATABASE_CONFIG
        self.feature_config = FEATURE_CONFIG
        self.quality_config = QUALITY_CONFIG

        # create database connection
        self.engine = self._create_engine()

        # merge all feature columns
        self.all_features = self._get_all_feature_columns()

        logger.info(f"IAQ data loader initialized")
        logger.info(
            f"database: {self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}")
        logger.info(f"table name: {self.db_config['table_name']}")
        logger.info(f"feature count: {len(self.all_features)}")

    def _create_engine(self):
        """create database connection engine"""
        connection_string = (
            f"postgresql://{self.db_config['user']}:{self.db_config['password']}"
            f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
        )
        return create_engine(connection_string, future=True)

    def _get_all_feature_columns(self) -> list:
        """get all feature columns"""
        all_columns = []

        # basic columns
        all_columns.extend(
            ['id', 'timeslot', 'space_identifier', 'level', 'building_identifier'])

        # target variables
        all_columns.extend(self.feature_config['target_columns'])

        # time features
        all_columns.extend(self.feature_config['time_features'])

        # academic features
        all_columns.extend(self.feature_config['academic_features'])

        # holiday features
        all_columns.extend(self.feature_config['holiday_features'])

        # weather features
        all_columns.extend(self.feature_config['weather_features'])

        # derived features (optional)
        if 'derived_features' in self.feature_config:
            all_columns.extend(self.feature_config['derived_features'])

        return all_columns

    def _get_smart_time_range(self, days: int) -> Tuple[str, str]:
        """
        smart time range selection: use recent N days if available, otherwise use all data range

        Args:
            days: expected days

        Returns:
            Tuple[str, str]: (WHERE clause, description text)
        """
        try:
            # first try recent N days query
            recent_query = f"SELECT COUNT(*) as count FROM {self.db_config['table_name']} WHERE timeslot >= NOW() - INTERVAL '{days} days'"

            with self.engine.connect() as connection:
                recent_count = pd.read_sql_query(
                    text(recent_query), connection).iloc[0]['count']

            # set minimum record threshold (based on reasonable expectation of 90 days of complete data)
            # 90 days × 24 hours × 2 records/hour × 9 rooms × 0.8 (tolerance for 20% missing)
            expected_records_per_room = days * 24 * 2  # 48 records per room per day

            # get actual room count
            room_count_query = f"SELECT COUNT(DISTINCT space_identifier) as room_count FROM {self.db_config['table_name']}"
            with self.engine.connect() as connection:
                actual_room_count = pd.read_sql_query(
                    text(room_count_query), connection).iloc[0]['room_count']

            # calculate reasonable threshold: expected records × actual rooms × tolerance rate
            min_records_threshold = int(
                expected_records_per_room * actual_room_count * 0.8)

            if recent_count >= min_records_threshold:
                # recent N days data is enough, use recent N days
                where_clause = f"WHERE timeslot >= NOW() - INTERVAL '{days} days'"
                description = f"recent {days} days (records: {recent_count})"
                logger.info(
                    f"recent {days} days data sufficient: {recent_count} records")
            else:
                # recent N days data is not enough, use all data range
                time_range_query = f"""
                SELECT 
                    MIN(timeslot) as min_time,
                    MAX(timeslot) as max_time,
                    COUNT(*) as total_count
                FROM {self.db_config['table_name']}
                """

                with self.engine.connect() as connection:
                    time_info = pd.read_sql_query(
                        text(time_range_query), connection).iloc[0]

                where_clause = f"WHERE timeslot >= '{time_info['min_time']}' AND timeslot <= '{time_info['max_time']}'"
                description = f"full data range {time_info['min_time']} to {time_info['max_time']} (records: {time_info['total_count']})"
                logger.info(
                    f"recent {days} days data insufficient ({recent_count} < {min_records_threshold}), using full data range")
                logger.info(f"full data: {time_info['total_count']} records")

            return where_clause, description

        except Exception as e:
            logger.error(f"smart time range selection failed: {e}")
            # fallback to simple recent N days query
            where_clause = f"WHERE timeslot >= NOW() - INTERVAL '{days} days'"
            description = f"recent {days} days (fallback mode)"
            return where_clause, description

    def load_data(self,
                  start_date: Optional[str] = None,
                  end_date: Optional[str] = None,
                  days: int = 90) -> pd.DataFrame:
        """
        load data for specified time range
        smart selection: prefer recent N days, fallback to full database range if insufficient

        Args:
            start_date: start date (YYYY-MM-DD)
            end_date: end date (YYYY-MM-DD)
            days: if no date range specified, load recent N days data

        Returns:
            pd.DataFrame: loaded data
        """
        logger.info(f"start loading data...")

        # build query conditions
        if start_date and end_date:
            where_clause = f"WHERE timeslot >= '{start_date}' AND timeslot <= '{end_date}'"
            logger.info(f"   time range: {start_date} to {end_date}")
        else:
            # smart time range selection
            where_clause, actual_range = self._get_smart_time_range(days)
            logger.info(f"time range: {actual_range}")

        # build SQL query
        columns_str = ', '.join(self.all_features)
        query = f"""
        SELECT {columns_str}
        FROM {self.db_config['table_name']}
        {where_clause}
        ORDER BY space_identifier, timeslot
        """

        logger.info(f"executing query: {query[:100]}...")

        try:
            # execute query
            with self.engine.connect() as connection:
                df = pd.read_sql_query(text(query), connection)

            logger.info(f"data loading completed")
            logger.info(f"data shape: {df.shape}")
            logger.info(
                f"time range: {df['timeslot'].min()} to {df['timeslot'].max()}")
            logger.info(f"room count: {df['space_identifier'].nunique()}")

            return df

        except Exception as e:
            logger.error(f"data loading failed: {e}")
            raise

    def load_latest_data(self, hours: int = 48) -> pd.DataFrame:
        """
        load latest data for prediction

        Args:
            hours: load recent N hours data

        Returns:
            pd.DataFrame: latest data
        """
        logger.info(f"loading latest {hours} hours data for prediction...")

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
            logger.info(f"latest data loading completed: {df.shape}")
            return df

        except Exception as e:
            logger.error(f"latest data loading failed: {e}")
            raise

    def get_data_info(self) -> Dict[str, Any]:
        """get basic data information"""
        logger.info("getting basic data information...")

        try:
            with self.engine.connect() as connection:
                # get total record count
                count_query = f"SELECT COUNT(*) as total_records FROM {self.db_config['table_name']}"
                total_records = pd.read_sql_query(
                    text(count_query), connection).iloc[0]['total_records']

                # get time range
                time_query = f"""
                SELECT 
                    MIN(timeslot) as min_time,
                    MAX(timeslot) as max_time
                FROM {self.db_config['table_name']}
                """
                time_info = pd.read_sql_query(
                    text(time_query), connection).iloc[0]

                # get room information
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

            logger.info(f"data information retrieval completed")
            logger.info(f"total records: {info['total_records']:,}")
            logger.info(
                f"time range: {info['time_range']['min_time']} to {info['time_range']['max_time']}")
            logger.info(f"room count: {info['room_count']}")

            return info

        except Exception as e:
            logger.error(f"data information retrieval failed: {e}")
            raise

    def test_connection(self) -> bool:
        """test database connection"""
        try:
            with self.engine.connect() as connection:
                result = pd.read_sql_query(
                    text("SELECT 1 as test"), connection)
            logger.info("database connection test successful")
            return True
        except Exception as e:
            logger.error(f"database connection test failed: {e}")
            return False


def main():
    """test data loader"""
    print("=== IAQ data loader test ===")

    # create data loader
    loader = IAQDataLoader()

    # test connection
    if not loader.test_connection():
        print("database connection failed, please check configuration")
        return

    # get data information
    data_info = loader.get_data_info()

    # load small amount of data for testing
    print("\\nloading recent 3 days data for testing...")
    try:
        df = loader.load_data(days=3)
        print(f"test data loading successful: {df.shape}")
        print(f"columns: {list(df.columns)}")
        print(f"data preview:")
        print(df.head())

        # check data quality
        print(f"\\ndata quality check:")
        print(f"missing values:")
        missing = df.isnull().sum()
        for col, count in missing[missing > 0].items():
            print(f"{col}: {count}")

        if missing.sum() == 0:
            print("no missing values")

    except Exception as e:
        print(f"test failed: {e}")


if __name__ == "__main__":
    main()
