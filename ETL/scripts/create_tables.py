#!/usr/bin/env python3
"""
create ETL database tables
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from config.database import Base, engine
from models import (
    IAQFactV2, 
    IAQWideV2, 
    ElectricityFactV2,
    UNSWAcademicCalendar,
    AustraliaPublicHolidays,
    ETLJobLog
)

# set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_tables():
    """create all tables"""
    try:
        logger.info("start creating database tables...")
        
        # create all tables
        Base.metadata.create_all(bind=engine)
        
        logger.info("database tables created successfully")
        
        # verify if tables are created successfully
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name LIKE '%_v2' OR table_name LIKE '%calendar%' OR table_name LIKE '%holidays%'
                ORDER BY table_name;
            """))
            
            tables = [row[0] for row in result]
            logger.info(f"created tables: {', '.join(tables)}")
            
            # check if all required tables are created
            required_tables = [
                'iaq_fact_v2', 
                'iaq_wide_v2', 
                'electricity_fact_v2',
                'unsw_academic_calendar',
                'australia_public_holidays',
                'etl_job_log'
            ]
            
            missing_tables = set(required_tables) - set(tables)
            if missing_tables:
                logger.warning(f"the following tables are not created: {', '.join(missing_tables)}")
                return False
                
        return True
        
    except SQLAlchemyError as e:
        logger.error(f"error creating tables: {str(e)}")
        return False


def drop_tables():
    """drop all tables (use with caution)"""
    try:
        confirm = input("are you sure you want to delete all ETL tables? this will delete all data! (yes/no): ")
        if confirm.lower() != 'yes':
            logger.info("cancel delete operation")
            return
            
        logger.info("start deleting database tables...")
        Base.metadata.drop_all(bind=engine)
        logger.info("database tables deleted successfully")
        
    except SQLAlchemyError as e:
        logger.error(f"error deleting tables: {str(e)}")


def show_table_info():
    """show table structure information"""
    try:
        with engine.connect() as conn:
            # get iaq_fact_v2 table column information
            result = conn.execute(text("""
                SELECT 
                    column_name,
                    data_type,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_name = 'iaq_fact_v2'
                ORDER BY ordinal_position;
            """))
            
            logger.info("\n=== iaq_fact_v2 table structure ===")
            for row in result:
                logger.info(f"{row[0]:<25} {row[1]:<20} {'NULL' if row[2] == 'YES' else 'NOT NULL':<10} {row[3] or ''}")
            
            # get iaq_wide_v2 table column information
            result = conn.execute(text("""
                SELECT 
                    column_name,
                    data_type,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_name = 'iaq_wide_v2'
                ORDER BY ordinal_position;
            """))
            
            logger.info("\n=== iaq_wide_v2 table structure ===")
            for row in result:
                logger.info(f"{row[0]:<25} {row[1]:<20} {'NULL' if row[2] == 'YES' else 'NOT NULL':<10} {row[3] or ''}")
                
    except SQLAlchemyError as e:
        logger.error(f"error getting table information: {str(e)}")


def main():
    """main function"""
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == 'drop':
            drop_tables()
        elif command == 'info':
            show_table_info()
        else:
            logger.error(f"unknown command: {command}")
            logger.info("usage: python create_tables.py [drop|info]")
    else:
        # default create tables
        success = create_tables()
        if success:
            show_table_info()
        else:
            sys.exit(1)


if __name__ == "__main__":
    main()