#!/usr/bin/env python3

# test real database connection and SQL execution
# 1. ensure Docker database is running
# 2. run: python test_integration_sql.py

from app.chat_core.execute_sql import execute_sql
from app.core.config import settings
from sqlmodel import create_engine, Session
import os
import sys
from pathlib import Path

# add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def test_real_database():
    """test real database connection"""
    try:
        # create database engine
        engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))

        # test connection
        with Session(engine) as session:
            print("Database connection successful")

            # test simple query
            test_sql = "SELECT 1 as test_value"
            result = execute_sql(session, test_sql)

            if result:
                print(f"SQL execution successful: {result}")
            else:
                print("SQL execution failed")
                return False

            # test if iaq_fact_v2 table exists
            try:
                test_sql = "SELECT COUNT(*) as count FROM iaq_fact_v2 LIMIT 1"
                result = execute_sql(session, test_sql)

                if result:
                    print(f"iaq_fact_v2 table query successful: {result}")
                else:
                    print("iaq_fact_v2 table may not exist or is empty")

            except Exception as e:
                print(f"iaq_fact_v2 table query failed: {e}")
                print(
                    "this may be because the table has not been created or has no data")

            # test table structure
            try:
                test_sql = """
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'iaq_fact_v2'
                ORDER BY ordinal_position
                """
                result = execute_sql(session, test_sql)

                if result:
                    print("table structure query successful:")
                    for row in result:
                        print(f"   {row['column_name']}: {row['data_type']}")
                else:
                    print("cannot get table structure information")

            except Exception as e:
                print(f"table structure query failed: {e}")

            return True

    except Exception as e:
        print(f"database connection failed: {e}")
        print("please ensure:")
        print("1. Docker container is running")
        print("2. Environment variables are configured correctly")
        print("3. Database service is running")
        return False


if __name__ == "__main__":
    print("start integration test...")
    success = test_real_database()

    if success:
        print("\nintegration test passed!")
    else:
        print("\nintegration test failed!")
        sys.exit(1)
