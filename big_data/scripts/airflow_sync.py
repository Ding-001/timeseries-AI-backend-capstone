#!/usr/bin/env python3
"""
Airflow data synchronization script
Simplified version, designed for Airflow environment
"""
import subprocess
import os
import sys
import json
import logging
from datetime import datetime

# configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_config():
    """Load Airflow environment configuration"""
    config_path = os.path.join(os.path.dirname(
        __file__), 'airflow_sync_config.json')
    with open(config_path, 'r') as f:
        return json.load(f)


def export_table_from_pg(table_name, limit=None):
    """Export table data from PostgreSQL"""
    config = load_config()

    # build export command
    limit_clause = f"LIMIT {limit}" if limit else ""
    export_cmd = f"""
    docker exec etl_db_1 psql -U postgres -d app -c "\\copy (SELECT * FROM {table_name} {limit_clause}) TO '/tmp/{table_name}_export.csv' WITH CSV HEADER"
    """

    try:
        result = subprocess.run(export_cmd, shell=True,
                                capture_output=True, text=True, timeout=300)
        if result.returncode == 0:
            # copy to local
            copy_cmd = f"docker cp etl_db_1:/tmp/{table_name}_export.csv /tmp/{table_name}_export.csv"
            subprocess.run(copy_cmd, shell=True, check=True)

            # check file
            if os.path.exists(f"/tmp/{table_name}_export.csv"):
                with open(f"/tmp/{table_name}_export.csv", 'r') as f:
                    lines = sum(1 for _ in f) - 1  # subtract header line
                logger.info(f"Export successful: {table_name} ({lines} rows)")
                return f"/tmp/{table_name}_export.csv", lines
            else:
                raise Exception("Export file does not exist")
        else:
            raise Exception(f"Export failed: {result.stderr}")

    except Exception as e:
        logger.error(f"Failed to export table {table_name}: {e}")
        return None, 0


def upload_to_hdfs(csv_file, table_name):
    """Upload CSV to HDFS"""
    if not csv_file or not os.path.exists(csv_file):
        return False

    try:
        # HDFS path mapping
        hdfs_paths = {
            'iaq_fact_v2': '/data/etl_archive/iaq_fact/year=2024/month=12',
            'iaq_wide_v2': '/data/etl_archive/iaq_wide/year=2024/month=12',
            'iaq_predictions_v2': '/data/etl_archive/iaq_predictions/year=2024/month=12',
            'etl_job_log': '/data/etl_archive/etl_job_log'
        }

        hdfs_path = hdfs_paths.get(table_name)
        if not hdfs_path:
            raise Exception(f"Unknown table name: {table_name}")

        # create HDFS directory
        cmd_mkdir = f"docker exec hadoop-namenode hdfs dfs -mkdir -p {hdfs_path}"
        subprocess.run(cmd_mkdir, shell=True, check=True)

        # copy file to namenode container
        container_file = f"/tmp/{os.path.basename(csv_file)}"
        cmd_cp = f"docker cp {csv_file} hadoop-namenode:{container_file}"
        subprocess.run(cmd_cp, shell=True, check=True)

        # delete old file (if exists)
        hdfs_file = f"{hdfs_path}/{os.path.basename(csv_file)}"
        cmd_rm = f"docker exec hadoop-namenode hdfs dfs -rm {hdfs_file} 2>/dev/null || true"
        subprocess.run(cmd_rm, shell=True)

        # upload to HDFS
        cmd_put = f"docker exec hadoop-namenode hdfs dfs -put {container_file} {hdfs_file}"
        result = subprocess.run(cmd_put, shell=True,
                                capture_output=True, text=True)

        if result.returncode == 0:
            logger.info(f"HDFS upload successful: {hdfs_file}")

            # cleanup
            os.remove(csv_file)
            subprocess.run(
                f"docker exec hadoop-namenode rm {container_file}", shell=True)
            return True
        else:
            raise Exception(f"HDFS upload failed: {result.stderr}")

    except Exception as e:
        logger.error(f"Failed to upload {table_name} to HDFS: {e}")
        return False


def refresh_hive_partition(table_name):
    """Refresh Hive partition"""
    partition_tables = ['iaq_fact_v2', 'iaq_wide_v2', 'iaq_predictions_v2']

    if table_name not in partition_tables:
        return True  # skip non-partitioned tables

    hive_table_map = {
        'iaq_fact_v2': 'etl_archive.iaq_fact_archive',
        'iaq_wide_v2': 'etl_archive.iaq_wide_archive',
        'iaq_predictions_v2': 'etl_archive.iaq_predictions_archive'
    }

    hive_table = hive_table_map.get(table_name)
    if not hive_table:
        return False

    try:
        # delete old partition
        cmd_drop = f"""docker exec hive-server hive -e "ALTER TABLE {hive_table} DROP IF EXISTS PARTITION (year=2024, month=12);" """
        subprocess.run(cmd_drop, shell=True, capture_output=True)

        # add new partition
        hdfs_path = f"/data/etl_archive/{table_name.replace('_v2', '').replace('iaq_', '').replace('_', '_')}/year=2024/month=12"
        cmd_add = f"""docker exec hive-server hive -e "ALTER TABLE {hive_table} ADD PARTITION (year=2024, month=12) LOCATION '{hdfs_path}';" """
        result = subprocess.run(cmd_add, shell=True,
                                capture_output=True, text=True)

        if result.returncode == 0:
            logger.info(f"Hive partition refresh successful: {hive_table}")
            return True
        else:
            logger.warning(f"Hive partition refresh failed: {result.stderr}")
            return False

    except Exception as e:
        logger.error(f"Hive partition operation failed: {e}")
        return False


def sync_table(table_name):
    """Synchronize single table"""
    logger.info(f"Starting table synchronization: {table_name}")

    try:
        # 1. export data
        csv_file, row_count = export_table_from_pg(
            table_name, limit=50000)  # limit rows to avoid timeout
        if not csv_file:
            raise Exception("Data export failed")

        # 2. upload to HDFS
        if not upload_to_hdfs(csv_file, table_name):
            raise Exception("HDFS upload failed")

        # 3. refresh Hive partition
        if not refresh_hive_partition(table_name):
            logger.warning("Hive partition refresh failed, but data uploaded")

        logger.info(
            f"Table synchronization completed: {table_name} ({row_count} rows)")
        return True

    except Exception as e:
        logger.error(f"Table synchronization failed: {table_name} - {e}")
        return False


def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python airflow_sync.py <table_name>")
        sys.exit(1)

    table_name = sys.argv[1]

    if sync_table(table_name):
        logger.info(f"Synchronization successful: {table_name}")
        sys.exit(0)
    else:
        logger.error(f"Synchronization failed: {table_name}")
        sys.exit(1)


if __name__ == '__main__':
    main()
