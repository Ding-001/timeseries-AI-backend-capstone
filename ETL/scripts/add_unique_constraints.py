#!/usr/bin/env python3
"""
添加唯一约束到现有表
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from config.database import engine
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_unique_constraints():
    """添加唯一约束"""
    
    with engine.connect() as conn:
        try:
            # 为长表添加唯一约束
            logger.info("为长表添加唯一约束...")
            conn.execute(text("""
                ALTER TABLE iaq_fact_v2 
                ADD CONSTRAINT uq_iaq_fact_v2_unique 
                UNIQUE (timeslot, space_identifier, metric)
            """))
            logger.info("长表唯一约束添加成功")
            
        except Exception as e:
            if "already exists" in str(e):
                logger.info("长表唯一约束已存在")
            else:
                logger.error(f"添加长表唯一约束失败: {e}")
        
        try:
            # 为宽表添加唯一约束
            logger.info("为宽表添加唯一约束...")
            conn.execute(text("""
                ALTER TABLE iaq_wide_v2 
                ADD CONSTRAINT uq_iaq_wide_v2_unique 
                UNIQUE (timeslot, space_identifier)
            """))
            logger.info("宽表唯一约束添加成功")
            
        except Exception as e:
            if "already exists" in str(e):
                logger.info("宽表唯一约束已存在")
            else:
                logger.error(f"添加宽表唯一约束失败: {e}")
        
        logger.info("所有约束应用完成")

if __name__ == "__main__":
    add_unique_constraints()