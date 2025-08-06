#!/usr/bin/env python3
"""
完整数据同步 - 同步所有数据到Hadoop
"""
import subprocess
import os
from datetime import datetime

def export_full_table(table_name):
    """导出完整表数据"""
    print(f"🔄 导出完整表: {table_name}")
    
    csv_file = f"/tmp/{table_name}_full_export.csv"
    
    # 导出全部数据
    cmd = f"""docker exec etl_db_1 psql -U postgres -d app -c "\\copy (SELECT * FROM {table_name}) TO '/tmp/{table_name}_full_export.csv' WITH CSV HEADER" """
    
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            # 复制到宿主机
            copy_cmd = f"docker cp etl_db_1:/tmp/{table_name}_full_export.csv {csv_file}"
            subprocess.run(copy_cmd, shell=True, check=True)
            
            if os.path.exists(csv_file):
                size = os.path.getsize(csv_file)
                with open(csv_file, 'r') as f:
                    lines = sum(1 for _ in f) - 1  # 减去头行
                print(f"  ✅ 导出成功: {lines} 行, {size/1024/1024:.2f}MB")
                return csv_file, lines
            else:
                print(f"  ❌ 文件不存在")
                return None, 0
        else:
            print(f"  ❌ 导出失败: {result.stderr}")
            return None, 0
            
    except Exception as e:
        print(f"  ❌ 异常: {e}")
        return None, 0

