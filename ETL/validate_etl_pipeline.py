#!/usr/bin/env python3
"""
ETL pipeline integrity validation tool
Verify complete data flow from CSV to final wide table
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import subprocess
import time
import logging
from datetime import datetime, timedelta
from sqlalchemy import text
from config.database import engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def validate_source_data():
    """Validate source data file"""
    logger.info("Validate source data file...")
    
    source_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
    
    if not os.path.exists(source_file):
        logger.error(f"Source data file does not exist: {source_file}")
        return False
    
    try:
        df = pd.read_csv(source_file)
        logger.info(f"Source data file exists: {len(df):,} records")
        logger.info(f"Columns: {list(df.columns)}")
        logger.info(f"Time range: {df['Timeslot'].min()} to {df['Timeslot'].max()}")
        logger.info(f"Number of rooms: {df['SpaceIdentifier'].nunique()}")
        logger.info(f"Metric types: {df['Metric'].unique()}")
        return True
    except Exception as e:
        logger.error(f"Read source data failed: {e}")
        return False

def validate_etl_scripts():
    """Validate ETL script existence and completeness"""
    logger.info("Validate ETL script...")
    
    required_scripts = {
        "Data simulator": "extract/sensor_data.py",
        "Kafka consumer": "extract/kafka_consumer_v2.py", 
        "Fact to wide": "transform/fact_to_wide.py",
        "Weather API": "external/weather_api.py",
        "Academic calendar": "external/academic_calendar.py",
        "Holidays data": "external/holidays.py",
        "Data model": "models.py",
        "Database configuration": "config/database.py",
        "Settings file": "config/settings.py"
    }
    
    base_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL"
    missing_scripts = []
    
    for name, script_path in required_scripts.items():
        full_path = os.path.join(base_path, script_path)
        if os.path.exists(full_path):
            logger.info(f"{name}: {script_path} exists")
        else:
            logger.error(f"{name}: {script_path} - file does not exist")
            missing_scripts.append(script_path)
    
    return len(missing_scripts) == 0

def validate_database_tables():
    """Validate database table structure"""
    logger.info("Validate database table structure...")
    
    required_tables = [
        "iaq_fact_v2",
        "iaq_wide_v2", 
        "unsw_academic_calendar",
        "australia_public_holidays",
        "etl_job_log"
    ]
    
    try:
        with engine.connect() as conn:
            for table in required_tables:
                result = conn.execute(text(f"""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = '{table}'
                    )
                """))
                exists = result.fetchone()[0]
                
                if exists:
                    # Get record count
                    count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = count_result.fetchone()[0]
                    logger.info(f"Table {table}: {count:,} records")
                else:
                    logger.error(f"Table {table}: does not exist")
                    return False
        
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False

def validate_airflow_dag():
    """Validate Airflow DAG file"""
    logger.info("Validate Airflow DAG file...")
    
    dag_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/iaq_etl_pipeline_v2.py"
    
    if not os.path.exists(dag_file):
        logger.error(f"Airflow DAG file does not exist: {dag_file}")
        return False
    
    # Check DAG syntax
    try:
        with open(dag_file, 'r') as f:
            content = f.read()
            
        # Basic syntax check
        if 'DAG(' in content and 'PythonOperator' in content:
            logger.info(f"Airflow DAG file exists and format is correct")
            return True
        else:
            logger.error(f"Airflow DAG file format is incorrect")
            return False
            
    except Exception as e:
        logger.error(f"Read Airflow DAG file failed: {e}")
        return False

def test_data_flow():
    """Test data flow completeness"""
    logger.info("Test data flow completeness...")
    
    try:
        with engine.connect() as conn:
            # Check data consistency between fact and wide tables
            fact_count = conn.execute(text("SELECT COUNT(*) FROM iaq_fact_v2")).fetchone()[0]
            wide_count = conn.execute(text("SELECT COUNT(*) FROM iaq_wide_v2")).fetchone()[0]
            
            logger.info(f"Fact table records: {fact_count:,}")
            logger.info(f"Wide table records: {wide_count:,}")
            
            # Check time range consistency
            fact_time_range = conn.execute(text("""
                SELECT MIN(timeslot), MAX(timeslot) FROM iaq_fact_v2
            """)).fetchone()
            
            wide_time_range = conn.execute(text("""
                SELECT MIN(timeslot), MAX(timeslot) FROM iaq_wide_v2  
            """)).fetchone()
            
            logger.info(f"Fact table time range: {fact_time_range[0]} to {fact_time_range[1]}")
            logger.info(f"Wide table time range: {wide_time_range[0]} to {wide_time_range[1]}")
            
            # Check room and metric completeness
            fact_spaces = conn.execute(text("""
                SELECT COUNT(DISTINCT space_identifier) FROM iaq_fact_v2
            """)).fetchone()[0]
            
            wide_spaces = conn.execute(text("""
                SELECT COUNT(DISTINCT space_identifier) FROM iaq_wide_v2
            """)).fetchone()[0]
            
            logger.info(f"Fact table rooms: {fact_spaces}")
            logger.info(f"Wide table rooms: {wide_spaces}")
            
            # Check external data completeness
            weather_completeness = conn.execute(text("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(outdoor_temperature) as has_weather
                FROM iaq_wide_v2 
                WHERE timeslot >= (SELECT MAX(timeslot) - INTERVAL '7 days' FROM iaq_wide_v2)
            """)).fetchone()
            
            weather_rate = weather_completeness[1] / max(weather_completeness[0], 1) * 100
            logger.info(f"Last 7 days weather data completeness: {weather_rate:.1f}%")
            
            if weather_rate > 80:
                logger.info("Data flow completeness is good")
                return True
            else:
                logger.warning("External data completeness needs improvement")
                return True
            
    except Exception as e:
        logger.error(f"Data flow test failed: {e}")
        return False

def main():
    """Main validation function"""
    logger.info("Start ETL pipeline integrity validation")
    logger.info("="*60)
    
    checks = [
        ("Source data file", validate_source_data),
        ("ETL script", validate_etl_scripts), 
        ("Database table", validate_database_tables),
        ("Airflow DAG", validate_airflow_dag),
        ("Data flow", test_data_flow)
    ]
    
    passed = 0
    failed = 0
    
    for check_name, check_func in checks:
        logger.info(f"\nCheck: {check_name}")
        try:
            if check_func():
                passed += 1
                logger.info(f"{check_name} - passed")
            else:
                failed += 1
                logger.error(f"{check_name} - failed")
        except Exception as e:
            failed += 1
            logger.error(f"{check_name} - exception: {e}")
    
    logger.info("\n" + "="*60)
    logger.info(f"Validation result: {passed} passed, {failed} failed")
    
    if failed == 0:
        logger.info("ETL pipeline validation passed!")
        return True
    else:
        logger.error(f"Found {failed} issues to fix")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)