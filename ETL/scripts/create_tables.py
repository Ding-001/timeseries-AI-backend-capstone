#!/usr/bin/env python3
"""
创建ETL数据库表结构
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from config.database import Base, engine
from models import (
    IAQFactV2, 
    IAQWideV2, 
    ElectricityFactV2,
    UNSWAcademicCalendar,
    AustraliaPublicHolidays,
    ETLJobLog
)

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_tables():
    """创建所有表"""
    try:
        logger.info("开始创建数据库表...")
        
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        
        logger.info("数据库表创建成功！")
        
        # 验证表是否创建成功
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name LIKE '%_v2' OR table_name LIKE '%calendar%' OR table_name LIKE '%holidays%'
                ORDER BY table_name;
            """))
            
            tables = [row[0] for row in result]
            logger.info(f"已创建的表: {', '.join(tables)}")
            
            # 检查必需的表是否都已创建
            required_tables = [
                'iaq_fact_v2', 
                'iaq_wide_v2', 
                'electricity_fact_v2',
                'unsw_academic_calendar',
                'australia_public_holidays',
                'etl_job_log'
            ]
            
            missing_tables = set(required_tables) - set(tables)
            if missing_tables:
                logger.warning(f"以下表未创建: {', '.join(missing_tables)}")
                return False
                
        return True
        
    except SQLAlchemyError as e:
        logger.error(f"创建表时出错: {str(e)}")
        return False


def drop_tables():
    """删除所有表（谨慎使用）"""
    try:
        confirm = input("确定要删除所有ETL表吗？这将删除所有数据！(yes/no): ")
        if confirm.lower() != 'yes':
            logger.info("取消删除操作")
            return
            
        logger.info("开始删除数据库表...")
        Base.metadata.drop_all(bind=engine)
        logger.info("数据库表删除成功！")
        
    except SQLAlchemyError as e:
        logger.error(f"删除表时出错: {str(e)}")


def show_table_info():
    """显示表结构信息"""
    try:
        with engine.connect() as conn:
            # 获取iaq_fact_v2表的列信息
            result = conn.execute(text("""
                SELECT 
                    column_name,
                    data_type,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_name = 'iaq_fact_v2'
                ORDER BY ordinal_position;
            """))
            
            logger.info("\n=== iaq_fact_v2 表结构 ===")
            for row in result:
                logger.info(f"{row[0]:<25} {row[1]:<20} {'NULL' if row[2] == 'YES' else 'NOT NULL':<10} {row[3] or ''}")
            
            # 获取iaq_wide_v2表的列信息
            result = conn.execute(text("""
                SELECT 
                    column_name,
                    data_type,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_name = 'iaq_wide_v2'
                ORDER BY ordinal_position;
            """))
            
            logger.info("\n=== iaq_wide_v2 表结构 ===")
            for row in result:
                logger.info(f"{row[0]:<25} {row[1]:<20} {'NULL' if row[2] == 'YES' else 'NOT NULL':<10} {row[3] or ''}")
                
    except SQLAlchemyError as e:
        logger.error(f"获取表信息时出错: {str(e)}")


def main():
    """主函数"""
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == 'drop':
            drop_tables()
        elif command == 'info':
            show_table_info()
        else:
            logger.error(f"未知命令: {command}")
            logger.info("用法: python create_tables.py [drop|info]")
    else:
        # 默认创建表
        success = create_tables()
        if success:
            show_table_info()
        else:
            sys.exit(1)


if __name__ == "__main__":
    main()