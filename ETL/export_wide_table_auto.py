#!/usr/bin/env python3
"""
自动导出PostgreSQL宽表数据到CSV文件
"""
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import sys
import os

# 添加父目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import settings


def main():
    """
    自动导出宽表数据到CSV
    """
    try:
        # 创建数据库连接
        print(f"连接到数据库: {settings.DATABASE_URL}")
        engine = create_engine(settings.DATABASE_URL)
        
        # 检查表是否存在
        check_query = f"""
        SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_name = '{settings.IAQ_WIDE_TABLE}'
        )
        """
        result = pd.read_sql_query(check_query, engine)
        
        if not result.iloc[0, 0]:
            print(f"❌ 表 {settings.IAQ_WIDE_TABLE} 不存在")
            return
        
        # 获取表的行数
        count_query = f"SELECT COUNT(*) as row_count FROM {settings.IAQ_WIDE_TABLE}"
        count_result = pd.read_sql_query(count_query, engine)
        row_count = count_result.iloc[0, 0]
        
        print(f"表 {settings.IAQ_WIDE_TABLE} 包含 {row_count:,} 行数据")
        
        # 构建查询语句
        query = f"SELECT * FROM {settings.IAQ_WIDE_TABLE}"
        
        # 读取数据
        print(f"正在从表 {settings.IAQ_WIDE_TABLE} 读取数据...")
        df = pd.read_sql_query(query, engine)
        
        # 显示数据信息
        print(f"成功读取 {len(df)} 行数据")
        print(f"数据列数: {len(df.columns)}")
        
        # 生成输出文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"iaq_wide_v2_export_{timestamp}.csv"
        output_path = os.path.join(os.path.dirname(__file__), output_filename)
        
        # 导出到CSV
        print(f"正在导出数据到 {output_filename}...")
        df.to_csv(output_path, index=False, encoding='utf-8')
        
        file_size_mb = os.path.getsize(output_path) / 1024 / 1024
        print(f"✅ 导出成功！")
        print(f"文件路径: {output_path}")
        print(f"文件大小: {file_size_mb:.2f} MB")
        
        # 显示数据样本
        print("\n数据样本 (前5行):")
        print(df.head().to_string())
        
        return output_path
        
    except Exception as e:
        print(f"❌ 导出失败: {str(e)}")
        raise


if __name__ == "__main__":
    print("=== PostgreSQL宽表数据自动导出工具 ===")
    main()