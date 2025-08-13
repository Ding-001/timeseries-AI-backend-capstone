#!/usr/bin/env python3
"""
create ETL database tables
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.database import engine, Base
from models import IAQFactV2, IAQWideV2, ETLJobLog
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_tables():
    """create all tables"""
    try:
        logger.info("start creating database tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("database tables created successfully")
        
        # check if the tables are created successfully
        with engine.connect() as conn:
            result = conn.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' 
                ORDER BY table_name
            """)
            tables = [row[0] for row in result]
            logger.info(f"created tables: {tables}")
            
    except Exception as e:
        logger.error(f"failed to create tables: {e}")
        raise

if __name__ == "__main__":
    create_tables()