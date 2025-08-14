#!/usr/bin/env python3
"""
Container CSV import script for IAQ data
Designed to run inside the Docker backend container
"""

import pandas as pd
import sys
import os
from datetime import datetime
from decimal import Decimal
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add the app directory to Python path
sys.path.append('/app')
sys.path.append('/app/app')

from sqlmodel import Session
from app.core.db import engine
from app.models import IAQFactV2Create
from app.crud import create_iaq_facts_v2_batch

def import_csv_to_database(csv_file_path: str):
    """Import CSV file directly to IAQ database"""
    
    logger.info(f"Starting CSV import from: {csv_file_path}")
    
    try:
        # Read CSV file
        df = pd.read_csv(csv_file_path)
        logger.info(f"Loaded CSV with {len(df)} records and columns: {list(df.columns)}")
        
        # Check if file has the expected columns (case-insensitive)
        expected_cols = ['timeslot', 'space_identifier', 'metric', 'value']
        df_cols_lower = [col.lower() for col in df.columns]
        
        for col in expected_cols:
            if col not in df_cols_lower:
                raise ValueError(f"Missing required column: {col}")
        
        # Standardize column names to match API expectations
        column_mapping = {
            'timeslot': 'Timeslot',
            'space_identifier': 'SpaceIdentifier', 
            'level': 'Level',
            'building_identifier': 'BuildingIdentifier',
            'metric': 'Metric',
            'value': 'Value'
        }
        
        # Rename columns (case-insensitive matching)
        new_columns = {}
        for old_col in df.columns:
            old_col_lower = old_col.lower()
            if old_col_lower in column_mapping:
                new_columns[old_col] = column_mapping[old_col_lower]
        
        df = df.rename(columns=new_columns)
        
        # Remove created_at column if it exists
        if 'created_at' in df.columns:
            df = df.drop(columns=['created_at'])
        
        logger.info(f"Column mapping completed. New columns: {list(df.columns)}")
        
        # Data preprocessing
        # Convert Timeslot to datetime
        df['Timeslot'] = pd.to_datetime(df['Timeslot'])
        
        # Convert Value to numeric
        df['Value'] = pd.to_numeric(df['Value'], errors='coerce')
        
        # Remove rows with NaN values in essential columns
        essential_columns = ['Timeslot', 'SpaceIdentifier', 'Metric', 'Value']
        df = df.dropna(subset=essential_columns)
        
        logger.info(f"After data cleaning: {len(df)} records remaining")
        
        # Convert to IAQFactV2Create objects
        iaq_facts = []
        error_count = 0
        
        for idx, row in df.iterrows():
            try:
                iaq_fact = IAQFactV2Create(
                    timeslot=row['Timeslot'],
                    space_identifier=row['SpaceIdentifier'],
                    level=row.get('Level'),
                    building_identifier=row.get('BuildingIdentifier'),
                    metric=row['Metric'],
                    value=Decimal(str(row['Value'])),
                    source="direct_csv_import"
                )
                iaq_facts.append(iaq_fact)
            except Exception as e:
                error_count += 1
                if error_count <= 5:  # Only log first 5 errors
                    logger.warning(f"Failed to convert row {idx}: {e}")
                continue
        
        logger.info(f"Created {len(iaq_facts)} IAQFactV2 objects, {error_count} conversion errors")
        
        # Batch insert to database
        batch_size = 1000  # Smaller batch size for stability
        total_inserted = 0
        total_errors = 0
        
        logger.info("Starting database insertion...")
        
        with Session(engine) as session:
            for i in range(0, len(iaq_facts), batch_size):
                batch = iaq_facts[i:i + batch_size]
                try:
                    result = create_iaq_facts_v2_batch(session=session, iaq_facts=batch)
                    session.commit()
                    total_inserted += result["inserted"]
                    total_errors += result["errors"]
                    logger.info(f"Batch {i//batch_size + 1}: {result['inserted']} inserted, {result['errors']} errors")
                except Exception as e:
                    logger.error(f"Batch {i//batch_size + 1} failed: {e}")
                    total_errors += len(batch)
                    try:
                        session.rollback()
                    except:
                        pass
        
        success_rate = (total_inserted / len(iaq_facts) * 100) if len(iaq_facts) > 0 else 0
        
        logger.info("="*50)
        logger.info("IMPORT COMPLETED")
        logger.info(f"Total processed: {len(iaq_facts)} records")
        logger.info(f"Successfully inserted: {total_inserted}")
        logger.info(f"Errors: {total_errors}")
        logger.info(f"Success rate: {success_rate:.1f}%")
        logger.info("="*50)
        
        return {
            "status": "success",
            "total_records": len(iaq_facts),
            "inserted": total_inserted,
            "errors": total_errors,
            "success_rate": success_rate
        }
        
    except Exception as e:
        logger.error(f"Import failed: {e}")
        import traceback
        logger.error(f"Error details: {traceback.format_exc()}")
        return {
            "status": "error",
            "message": str(e)
        }

if __name__ == "__main__":
    csv_file_path = "/tmp/iaq_long_table_20250813_183657.csv"
    result = import_csv_to_database(csv_file_path)
    print(f"Import result: {result}")