#!/usr/bin/env python3
"""
创建ETL数据库表结构
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.database import engine, Base
from models import IAQFactV2, IAQWideV2, ETLJobLog
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_tables():
    """创建所有表"""
    try:
        logger.info("开始创建数据库表结构...")
        Base.metadata.create_all(bind=engine)
        logger.info("数据库表结构创建成功")
        
        # 验证表是否创建成功
        with engine.connect() as conn:
            result = conn.execute("""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = 'public' 
                ORDER BY table_name
            """)
            tables = [row[0] for row in result]
            logger.info(f"创建的表: {tables}")
            
    except Exception as e:
        logger.error(f"创建表失败: {e}")
        raise

if __name__ == "__main__":
    create_tables()