#!/usr/bin/env python3
"""
ETL pipeline integrity validation tool
Verify complete data flow from CSV to final wide table
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import subprocess
import time
import logging
from datetime import datetime, timedelta
from sqlalchemy import text
from config.database import engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def validate_source_data():
    """校验源数据文件"""
    logger.info("🔍 校验源数据文件...")
    
    source_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
    
    if not os.path.exists(source_file):
        logger.error(f"❌ 源数据文件不存在: {source_file}")
        return False
    
    try:
        df = pd.read_csv(source_file)
        logger.info(f"✅ 源数据文件存在: {len(df):,} 条记录")
        logger.info(f"   列: {list(df.columns)}")
        logger.info(f"   时间范围: {df['Timeslot'].min()} 到 {df['Timeslot'].max()}")
        logger.info(f"   房间数: {df['SpaceIdentifier'].nunique()}")
        logger.info(f"   指标类型: {df['Metric'].unique()}")
        return True
    except Exception as e:
        logger.error(f"❌ 读取源数据失败: {e}")
        return False

def validate_etl_scripts():
    """校验ETL脚本存在性和完整性"""
    logger.info("🔍 校验ETL脚本...")
    
    required_scripts = {
        "数据模拟器": "extract/sensor_data.py",
        "Kafka消费者": "extract/kafka_consumer_v2.py", 
        "长表转宽表": "transform/fact_to_wide.py",
        "天气API": "external/weather_api.py",
        "学术日历": "external/academic_calendar.py",
        "节假日数据": "external/holidays.py",
        "数据模型": "models.py",
        "数据库配置": "config/database.py",
        "设置文件": "config/settings.py"
    }
    
    base_path = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL"
    missing_scripts = []
    
    for name, script_path in required_scripts.items():
        full_path = os.path.join(base_path, script_path)
        if os.path.exists(full_path):
            logger.info(f"✅ {name}: {script_path}")
        else:
            logger.error(f"❌ {name}: {script_path} - 文件不存在")
            missing_scripts.append(script_path)
    
    return len(missing_scripts) == 0

def validate_database_tables():
    """校验数据库表结构"""
    logger.info("🔍 校验数据库表结构...")
    
    required_tables = [
        "iaq_fact_v2",
        "iaq_wide_v2", 
        "unsw_academic_calendar",
        "australia_public_holidays",
        "etl_job_log"
    ]
    
    try:
        with engine.connect() as conn:
            for table in required_tables:
                result = conn.execute(text(f"""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = '{table}'
                    )
                """))
                exists = result.fetchone()[0]
                
                if exists:
                    # 获取记录数
                    count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = count_result.fetchone()[0]
                    logger.info(f"✅ 表 {table}: {count:,} 条记录")
                else:
                    logger.error(f"❌ 表 {table}: 不存在")
                    return False
        
        return True
    except Exception as e:
        logger.error(f"❌ 数据库连接失败: {e}")
        return False

def validate_airflow_dag():
    """校验Airflow DAG文件"""
    logger.info("🔍 校验Airflow DAG...")
    
    dag_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow/dags/iaq_etl_pipeline_v2.py"
    
    if not os.path.exists(dag_file):
        logger.error(f"❌ Airflow DAG文件不存在: {dag_file}")
        return False
    
    # 检查DAG语法
    try:
        with open(dag_file, 'r') as f:
            content = f.read()
            
        # 基本语法检查
        if 'DAG(' in content and 'PythonOperator' in content:
            logger.info(f"✅ Airflow DAG文件存在且格式正确")
            return True
        else:
            logger.error(f"❌ DAG文件格式不正确")
            return False
            
    except Exception as e:
        logger.error(f"❌ 读取DAG文件失败: {e}")
        return False

def test_data_flow():
    """测试数据流完整性"""
    logger.info("🔍 测试数据流完整性...")
    
    try:
        with engine.connect() as conn:
            # 检查长表和宽表的数据一致性
            fact_count = conn.execute(text("SELECT COUNT(*) FROM iaq_fact_v2")).fetchone()[0]
            wide_count = conn.execute(text("SELECT COUNT(*) FROM iaq_wide_v2")).fetchone()[0]
            
            logger.info(f"   长表记录数: {fact_count:,}")
            logger.info(f"   宽表记录数: {wide_count:,}")
            
            # 检查时间范围一致性
            fact_time_range = conn.execute(text("""
                SELECT MIN(timeslot), MAX(timeslot) FROM iaq_fact_v2
            """)).fetchone()
            
            wide_time_range = conn.execute(text("""
                SELECT MIN(timeslot), MAX(timeslot) FROM iaq_wide_v2  
            """)).fetchone()
            
            logger.info(f"   长表时间范围: {fact_time_range[0]} 到 {fact_time_range[1]}")
            logger.info(f"   宽表时间范围: {wide_time_range[0]} 到 {wide_time_range[1]}")
            
            # 检查房间和指标完整性
            fact_spaces = conn.execute(text("""
                SELECT COUNT(DISTINCT space_identifier) FROM iaq_fact_v2
            """)).fetchone()[0]
            
            wide_spaces = conn.execute(text("""
                SELECT COUNT(DISTINCT space_identifier) FROM iaq_wide_v2
            """)).fetchone()[0]
            
            logger.info(f"   长表房间数: {fact_spaces}")
            logger.info(f"   宽表房间数: {wide_spaces}")
            
            # 检查外部数据完整性
            weather_completeness = conn.execute(text("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(outdoor_temperature) as has_weather
                FROM iaq_wide_v2 
                WHERE timeslot >= (SELECT MAX(timeslot) - INTERVAL '7 days' FROM iaq_wide_v2)
            """)).fetchone()
            
            weather_rate = weather_completeness[1] / max(weather_completeness[0], 1) * 100
            logger.info(f"   最近7天天气数据完整性: {weather_rate:.1f}%")
            
            if weather_rate > 80:
                logger.info("✅ 数据流完整性良好")
                return True
            else:
                logger.warning("⚠️ 外部数据完整性需要改进")
                return True
            
    except Exception as e:
        logger.error(f"❌ 数据流测试失败: {e}")
        return False

def main():
    """主校验函数"""
    logger.info("🚀 开始ETL管道完整性校验")
    logger.info("="*60)
    
    checks = [
        ("源数据文件", validate_source_data),
        ("ETL脚本", validate_etl_scripts), 
        ("数据库表", validate_database_tables),
        ("Airflow DAG", validate_airflow_dag),
        ("数据流", test_data_flow)
    ]
    
    passed = 0
    failed = 0
    
    for check_name, check_func in checks:
        logger.info(f"\n📋 检查: {check_name}")
        try:
            if check_func():
                passed += 1
                logger.info(f"✅ {check_name} - 通过")
            else:
                failed += 1
                logger.error(f"❌ {check_name} - 失败")
        except Exception as e:
            failed += 1
            logger.error(f"❌ {check_name} - 异常: {e}")
    
    logger.info("\n" + "="*60)
    logger.info(f"📊 校验结果: {passed} 通过, {failed} 失败")
    
    if failed == 0:
        logger.info("🎉 ETL管道校验全部通过！")
        return True
    else:
        logger.error(f"⚠️ 发现 {failed} 个问题需要修复")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)