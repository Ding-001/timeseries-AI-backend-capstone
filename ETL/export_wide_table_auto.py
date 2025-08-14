#!/usr/bin/env python3
"""
Automatically export PostgreSQL wide table data to CSV file
"""
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import sys
import os

# Add parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import settings


def main():
    """
    Automatically export wide table data to CSV
    """
    try:
        # Create database connection
        print(f"Connecting to database: {settings.DATABASE_URL}")
        engine = create_engine(settings.DATABASE_URL)
        
        # Check if table exists
        check_query = f"""
        SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_name = '{settings.IAQ_WIDE_TABLE}'
        )
        """
        result = pd.read_sql_query(check_query, engine)
        
        if not result.iloc[0, 0]:
            print(f"Table {settings.IAQ_WIDE_TABLE} does not exist")
            return
        
        # Get table row count
        count_query = f"SELECT COUNT(*) as row_count FROM {settings.IAQ_WIDE_TABLE}"
        count_result = pd.read_sql_query(count_query, engine)
        row_count = count_result.iloc[0, 0]
        
        print(f"Table {settings.IAQ_WIDE_TABLE} contains {row_count:,} rows of data")
        
        # Build query
        query = f"SELECT * FROM {settings.IAQ_WIDE_TABLE}"
        
        # Read data
        print(f"Reading data from table {settings.IAQ_WIDE_TABLE}...")
        df = pd.read_sql_query(query, engine)
        
        # Show data information
        print(f"Successfully read {len(df)} rows of data")
        print(f"Data columns: {len(df.columns)}")
        
        # Generate output file name
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"iaq_wide_v2_export_{timestamp}.csv"
        output_path = os.path.join(os.path.dirname(__file__), output_filename)
        
        # Export to CSV
        print(f"Exporting data to {output_filename}...")
        df.to_csv(output_path, index=False, encoding='utf-8')
        
        file_size_mb = os.path.getsize(output_path) / 1024 / 1024
        print(f"Export successful!")
        print(f"File path: {output_path}")
        print(f"File size: {file_size_mb:.2f} MB")
        
        # Show data sample
        print("\nData sample (first 5 rows):")
        print(df.head().to_string())
        
        return output_path
        
    except Exception as e:
        print(f"Export failed: {str(e)}")
        raise


if __name__ == "__main__":
    print("=== PostgreSQL wide table data automatic export tool ===")
    main()