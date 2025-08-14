#!/usr/bin/env python3
"""
batch update weather data in the database
"""
import sys
sys.path.append('/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL')

import logging
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text, update
from sqlalchemy.orm import sessionmaker
from external.weather_api import WeatherDataService
import time

# set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# database connection
DATABASE_URL = "postgresql://postgres:changethis@localhost:5433/app"
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

def update_weather_batch(start_date: datetime, end_date: datetime):
    """batch update weather data in the specified date range"""
    session = Session()
    weather_service = WeatherDataService()
    
    try:
        # get the list of dates to update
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
        logger.info(f"Found {len(dates_to_update)} days need to update weather data")
        
        updated_count = 0
        for date in dates_to_update:
            try:
                # get the weather data for the day (use noon time)
                weather_date = datetime.combine(date, datetime.min.time()).replace(hour=12)
                weather_data = weather_service.get_weather_data(weather_date)
                
                # if real weather data is obtained (not default value)
                if weather_data['outdoor_temperature'] != 22.0 or weather_data['outdoor_humidity'] != 65.0:
                    # update all records for the day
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
                    logger.info(f"Updated weather data for {date}")
                    
                    # commit every 10 days
                    if updated_count % 10 == 0:
                        session.commit()
                        logger.info(f"Submitted {updated_count} days update")
                    
                    # avoid API request overload
                    time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Update weather data for {date} failed: {str(e)}")
                continue
        
        # final commit
        session.commit()
        logger.info(f"weather data update completed, total {updated_count} days")
        
        # show the updated statistics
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
updated statistics:
- total records: {stats[0]}
- records with default weather: {stats[1]}
- total days: {stats[2]}
- days with real weather: {stats[3]}
- real weather coverage: {stats[3]/stats[2]*100:.1f}%
        """)
        
    except Exception as e:
        logger.error(f"batch update weather data failed: {str(e)}")
        session.rollback()
        raise
    finally:
        session.close()


def main():
    """main function"""
    # update weather data for the entire dataset
    start_date = datetime(2025, 1, 1)
    end_date = datetime(2025, 7, 18)
    
    logger.info(f"start batch updating weather data: {start_date} to {end_date}")
    update_weather_batch(start_date, end_date)


if __name__ == "__main__":
    main()