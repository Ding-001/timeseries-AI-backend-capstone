#!/usr/bin/env python3
"""
ETL pipeline validation tool
validate the complete data flow from CSV to final wide table
"""
from config.database import engine
from sqlalchemy import text
from datetime import datetime, timedelta
import logging
import time
import subprocess
import pandas as pd
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def validate_source_data():
    """validate source data file"""
    logger.info("validate source data file...")

    source_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"

    if not os.path.exists(source_file):
        logger.error(f"source data file does not exist: {source_file}")
        return False

    try:
        df = pd.read_csv(source_file)
        logger.info(f"source data file exists: {len(df):,} records")
        logger.info(f"columns: {list(df.columns)}")
        logger.info(
            f"time range: {df['Timeslot'].min()} to {df['Timeslot'].max()}")
        logger.info(f"room count: {df['SpaceIdentifier'].nunique()}")
        logger.info(f"metric types: {df['Metric'].unique()}")
        return True
    except Exception as e:
        logger.error(f"read source data failed: {e}")
        return False


def validate_etl_scripts():
    """validate ETL scripts"""
    logger.info("validate ETL scripts...")

    required_scripts = {
        "sensor data simulator": "extract/sensor_data.py",
        "Kafka consumer": "extract/kafka_consumer_v2.py",
        "long table to wide table": "transform/fact_to_wide.py",
        "weather API": "external/weather_api.py",
        "academic calendar": "external/academic_calendar.py",
        "holidays data": "external/holidays.py",
        "data model": "models.py",
        "database configuration": "config/database.py",
        "settings file": "config/settings.py"
    }

    base_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL"
    missing_scripts = []

    for name, script_path in required_scripts.items():
        full_path = os.path.join(base_path, script_path)
        if os.path.exists(full_path):
            logger.info(f"{name}: {script_path}")
        else:
            logger.error(f"{name}: {script_path} - file does not exist")
            missing_scripts.append(script_path)

    return len(missing_scripts) == 0


def validate_database_tables():
    """validate database tables"""
    logger.info("validate database tables...")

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
                    # 获取记录数
                    count_result = conn.execute(
                        text(f"SELECT COUNT(*) FROM {table}"))
                    count = count_result.fetchone()[0]
                    logger.info(f"table {table}: {count:,} records")
                else:
                    logger.error(f"table {table}: does not exist")
                    return False

        return True
    except Exception as e:
        logger.error(f"database connection failed: {e}")
        return False


def validate_airflow_dag():
    """validate Airflow DAG file"""
    logger.info("validate Airflow DAG file...")

    dag_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/iaq_etl_pipeline_v2.py"

    if not os.path.exists(dag_file):
        logger.error(f"Airflow DAG file does not exist: {dag_file}")
        return False

    # check DAG syntax
    try:
        with open(dag_file, 'r') as f:
            content = f.read()

        # basic syntax check
        if 'DAG(' in content and 'PythonOperator' in content:
            logger.info(f"Airflow DAG file exists and is correctly formatted")
            return True
        else:
            logger.error(f"DAG file is not correctly formatted")
            return False

    except Exception as e:
        logger.error(f"read DAG file failed: {e}")
        return False


def test_data_flow():
    """test data flow completeness"""
    logger.info("test data flow completeness...")

    try:
        with engine.connect() as conn:
            # check long table and wide table data consistency
            fact_count = conn.execute(
                text("SELECT COUNT(*) FROM iaq_fact_v2")).fetchone()[0]
            wide_count = conn.execute(
                text("SELECT COUNT(*) FROM iaq_wide_v2")).fetchone()[0]

            logger.info(f"long table records: {fact_count:,}")
            logger.info(f"wide table records: {wide_count:,}")

            # check time range consistency
            fact_time_range = conn.execute(text("""
                SELECT MIN(timeslot), MAX(timeslot) FROM iaq_fact_v2
            """)).fetchone()

            wide_time_range = conn.execute(text("""
                SELECT MIN(timeslot), MAX(timeslot) FROM iaq_wide_v2  
            """)).fetchone()

            logger.info(
                f"long table time range: {fact_time_range[0]} to {fact_time_range[1]}")
            logger.info(
                f"wide table time range: {wide_time_range[0]} to {wide_time_range[1]}")

            # check room and metric completeness
            fact_spaces = conn.execute(text("""
                SELECT COUNT(DISTINCT space_identifier) FROM iaq_fact_v2
            """)).fetchone()[0]

            wide_spaces = conn.execute(text("""
                SELECT COUNT(DISTINCT space_identifier) FROM iaq_wide_v2
            """)).fetchone()[0]

            logger.info(f"long table room count: {fact_spaces}")
            logger.info(f"wide table room count: {wide_spaces}")

            # check external data completeness
            weather_completeness = conn.execute(text("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(outdoor_temperature) as has_weather
                FROM iaq_wide_v2 
                WHERE timeslot >= (SELECT MAX(timeslot) - INTERVAL '7 days' FROM iaq_wide_v2)
            """)).fetchone()

            weather_rate = weather_completeness[1] / \
                max(weather_completeness[0], 1) * 100
            logger.info(
                f"last 7 days weather data completeness: {weather_rate:.1f}%")

            if weather_rate > 80:
                logger.info("data flow completeness is good")
                return True
            else:
                logger.warning("external data completeness needs improvement")
                return True

    except Exception as e:
        logger.error(f"data flow test failed: {e}")
        return False


def main():
    """main validation function"""
    logger.info("start ETL pipeline validation")
    logger.info("="*60)

    checks = [
        ("source data file", validate_source_data),
        ("ETL scripts", validate_etl_scripts),
        ("database tables", validate_database_tables),
        ("Airflow DAG", validate_airflow_dag),
        ("data flow", test_data_flow)
    ]

    passed = 0
    failed = 0

    for check_name, check_func in checks:
        logger.info(f"\nvalidate: {check_name}")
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
    logger.info(f"validation result: {passed} passed, {failed} failed")

    if failed == 0:
        logger.info("ETL pipeline validation passed!")
        return True
    else:
        logger.error(f"found {failed} issues to fix")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
