#!/usr/bin/env python3
"""
Complete data synchronization - synchronize all data to Hadoop
"""
import subprocess
import os
from datetime import datetime


def export_full_table(table_name):
    """Export complete table data"""
    print(f"Exporting complete table: {table_name}")

    csv_file = f"/tmp/{table_name}_full_export.csv"

    # export all data
    cmd = f"""docker exec etl_db_1 psql -U postgres -d app -c "\\copy (SELECT * FROM {table_name}) TO '/tmp/{table_name}_full_export.csv' WITH CSV HEADER" """

    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            # copy to host machine
            copy_cmd = f"docker cp etl_db_1:/tmp/{table_name}_full_export.csv {csv_file}"
            subprocess.run(copy_cmd, shell=True, check=True)

            if os.path.exists(csv_file):
                size = os.path.getsize(csv_file)
                with open(csv_file, 'r') as f:
                    lines = sum(1 for _ in f) - 1  # subtract header line
                print(
                    f"  Export successful: {lines} rows, {size/1024/1024:.2f}MB")
                return csv_file, lines
            else:
                print(f"  File does not exist")
                return None, 0
        else:
            print(f"  Export failed: {result.stderr}")
            return None, 0

    except Exception as e:
        print(f"  Exception: {e}")
        return None, 0


def upload_full_data(csv_file, table_name, row_count):
    """Upload complete data to HDFS"""
    if not csv_file or not os.path.exists(csv_file) or row_count == 0:
        print(f"  Skip empty table: {table_name}")
        return False

    try:
        # HDFS path mapping
        hdfs_paths = {
            'iaq_fact_v2': '/data/etl_archive/iaq_fact/year=2024/month=12',
            'iaq_wide_v2': '/data/etl_archive/iaq_wide/year=2024/month=12',
            'iaq_predictions_v2': '/data/etl_archive/iaq_predictions/year=2024/month=12',
            'electricity_fact_v2': '/data/etl_archive/electricity_fact/year=2024/month=12',
            'etl_job_log': '/data/etl_archive/etl_job_log',
            'unsw_academic_calendar': '/data/etl_archive/unsw_academic_calendar',
            'australia_public_holidays': '/data/etl_archive/australia_public_holidays'
        }

        hdfs_path = hdfs_paths.get(table_name)
        if not hdfs_path:
            print(f"  Unknown table: {table_name}")
            return False

        print(f"  Uploading to HDFS: {hdfs_path}")

        # clean old data
        cmd_rm = f"docker exec hadoop-namenode hdfs dfs -rm -r {hdfs_path} 2>/dev/null || true"
        subprocess.run(cmd_rm, shell=True)

        # create directory
        cmd_mkdir = f"docker exec hadoop-namenode hdfs dfs -mkdir -p {hdfs_path}"
        subprocess.run(cmd_mkdir, shell=True, check=True)

        # copy file to container
        container_file = f"/tmp/{os.path.basename(csv_file)}"
        cmd_cp = f"docker cp {csv_file} hadoop-namenode:{container_file}"
        subprocess.run(cmd_cp, shell=True, check=True)

        # upload to HDFS
        hdfs_file = f"{hdfs_path}/{os.path.basename(csv_file)}"
        cmd_put = f"docker exec hadoop-namenode hdfs dfs -put {container_file} {hdfs_file}"
        result = subprocess.run(cmd_put, shell=True,
                                capture_output=True, text=True)

        if result.returncode == 0:
            # check HDFS file size
            cmd_stat = f"docker exec hadoop-namenode hdfs dfs -du -h {hdfs_file}"
            stat_result = subprocess.run(
                cmd_stat, shell=True, capture_output=True, text=True)
            print(f"  HDFS upload successful: {stat_result.stdout.strip()}")
        else:
            print(f"  HDFS upload failed: {result.stderr}")
            return False

        # cleanup
        os.remove(csv_file)
        subprocess.run(
            f"docker exec hadoop-namenode rm {container_file}", shell=True)

        return True

    except Exception as e:
        print(f"  Upload exception: {e}")
        return False


