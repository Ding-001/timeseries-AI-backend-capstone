#!/usr/bin/env python3
"""
Direct CSV data insertion script for IAQ data
Bypasses API and inserts directly into database
"""

import pandas as pd
import sys
import os
from datetime import datetime
from decimal import Decimal
import logging

# Add the backend app path to Python path
sys.path.append('/Users/dingshengyi/9900/Backend/backend')
sys.path.append('/Users/dingshengyi/9900/Backend/backend/app')

from app.core.db import engine
from app.models import IAQFactV2Create, IAQFactV2
from sqlmodel import Session

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def insert_csv_data(csv_file_path: str, batch_size: int = 5000):
    """
    Insert CSV data directly into database
    """
    logger.info(f"Starting to process CSV file: {csv_file_path}")
    
    try:
        # Read CSV file
        df = pd.read_csv(csv_file_path)
        logger.info(f"Loaded CSV with {len(df)} records")
        logger.info(f"Columns: {list(df.columns)}")
        
        # Data preprocessing
        df = df.copy()
        
        # Convert timeslot to datetime
        df['timeslot'] = pd.to_datetime(df['timeslot'])
        
        # Remove created_at column if exists (we'll use database default)
        if 'created_at' in df.columns:
            df = df.drop('created_at', axis=1)
        
        # Remove any NaN values in essential columns
        essential_cols = ['timeslot', 'space_identifier', 'metric', 'value']
        before_count = len(df)
        df = df.dropna(subset=essential_cols)
        after_count = len(df)
        
        if before_count != after_count:
            logger.warning(f"Removed {before_count - after_count} rows with missing essential data")
        
        logger.info(f"Processing {len(df)} valid records...")
        
        # Insert data in batches
        total_inserted = 0
        total_errors = 0
        
        with Session(engine) as session:
            for i in range(0, len(df), batch_size):
                batch = df.iloc[i:i + batch_size]
                batch_start_time = datetime.now()
                
                try:
                    # Convert batch to IAQFactV2Create objects
                    iaq_objects = []
                    for _, row in batch.iterrows():
                        try:
                            # Convert value to Decimal
                            value_decimal = Decimal(str(row['value']))
                            
                            iaq_obj = IAQFactV2Create(
                                timeslot=row['timeslot'],
                                space_identifier=row['space_identifier'],
                                level=row.get('level'),
                                building_identifier=row.get('building_identifier'),
                                metric=row['metric'],
                                value=value_decimal,
                                source="csv_direct_insert"
                            )
                            iaq_objects.append(iaq_obj)
                        except Exception as e:
                            logger.error(f"Error creating object for row: {e}")
                            total_errors += 1
                            continue
                    
                    # Batch insert using SQLModel
                    db_objects = [IAQFactV2.model_validate(obj.model_dump()) for obj in iaq_objects]
                    session.add_all(db_objects)
                    session.commit()
                    
                    batch_inserted = len(db_objects)
                    total_inserted += batch_inserted
                    
                    batch_time = (datetime.now() - batch_start_time).total_seconds()
                    speed = batch_inserted / batch_time if batch_time > 0 else 0
                    
                    logger.info(f"Batch {i//batch_size + 1}: {batch_inserted} records inserted, "
                              f"time: {batch_time:.2f}s, speed: {speed:.0f} records/sec")
                    
                except Exception as e:
                    logger.error(f"Batch {i//batch_size + 1} failed: {e}")
                    total_errors += batch_size
                    try:
                        session.rollback()
                    except:
                        pass
                    continue
        
        success_rate = (total_inserted / len(df) * 100) if len(df) > 0 else 0
        logger.info(f"Insertion completed: {total_inserted} success, {total_errors} errors, "
                   f"success rate: {success_rate:.1f}%")
        
        return {
            "total_records": len(df),
            "inserted": total_inserted,
            "errors": total_errors,
            "success_rate": success_rate
        }
        
    except Exception as e:
        logger.error(f"Failed to process CSV file: {e}")
        import traceback
        logger.error(f"Error details: {traceback.format_exc()}")
        return None

if __name__ == "__main__":
    csv_path = "/Users/dingshengyi/Desktop/iaq_long_table_20250813_183657.csv"
    
    if not os.path.exists(csv_path):
        print(f"CSV file not found: {csv_path}")
        sys.exit(1)
    
    result = insert_csv_data(csv_path)
    
    if result:
        print(f"\nInsertion Summary:")
        print(f"Total records processed: {result['total_records']}")
        print(f"Successfully inserted: {result['inserted']}")
        print(f"Errors: {result['errors']}")
        print(f"Success rate: {result['success_rate']:.1f}%")
    else:
        print("Insertion failed!")
        sys.exit(1)