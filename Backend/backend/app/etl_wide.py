#!/usr/bin/env python3
"""
IAQ宽表ETL脚本 - Module D: 宽表DWD维护

功能：
1. 从iaq_fact长表读取数据
2. 转换为宽表格式
3. UPSERT到iaq_wide表
4. 支持增量同步和全量同步
"""

import logging
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
import json

import pandas as pd
from sqlalchemy import create_engine, text, func
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, select

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from app.models import IAQFact, IAQWide

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IAQWideTableETL:
    """
    IAQ宽表ETL处理器
    """
    
    def __init__(self):
        self.engine = create_engine(settings.SQLALCHEMY_DATABASE_URI)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        # 指标映射
        self.metric_mapping = {
            'CO2': 'co2',
            'Humidity': 'humidity', 
            'Temperature1': 'temp1',
            'Temperature2': 'temp2',
            'Occupancy': 'occupancy'
        }
        
        # 统计信息
        self.stats = {
            'processed_rows': 0,
            'inserted_rows': 0,
            'updated_rows': 0,
            'errors': 0,
            'start_time': None,
            'end_time': None
        }
    
    def get_last_sync_time(self) -> Optional[datetime]:
        """获取上次同步时间"""
        try:
            with Session(self.engine) as session:
                # 查询iaq_wide表的最新时间戳
                result = session.exec(
                    text("SELECT MAX(ts) as last_ts FROM iaq_wide")
                ).first()
                
                if result and result[0]:
                    return result[0]
                return None
                
        except Exception as e:
            logger.error(f"Error getting last sync time: {e}")
            return None
    
    def fetch_new_data(self, last_sync_time: Optional[datetime] = None, limit: int = 10000) -> pd.DataFrame:
        """获取新数据"""
        try:
            with Session(self.engine) as session:
                # 构建查询
                query = select(IAQFact)
                
                if last_sync_time:
                    query = query.where(IAQFact.ts > last_sync_time)
                
                query = query.order_by(IAQFact.ts).limit(limit)
                
                # 执行查询
                results = session.exec(query).all()
                
                if not results:
                    logger.info("No new data found")
                    return pd.DataFrame()
                
                # 转换为DataFrame
                data = []
                for row in results:
                    data.append({
                        'ts': row.ts,
                        'space': row.space,
                        'metric': row.metric,
                        'value': row.value,
                        'building': row.building,
                        'level': row.level
                    })
                
                df = pd.DataFrame(data)
                logger.info(f"Fetched {len(df)} new records")
                return df
                
        except Exception as e:
            logger.error(f"Error fetching new data: {e}")
            return pd.DataFrame()
    
    def transform_to_wide_format(self, df: pd.DataFrame) -> pd.DataFrame:
        """转换为宽表格式"""
        if df.empty:
            return df
        
        try:
            # 数据清洗
            df = df.copy()
            
            # 标准化指标名称
            df['metric'] = df['metric'].str.strip()
            
            # 过滤有效的指标
            valid_metrics = list(self.metric_mapping.keys())
            df = df[df['metric'].isin(valid_metrics)]
            
            if df.empty:
                logger.warning("No valid metrics found after filtering")
                return df
            
            # PIVOT转换
            wide_df = df.pivot_table(
                index=['ts', 'space'],
                columns='metric',
                values='value',
                aggfunc='first'  # 如果有重复，取第一个
            ).reset_index()
            
            # 重命名列
            wide_df.columns.name = None  # 移除列名索引
            wide_df = wide_df.rename(columns=self.metric_mapping)
            
            # 确保所有指标列都存在
            for col in self.metric_mapping.values():
                if col not in wide_df.columns:
                    wide_df[col] = None
            
            # 重新排序列
            column_order = ['ts', 'space'] + list(self.metric_mapping.values())
            wide_df = wide_df[column_order]
            
            logger.info(f"Transformed to wide format: {len(wide_df)} rows")
            return wide_df
            
        except Exception as e:
            logger.error(f"Error transforming to wide format: {e}")
            return pd.DataFrame()
    
    def upsert_to_wide_table(self, df: pd.DataFrame) -> bool:
        """UPSERT到宽表"""
        if df.empty:
            return True
        
        try:
            with Session(self.engine) as session:
                # 准备UPSERT语句
                upsert_sql = """
                INSERT INTO iaq_wide (ts, space, co2, humidity, temp1, temp2, occupancy)
                VALUES (:ts, :space, :co2, :humidity, :temp1, :temp2, :occupancy)
                ON CONFLICT (ts, space) DO UPDATE SET
                    co2 = COALESCE(EXCLUDED.co2, iaq_wide.co2),
                    humidity = COALESCE(EXCLUDED.humidity, iaq_wide.humidity),
                    temp1 = COALESCE(EXCLUDED.temp1, iaq_wide.temp1),
                    temp2 = COALESCE(EXCLUDED.temp2, iaq_wide.temp2),
                    occupancy = COALESCE(EXCLUDED.occupancy, iaq_wide.occupancy)
                """
                
                # 批量执行
                batch_size = 1000
                total_rows = len(df)
                
                for i in range(0, total_rows, batch_size):
                    batch_df = df.iloc[i:i+batch_size]
                    
                    for _, row in batch_df.iterrows():
                        try:
                            session.execute(text(upsert_sql), {
                                'ts': row['ts'],
                                'space': row['space'],
                                'co2': row['co2'],
                                'humidity': row['humidity'],
                                'temp1': row['temp1'],
                                'temp2': row['temp2'],
                                'occupancy': row['occupancy']
                            })
                            self.stats['processed_rows'] += 1
                            
                        except Exception as e:
                            logger.error(f"Error upserting row: {e}")
                            self.stats['errors'] += 1
                    
                    # 提交批次
                    session.commit()
                    logger.debug(f"Committed batch {i//batch_size + 1}")
                
                logger.info(f"Successfully upserted {self.stats['processed_rows']} rows")
                return True
                
        except Exception as e:
            logger.error(f"Error upserting to wide table: {e}")
            return False
    
    def run_incremental_sync(self, batch_size: int = 10000) -> bool:
        """运行增量同步"""
        logger.info("Starting incremental ETL sync...")
        self.stats['start_time'] = datetime.now()
        
        try:
            # 1. 获取上次同步时间
            last_sync_time = self.get_last_sync_time()
            logger.info(f"Last sync time: {last_sync_time}")
            
            # 2. 获取新数据
            df = self.fetch_new_data(last_sync_time, batch_size)
            if df.empty:
                logger.info("No new data to process")
                return True
            
            # 3. 转换为宽表格式
            wide_df = self.transform_to_wide_format(df)
            if wide_df.empty:
                logger.warning("No data after transformation")
                return True
            
            # 4. UPSERT到宽表
            success = self.upsert_to_wide_table(wide_df)
            
            self.stats['end_time'] = datetime.now()
            self._log_stats()
            
            return success
            
        except Exception as e:
            logger.error(f"Error in incremental sync: {e}")
            self.stats['errors'] += 1
            return False
    
    def run_full_sync(self, batch_size: int = 10000) -> bool:
        """运行全量同步"""
        logger.info("Starting full ETL sync...")
        self.stats['start_time'] = datetime.now()
        
        try:
            # 清空宽表
            with Session(self.engine) as session:
                session.execute(text("TRUNCATE TABLE iaq_wide"))
                session.commit()
                logger.info("Cleared iaq_wide table")
            
            # 获取所有数据
            df = self.fetch_new_data(None, batch_size)
            if df.empty:
                logger.info("No data to process")
                return True
            
            # 转换为宽表格式
            wide_df = self.transform_to_wide_format(df)
            if wide_df.empty:
                logger.warning("No data after transformation")
                return True
            
            # 插入到宽表
            success = self.upsert_to_wide_table(wide_df)
            
            self.stats['end_time'] = datetime.now()
            self._log_stats()
            
            return success
            
        except Exception as e:
            logger.error(f"Error in full sync: {e}")
            self.stats['errors'] += 1
            return False
    
    def _log_stats(self) -> None:
        """记录统计信息"""
        if not self.stats['start_time']:
            return
        
        duration = self.stats['end_time'] - self.stats['start_time']
        
        stats_msg = (
            f"ETL Statistics:\n"
            f"  Duration: {duration}\n"
            f"  Processed Rows: {self.stats['processed_rows']}\n"
            f"  Errors: {self.stats['errors']}\n"
            f"  Success Rate: {((self.stats['processed_rows'] - self.stats['errors']) / max(self.stats['processed_rows'], 1) * 100):.2f}%"
        )
        
        logger.info(stats_msg)
    
    def get_wide_table_stats(self) -> Dict[str, Any]:
        """获取宽表统计信息"""
        try:
            with Session(self.engine) as session:
                # 总行数
                total_rows = session.exec(text("SELECT COUNT(*) FROM iaq_wide")).first()[0]
                
                # 时间范围
                time_range = session.exec(text("SELECT MIN(ts), MAX(ts) FROM iaq_wide")).first()
                
                # 空间数量
                space_count = session.exec(text("SELECT COUNT(DISTINCT space) FROM iaq_wide")).first()[0]
                
                # 数据完整性统计
                completeness = session.exec(text("""
                    SELECT 
                        COUNT(*) as total_rows,
                        COUNT(co2) as co2_count,
                        COUNT(humidity) as humidity_count,
                        COUNT(temp1) as temp1_count,
                        COUNT(temp2) as temp2_count,
                        COUNT(occupancy) as occupancy_count
                    FROM iaq_wide
                """)).first()
                
                return {
                    'total_rows': total_rows,
                    'time_range': {
                        'min_ts': time_range[0] if time_range[0] else None,
                        'max_ts': time_range[1] if time_range[1] else None
                    },
                    'space_count': space_count,
                    'completeness': {
                        'co2_rate': completeness[1] / max(completeness[0], 1) * 100,
                        'humidity_rate': completeness[2] / max(completeness[0], 1) * 100,
                        'temp1_rate': completeness[3] / max(completeness[0], 1) * 100,
                        'temp2_rate': completeness[4] / max(completeness[0], 1) * 100,
                        'occupancy_rate': completeness[5] / max(completeness[0], 1) * 100
                    }
                }
                
        except Exception as e:
            logger.error(f"Error getting wide table stats: {e}")
            return {}


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='IAQ Wide Table ETL')
    parser.add_argument('--mode', choices=['incremental', 'full'], default='incremental',
                       help='ETL mode: incremental or full sync')
    parser.add_argument('--batch-size', type=int, default=10000,
                       help='Batch size for processing')
    parser.add_argument('--stats', action='store_true',
                       help='Show wide table statistics')
    
    args = parser.parse_args()
    
    etl = IAQWideTableETL()
    
    if args.stats:
        stats = etl.get_wide_table_stats()
        print(json.dumps(stats, indent=2, default=str))
        return
    
    if args.mode == 'full':
        success = etl.run_full_sync(args.batch_size)
    else:
        success = etl.run_incremental_sync(args.batch_size)
    
    if success:
        logger.info("ETL completed successfully")
        sys.exit(0)
    else:
        logger.error("ETL failed")
        sys.exit(1)


if __name__ == "__main__":
    main() 