def create_hive_tables():
    """Create Hive tables for archived data"""
    print("Creating Hive tables...")

    try:
        # create database
        cmd_db = "docker exec hive-server hive -e 'CREATE DATABASE IF NOT EXISTS etl_archive;'"
        subprocess.run(cmd_db, shell=True, check=True)

        # create tables
        tables_sql = """
        USE etl_archive;
        
        -- IAQ fact table
        CREATE EXTERNAL TABLE IF NOT EXISTS iaq_fact_archive (
            timeslot STRING,
            space_identifier STRING,
            level STRING,
            building_identifier STRING,
            metric STRING,
            value DOUBLE,
            kafka_offset BIGINT,
            source STRING,
            created_at STRING,
            updated_at STRING
        )
        PARTITIONED BY (year STRING, month STRING)
        ROW FORMAT DELIMITED
        FIELDS TERMINATED BY ','
        STORED AS TEXTFILE
        LOCATION '/data/etl_archive/iaq_fact/';
        
        -- IAQ wide table
        CREATE EXTERNAL TABLE IF NOT EXISTS iaq_wide_archive (
            timeslot STRING,
            space_identifier STRING,
            level STRING,
            building_identifier STRING,
            co2 DOUBLE,
            humidity DOUBLE,
            temperature DOUBLE,
            occupancy DOUBLE,
            outdoor_co2 DOUBLE,
            academic_term STRING,
            is_public_holiday BOOLEAN,
            is_school_holiday BOOLEAN,
            time_of_day_category STRING,
            created_at STRING,
            updated_at STRING
        )
        PARTITIONED BY (year STRING, month STRING)
        ROW FORMAT DELIMITED
        FIELDS TERMINATED BY ','
        STORED AS TEXTFILE
        LOCATION '/data/etl_archive/iaq_wide/';
        
        -- IAQ predictions table
        CREATE EXTERNAL TABLE IF NOT EXISTS iaq_predictions_archive (
            timeslot STRING,
            space_identifier STRING,
            level STRING,
            building_identifier STRING,
            predicted_co2 DOUBLE,
            predicted_humidity DOUBLE,
            predicted_temperature DOUBLE,
            predicted_occupancy DOUBLE,
            confidence_score DOUBLE,
            created_at STRING
        )
        PARTITIONED BY (year STRING, month STRING)
        ROW FORMAT DELIMITED
        FIELDS TERMINATED BY ','
        STORED AS TEXTFILE
        LOCATION '/data/etl_archive/iaq_predictions/';
        """

        # execute SQL
        cmd_tables = f"docker exec hive-server hive -e '{tables_sql}'"
        result = subprocess.run(cmd_tables, shell=True,
                                capture_output=True, text=True)

        if result.returncode == 0:
            print("  Hive tables created successfully")
            return True
        else:
            print(f"  Hive table creation failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"  Exception creating Hive tables: {e}")
        return False


def add_partitions():
    """Add partitions to Hive tables"""
    print("Adding partitions...")

    try:
        partitions_sql = """
        USE etl_archive;
        
        -- Add partitions for iaq_fact
        ALTER TABLE iaq_fact_archive ADD IF NOT EXISTS PARTITION (year='2024', month='12');
        
        -- Add partitions for iaq_wide
        ALTER TABLE iaq_wide_archive ADD IF NOT EXISTS PARTITION (year='2024', month='12');
        
        -- Add partitions for iaq_predictions
        ALTER TABLE iaq_predictions_archive ADD IF NOT EXISTS PARTITION (year='2024', month='12');
        """

        cmd_partitions = f"docker exec hive-server hive -e '{partitions_sql}'"
        result = subprocess.run(
            cmd_partitions, shell=True, capture_output=True, text=True)

        if result.returncode == 0:
            print("  Partitions added successfully")
            return True
        else:
            print(f"  Partition addition failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"  Exception adding partitions: {e}")
        return False


def verify_data():
    """Verify data in Hive tables"""
    print("Verifying data...")

    try:
        verify_sql = """
        USE etl_archive;
        
        SELECT 'iaq_fact' as table_name, COUNT(*) as row_count FROM iaq_fact_archive WHERE year='2024' AND month='12'
        UNION ALL
        SELECT 'iaq_wide' as table_name, COUNT(*) as row_count FROM iaq_wide_archive WHERE year='2024' AND month='12'
        UNION ALL
        SELECT 'iaq_predictions' as table_name, COUNT(*) as row_count FROM iaq_predictions_archive WHERE year='2024' AND month='12';
        """

        cmd_verify = f"docker exec hive-server hive -e '{verify_sql}'"
        result = subprocess.run(cmd_verify, shell=True,
                                capture_output=True, text=True)

        if result.returncode == 0:
            print("  Data verification successful:")
            print(result.stdout)
            return True
        else:
            print(f"  Data verification failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"  Exception verifying data: {e}")
        return False


def main():
    """Main synchronization function"""
    print("Starting complete data synchronization...")
    start_time = datetime.now()

    # tables to synchronize
    tables = [
        'iaq_fact_v2',
        'iaq_wide_v2',
        'iaq_predictions_v2',
        'etl_job_log'
    ]

    total_rows = 0
    success_count = 0

    for table in tables:
        print(f"\nProcessing table: {table}")

        # export data
        csv_file, row_count = export_full_table(table)
        if csv_file and row_count > 0:
            total_rows += row_count

            # upload to HDFS
            if upload_full_data(csv_file, table, row_count):
                success_count += 1
                print(f"  Table {table} synchronized successfully")
            else:
                print(f"  Table {table} synchronization failed")
        else:
            print(f"  Table {table} export failed, skipping")

    # create Hive tables
    if success_count > 0:
        print(
            f"\nCreating Hive tables for {success_count} successful tables...")
        create_hive_tables()
        add_partitions()
        verify_data()

    end_time = datetime.now()
    duration = end_time - start_time

    print(f"\nSynchronization completed!")
    print(f"  Tables processed: {len(tables)}")
    print(f"  Tables successful: {success_count}")
    print(f"  Total rows: {total_rows:,}")
    print(f"  Duration: {duration}")

    if success_count == len(tables):
        print("  All tables synchronized successfully!")
        return True
    else:
        print(f"  {len(tables) - success_count} tables failed to synchronize")
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
