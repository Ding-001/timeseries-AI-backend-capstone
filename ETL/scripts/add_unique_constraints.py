#!/usr/bin/env python3
"""
add unique constraints to existing tables
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from config.database import engine
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_unique_constraints():
    """add unique constraints to existing tables"""
    
    with engine.connect() as conn:
        try:
            # add unique constraint to long table
            logger.info("add unique constraint to long table...")
            conn.execute(text("""
                ALTER TABLE iaq_fact_v2 
                ADD CONSTRAINT uq_iaq_fact_v2_unique 
                UNIQUE (timeslot, space_identifier, metric)
            """))
            logger.info("long table unique constraint added successfully")
            
        except Exception as e:
            if "already exists" in str(e):
                logger.info("long table unique constraint already exists")
            else:
                logger.error(f"add long table unique constraint failed: {e}")
        
        try:
            # add unique constraint to wide table
            logger.info("add unique constraint to wide table...")
            conn.execute(text("""
                ALTER TABLE iaq_wide_v2 
                ADD CONSTRAINT uq_iaq_wide_v2_unique 
                UNIQUE (timeslot, space_identifier)
            """))
            logger.info("wide table unique constraint added successfully")
            
        except Exception as e:
            if "already exists" in str(e):
                logger.info("wide table unique constraint already exists")
            else:
                logger.error(f"add wide table unique constraint failed: {e}")
        
        logger.info("all constraints applied successfully")

if __name__ == "__main__":
    add_unique_constraints()