def upload_full_data(csv_file, table_name, row_count):
    """上传完整数据到HDFS"""
    if not csv_file or not os.path.exists(csv_file) or row_count == 0:
        print(f"  ⏭️ 跳过空表: {table_name}")
        return False
    
    try:
        # HDFS路径映射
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
            print(f"  ❌ 未知表: {table_name}")
            return False
        
        print(f"  📤 上传到HDFS: {hdfs_path}")
        
        # 清理旧数据
        cmd_rm = f"docker exec hadoop-namenode hdfs dfs -rm -r {hdfs_path} 2>/dev/null || true"
        subprocess.run(cmd_rm, shell=True)
        
        # 创建目录
        cmd_mkdir = f"docker exec hadoop-namenode hdfs dfs -mkdir -p {hdfs_path}"
        subprocess.run(cmd_mkdir, shell=True, check=True)
        
        # 复制文件到容器
        container_file = f"/tmp/{os.path.basename(csv_file)}"
        cmd_cp = f"docker cp {csv_file} hadoop-namenode:{container_file}"
        subprocess.run(cmd_cp, shell=True, check=True)
        
        # 上传到HDFS
        hdfs_file = f"{hdfs_path}/{os.path.basename(csv_file)}"
        cmd_put = f"docker exec hadoop-namenode hdfs dfs -put {container_file} {hdfs_file}"
        result = subprocess.run(cmd_put, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            # 检查HDFS文件大小
            cmd_stat = f"docker exec hadoop-namenode hdfs dfs -du -h {hdfs_file}"
            stat_result = subprocess.run(cmd_stat, shell=True, capture_output=True, text=True)
            print(f"  ✅ HDFS上传成功: {stat_result.stdout.strip()}")
        else:
            print(f"  ❌ HDFS上传失败: {result.stderr}")
            return False
        
        # 清理
        os.remove(csv_file)
        subprocess.run(f"docker exec hadoop-namenode rm {container_file}", shell=True)
        
        return True
        
    except Exception as e:
        print(f"  ❌ 上传异常: {e}")
        return False

def refresh_hive_partitions():
    """刷新Hive分区"""
    print("🔄 刷新Hive分区...")
    
    partition_tables = [
        'etl_archive.iaq_fact_archive',
        'etl_archive.iaq_wide_archive', 
        'etl_archive.iaq_predictions_archive',
        'etl_archive.electricity_fact_archive'
    ]
    
    for table in partition_tables:
        try:
            # 删除旧分区
            cmd_drop = f"""docker exec hive-server hive -e "ALTER TABLE {table} DROP IF EXISTS PARTITION (year=2024, month=12);" """
            subprocess.run(cmd_drop, shell=True, capture_output=True)
            
            # 添加新分区
            hdfs_path = f"/data/etl_archive/{table.split('.')[1].replace('_archive', '')}/year=2024/month=12"
            cmd_add = f"""docker exec hive-server hive -e "ALTER TABLE {table} ADD PARTITION (year=2024, month=12) LOCATION '{hdfs_path}';" """
            result = subprocess.run(cmd_add, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"  ✅ 分区刷新: {table}")
            else:
                print(f"  ❌ 分区失败: {table} - {result.stderr}")
                
        except Exception as e:
            print(f"  ❌ 分区异常: {table} - {e}")

def verify_all_data():
    """验证所有数据"""
    print("🔍 验证Hive数据...")
    
    tables = [
        ('etl_archive.iaq_fact_archive', 172900, True),
        ('etl_archive.iaq_wide_archive', 43191, True),
        ('etl_archive.iaq_predictions_archive', 3024, True),
        ('etl_archive.etl_job_log_archive', 20, False)
    ]
    
    for hive_table, expected_rows, is_partitioned in tables:
        try:
            if is_partitioned:
                sql = f"SELECT COUNT(*) FROM {hive_table} WHERE year=2024 AND month=12"
            else:
                sql = f"SELECT COUNT(*) FROM {hive_table}"
            
            cmd = f"""docker exec hive-server hive -e "{sql}" 2>/dev/null | grep -E '^[0-9]+$' | tail -1"""
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0 and result.stdout.strip():
                actual_rows = int(result.stdout.strip())
                success_rate = (actual_rows / expected_rows) * 100 if expected_rows > 0 else 0
                print(f"  📊 {hive_table}: {actual_rows:,} 行 ({success_rate:.1f}%)")
            else:
                print(f"  ❌ {hive_table}: 查询失败")
                
        except Exception as e:
            print(f"  ❌ {hive_table}: 验证异常 - {e}")

def show_hdfs_summary():
    """显示HDFS存储摘要"""
    print("💾 HDFS存储摘要:")
    
    cmd = "docker exec hadoop-namenode hdfs dfs -du -h /data/etl_archive/"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(result.stdout)
    else:
        print("  ❌ 无法获取HDFS使用情况")

def main():
    print("🚀 === 完整ETL数据同步到Hadoop === 🚀\n")
    
    # 主要表（有大量数据的）
    main_tables = ['iaq_fact_v2', 'iaq_wide_v2', 'iaq_predictions_v2', 'etl_job_log']
    
    success_count = 0
    total_rows = 0
    
    for table_name in main_tables:
        print(f"\n{'='*50}")
        print(f"处理表: {table_name}")
        
        # 1. 导出完整数据
        csv_file, row_count = export_full_table(table_name)
        if not csv_file:
            continue
        
        total_rows += row_count
        
        # 2. 上传到HDFS
        if upload_full_data(csv_file, table_name, row_count):
            success_count += 1
            print(f"  ✅ 表同步成功!")
        else:
            print(f"  ❌ 表同步失败!")
    
    print(f"\n{'='*50}")
    print("🔄 后处理...")
    
    # 3. 刷新Hive分区
    refresh_hive_partitions()
    
    # 4. 验证数据
    print()
    verify_all_data()
    
    # 5. 显示存储摘要
    print()
    show_hdfs_summary()
    
    print(f"\n🎉 同步完成!")
    print(f"📊 成功: {success_count}/{len(main_tables)} 个表")
    print(f"📝 总行数: {total_rows:,} 行")
    print(f"🌐 Web UI访问:")
    print(f"   - HDFS: http://localhost:9870")
    print(f"   - Hive: http://localhost:10002") 
    print(f"   - Spark: http://localhost:8080")

if __name__ == '__main__':
    main()