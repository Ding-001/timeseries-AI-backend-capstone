#!/usr/bin/env python3
"""
Airflow专用数据同步脚本
简化版本，专为Airflow环境设计
"""
import subprocess
import os
import sys
import json
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_config():
    """加载Airflow环境配置"""
    config_path = os.path.join(os.path.dirname(__file__), 'airflow_sync_config.json')
    with open(config_path, 'r') as f:
        return json.load(f)

def export_table_from_pg(table_name, limit=None):
    """从PostgreSQL导出表数据"""
    config = load_config()
    
    # 构建导出命令
    limit_clause = f"LIMIT {limit}" if limit else ""
    export_cmd = f"""
    docker exec etl_db_1 psql -U postgres -d app -c "\\copy (SELECT * FROM {table_name} {limit_clause}) TO '/tmp/{table_name}_export.csv' WITH CSV HEADER"
    """
    
    try:
        result = subprocess.run(export_cmd, shell=True, capture_output=True, text=True, timeout=300)
        if result.returncode == 0:
            # 复制到本地
            copy_cmd = f"docker cp etl_db_1:/tmp/{table_name}_export.csv /tmp/{table_name}_export.csv"
            subprocess.run(copy_cmd, shell=True, check=True)
            
            # 检查文件
            if os.path.exists(f"/tmp/{table_name}_export.csv"):
                with open(f"/tmp/{table_name}_export.csv", 'r') as f:
                    lines = sum(1 for _ in f) - 1  # 减去头行
                logger.info(f"导出成功: {table_name} ({lines} 行)")
                return f"/tmp/{table_name}_export.csv", lines
            else:
                raise Exception("导出文件不存在")
        else:
            raise Exception(f"导出失败: {result.stderr}")
            
    except Exception as e:
        logger.error(f"导出表 {table_name} 失败: {e}")
        return None, 0

def upload_to_hdfs(csv_file, table_name):
    """上传CSV到HDFS"""
    if not csv_file or not os.path.exists(csv_file):
        return False
    
    try:
        # HDFS路径映射
        hdfs_paths = {
            'iaq_fact_v2': '/data/etl_archive/iaq_fact/year=2024/month=12',
            'iaq_wide_v2': '/data/etl_archive/iaq_wide/year=2024/month=12',
            'iaq_predictions_v2': '/data/etl_archive/iaq_predictions/year=2024/month=12',
            'etl_job_log': '/data/etl_archive/etl_job_log'
        }
        
        hdfs_path = hdfs_paths.get(table_name)
        if not hdfs_path:
            raise Exception(f"未知表名: {table_name}")
        
        # 创建HDFS目录
        cmd_mkdir = f"docker exec hadoop-namenode hdfs dfs -mkdir -p {hdfs_path}"
        subprocess.run(cmd_mkdir, shell=True, check=True)
        
        # 复制文件到namenode容器
        container_file = f"/tmp/{os.path.basename(csv_file)}"
        cmd_cp = f"docker cp {csv_file} hadoop-namenode:{container_file}"
        subprocess.run(cmd_cp, shell=True, check=True)
        
        # 删除旧文件（如果存在）
        hdfs_file = f"{hdfs_path}/{os.path.basename(csv_file)}"
        cmd_rm = f"docker exec hadoop-namenode hdfs dfs -rm {hdfs_file} 2>/dev/null || true"
        subprocess.run(cmd_rm, shell=True)
        
        # 上传到HDFS
        cmd_put = f"docker exec hadoop-namenode hdfs dfs -put {container_file} {hdfs_file}"
        result = subprocess.run(cmd_put, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info(f"HDFS上传成功: {hdfs_file}")
            
            # 清理
            os.remove(csv_file)
            subprocess.run(f"docker exec hadoop-namenode rm {container_file}", shell=True)
            return True
        else:
            raise Exception(f"HDFS上传失败: {result.stderr}")
            
    except Exception as e:
        logger.error(f"上传 {table_name} 到HDFS失败: {e}")
        return False

def refresh_hive_partition(table_name):
    """刷新Hive分区"""
    partition_tables = ['iaq_fact_v2', 'iaq_wide_v2', 'iaq_predictions_v2']
    
    if table_name not in partition_tables:
        return True  # 非分区表跳过
    
    hive_table_map = {
        'iaq_fact_v2': 'etl_archive.iaq_fact_archive',
        'iaq_wide_v2': 'etl_archive.iaq_wide_archive',
        'iaq_predictions_v2': 'etl_archive.iaq_predictions_archive'
    }
    
    hive_table = hive_table_map.get(table_name)
    if not hive_table:
        return False
    
    try:
        # 删除旧分区
        cmd_drop = f"""docker exec hive-server hive -e "ALTER TABLE {hive_table} DROP IF EXISTS PARTITION (year=2024, month=12);" """
        subprocess.run(cmd_drop, shell=True, capture_output=True)
        
        # 添加新分区
        hdfs_path = f"/data/etl_archive/{table_name.replace('_v2', '').replace('iaq_', '').replace('_', '_')}/year=2024/month=12"
        cmd_add = f"""docker exec hive-server hive -e "ALTER TABLE {hive_table} ADD PARTITION (year=2024, month=12) LOCATION '{hdfs_path}';" """
        result = subprocess.run(cmd_add, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            logger.info(f"Hive分区刷新成功: {hive_table}")
            return True
        else:
            logger.warning(f"Hive分区刷新失败: {result.stderr}")
            return False
            
    except Exception as e:
        logger.error(f"Hive分区操作失败: {e}")
        return False

def sync_table(table_name):
    """同步单个表"""
    logger.info(f"开始同步表: {table_name}")
    
    try:
        # 1. 导出数据
        csv_file, row_count = export_table_from_pg(table_name, limit=50000)  # 限制行数避免超时
        if not csv_file:
            raise Exception("数据导出失败")
        
        # 2. 上传到HDFS
        if not upload_to_hdfs(csv_file, table_name):
            raise Exception("HDFS上传失败")
        
        # 3. 刷新Hive分区
        if not refresh_hive_partition(table_name):
            logger.warning("Hive分区刷新失败，但数据已上传")
        
        logger.info(f"表同步完成: {table_name} ({row_count} 行)")
        return True
        
    except Exception as e:
        logger.error(f"表同步失败: {table_name} - {e}")
        return False

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("Usage: python airflow_sync.py <table_name>")
        sys.exit(1)
    
    table_name = sys.argv[1]
    
    if sync_table(table_name):
        logger.info(f"同步成功: {table_name}")
        sys.exit(0)
    else:
        logger.error(f"同步失败: {table_name}")
        sys.exit(1)

if __name__ == '__main__':
    main()