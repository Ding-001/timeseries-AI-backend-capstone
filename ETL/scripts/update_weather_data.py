#!/usr/bin/env python3
"""
批量更新数据库中的天气数据
"""
import sys
sys.path.append('/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL')

import logging
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text, update
from sqlalchemy.orm import sessionmaker
from external.weather_api import WeatherDataService
import time

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 数据库连接
DATABASE_URL = "postgresql://postgres:changethis@localhost:5433/app"
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

def update_weather_batch(start_date: datetime, end_date: datetime):
    """批量更新指定日期范围的天气数据"""
    session = Session()
    weather_service = WeatherDataService()
    
    try:
        # 获取需要更新的日期列表
        query = text("""
            SELECT DISTINCT DATE(timeslot) as date
            FROM iaq_wide_v2
            WHERE timeslot >= :start_date 
            AND timeslot <= :end_date
            AND outdoor_temperature = 22.0
            AND outdoor_humidity = 65.0
            ORDER BY date
        """)
        
        result = session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        })
        
        dates_to_update = [row[0] for row in result]
        logger.info(f"找到 {len(dates_to_update)} 天需要更新天气数据")
        
        updated_count = 0
        for date in dates_to_update:
            try:
                # 获取当天的天气数据（使用正午时间）
                weather_date = datetime.combine(date, datetime.min.time()).replace(hour=12)
                weather_data = weather_service.get_weather_data(weather_date)
                
                # 如果获取到真实天气数据（不是默认值）
                if weather_data['outdoor_temperature'] != 22.0 or weather_data['outdoor_humidity'] != 65.0:
                    # 更新当天所有记录
                    update_query = text("""
                        UPDATE iaq_wide_v2
                        SET 
                            outdoor_temperature = :outdoor_temp,
                            outdoor_humidity = :outdoor_hum,
                            outdoor_co2 = :outdoor_co2,
                            weather_condition = :weather_cond,
                            wind_speed = :wind_speed,
                            atmospheric_pressure = :pressure,
                            uv_index = :uv_index,
                            temp_indoor_outdoor_diff = temperature - :outdoor_temp,
                            humidity_indoor_outdoor_diff = humidity - :outdoor_hum,
                            co2_indoor_outdoor_diff = co2 - :outdoor_co2
                        WHERE DATE(timeslot) = :update_date
                        AND outdoor_temperature = 22.0
                        AND outdoor_humidity = 65.0
                    """)
                    
                    session.execute(update_query, {
                        'update_date': date,
                        'outdoor_temp': weather_data['outdoor_temperature'],
                        'outdoor_hum': weather_data['outdoor_humidity'],
                        'outdoor_co2': weather_data['outdoor_co2'],
                        'weather_cond': weather_data['weather_condition'],
                        'wind_speed': weather_data['wind_speed'],
                        'pressure': weather_data['atmospheric_pressure'],
                        'uv_index': weather_data['uv_index']
                    })
                    
                    updated_count += 1
                    logger.info(f"更新了 {date} 的天气数据")
                    
                    # 每10个日期提交一次
                    if updated_count % 10 == 0:
                        session.commit()
                        logger.info(f"已提交 {updated_count} 天的更新")
                    
                    # 避免API请求过快
                    time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"更新 {date} 的天气数据失败: {str(e)}")
                continue
        
        # 最终提交
        session.commit()
        logger.info(f"天气数据更新完成，共更新 {updated_count} 天")
        
        # 显示更新后的统计
        stats_query = text("""
            SELECT 
                COUNT(*) as total_records,
                COUNT(CASE WHEN outdoor_temperature = 22.0 AND outdoor_humidity = 65.0 THEN 1 END) as default_weather_records,
                COUNT(DISTINCT DATE(timeslot)) as total_days,
                COUNT(DISTINCT CASE WHEN outdoor_temperature != 22.0 OR outdoor_humidity != 65.0 THEN DATE(timeslot) END) as days_with_real_weather
            FROM iaq_wide_v2
            WHERE timeslot >= :start_date AND timeslot <= :end_date
        """)
        
        stats = session.execute(stats_query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchone()
        
        logger.info(f"""
更新后统计:
- 总记录数: {stats[0]}
- 使用默认天气的记录数: {stats[1]}
- 总天数: {stats[2]}
- 有真实天气数据的天数: {stats[3]}
- 真实天气覆盖率: {stats[3]/stats[2]*100:.1f}%
        """)
        
    except Exception as e:
        logger.error(f"批量更新天气数据失败: {str(e)}")
        session.rollback()
        raise
    finally:
        session.close()


def main():
    """主函数"""
    # 更新整个数据集的天气数据
    start_date = datetime(2025, 1, 1)
    end_date = datetime(2025, 7, 18)
    
    logger.info(f"开始批量更新天气数据: {start_date} 到 {end_date}")
    update_weather_batch(start_date, end_date)


if __name__ == "__main__":
    main()