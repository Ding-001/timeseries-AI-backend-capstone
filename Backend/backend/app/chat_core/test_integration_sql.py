#!/usr/bin/env python3
"""
集成测试脚本：测试真实的数据库连接和SQL执行
使用方法：
1. 确保Docker数据库已启动
2. 运行: python test_integration_sql.py
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from sqlmodel import create_engine, Session
from app.core.config import settings
from app.chat_core.execute_sql import execute_sql

def test_real_database():
    """测试真实数据库连接"""
    try:
        # 创建数据库引擎
        engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))
        
        # 测试连接
        with Session(engine) as session:
            print("✅ 数据库连接成功")
            
            # 测试简单查询
            test_sql = "SELECT 1 as test_value"
            result = execute_sql(session, test_sql)
            
            if result:
                print(f"✅ 基础SQL执行成功: {result}")
            else:
                print("❌ 基础SQL执行失败")
                return False
            
            # 测试iaq_fact_v2表是否存在
            try:
                test_sql = "SELECT COUNT(*) as count FROM iaq_fact_v2 LIMIT 1"
                result = execute_sql(session, test_sql)
                
                if result:
                    print(f"✅ iaq_fact_v2表查询成功: {result}")
                else:
                    print("⚠️  iaq_fact_v2表可能不存在或为空")
                    
            except Exception as e:
                print(f"⚠️  iaq_fact_v2表查询失败: {e}")
                print("   这可能是因为表还没有创建或没有数据")
            
            # 测试表结构
            try:
                test_sql = """
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'iaq_fact_v2'
                ORDER BY ordinal_position
                """
                result = execute_sql(session, test_sql)
                
                if result:
                    print("✅ 表结构查询成功:")
                    for row in result:
                        print(f"   {row['column_name']}: {row['data_type']}")
                else:
                    print("⚠️  无法获取表结构信息")
                    
            except Exception as e:
                print(f"⚠️  表结构查询失败: {e}")
            
            return True
            
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        print("请确保:")
        print("1. Docker容器已启动")
        print("2. 环境变量配置正确")
        print("3. 数据库服务正常运行")
        return False

if __name__ == "__main__":
    print("开始集成测试...")
    success = test_real_database()
    
    if success:
        print("\n🎉 集成测试通过！")
    else:
        print("\n💥 集成测试失败！")
        sys.exit(1) 