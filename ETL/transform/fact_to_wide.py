#!/usr/bin/env python3
"""
transform logic from fact table to wide table
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy import text, select, and_
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError

from config.database import engine
from models import IAQFactV2, IAQWideV2, ETLJobLog
from external.weather_api import WeatherDataService
from external.academic_calendar import AcademicCalendarService
from external.holidays import HolidaysService

# set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

Session = sessionmaker(bind=engine)


class FactToWideTransformer:
    """fact table to wide table transformer"""
    
    def __init__(self):
        self.weather_service = WeatherDataService()
        self.calendar_service = AcademicCalendarService()
        self.holidays_service = HolidaysService()
        # store average values for null filling
        self.avg_values = {}
    
    def transform_batch(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """
        transform data within the specified time range
        """
        session = Session()
        job_log = None
        
        try:
            # calculate historical average values for null filling
            self._calculate_average_values(session)
            # record ETL task start
            job_log = ETLJobLog(
                job_name="fact_to_wide_transform",
                job_type="transform",
                start_time=datetime.utcnow(),
                status="running"
            )
            session.add(job_log)
            session.commit()
            
            logger.info(f"start transforming data within the time range: {start_time} to {end_time}")
            
            # get fact table data and group by (timeslot, space_identifier)
            fact_query = session.query(IAQFactV2).filter(
                and_(
                    IAQFactV2.timeslot >= start_time,
                    IAQFactV2.timeslot < end_time
                )
            ).all()
            
            if not fact_query:
                logger.info("no data found to transform")
                return {"processed_records": 0}
            
            # group by (timeslot, space_identifier)
            grouped_data = {}
            for record in fact_query:
                key = (record.timeslot, record.space_identifier)
                if key not in grouped_data:
                    grouped_data[key] = {
                        'timeslot': record.timeslot,
                        'space_identifier': record.space_identifier,
                        'level': record.level,
                        'building_identifier': record.building_identifier,
                        'metrics': {}
                    }
                grouped_data[key]['metrics'][record.metric] = record.value
            
            processed_count = 0
            
            for key, data in grouped_data.items():
                try:
                    wide_record = self._create_wide_record(data)
                    
                    # check if the record already exists
                    existing = session.query(IAQWideV2).filter(
                        and_(
                            IAQWideV2.timeslot == wide_record.timeslot,
                            IAQWideV2.space_identifier == wide_record.space_identifier
                        )
                    ).first()
                    
                    if existing:
                        # update existing record
                        for attr, value in wide_record.__dict__.items():
                            if not attr.startswith('_') and attr not in ['id']:
                                setattr(existing, attr, value)
                        existing.updated_at = datetime.utcnow()
                    else:
                        # create new record
                        session.add(wide_record)
                    
                    processed_count += 1
                    
                except Exception as e:
                    logger.error(f"Error processing record {key}: {str(e)}")
                    continue
            
            session.commit()
            
            # update job log to success
            job_log.end_time = datetime.utcnow()
            job_log.status = "success"
            job_log.processed_records = processed_count
            session.commit()
            
            logger.info(f"Transform completed, processed {processed_count} records")
            return {"processed_records": processed_count}
            
        except Exception as e:
            logger.error(f"transform process error: {str(e)}")
            if job_log:
                job_log.end_time = datetime.utcnow()
                job_log.status = "failed"
                job_log.error_message = str(e)
                session.commit()
            raise
        finally:
            session.close()
    
    def _calculate_average_values(self, session):
        """calculate historical average values for null filling"""
        try:
            from sqlalchemy import func
            
            # Calculate average values for each metric
            avg_query = session.query(
                IAQFactV2.metric,
                func.avg(IAQFactV2.value).label('avg_value')
            ).filter(
                IAQFactV2.value.isnot(None)
            ).group_by(IAQFactV2.metric).all()
            
            for metric, avg_value in avg_query:
                self.avg_values[metric] = float(avg_value) if avg_value else 0.0
            
            logger.info(f"calculated average values: {self.avg_values}")
            
        except Exception as e:
            logger.warning(f"error calculating average values: {e}")
            # set default average values
            self.avg_values = {
                'CO2': 450.0,
                'Temperature': 22.0, 
                'Humidity': 60.0,
                'Occupancy': 2.0
            }
    
    def _create_wide_record(self, data: Dict[str, Any]) -> IAQWideV2:
        """create wide table record"""
        timeslot = data['timeslot']
        metrics = data['metrics']
        
        # basic IAQ metrics - use average values for null filling
        co2 = metrics.get('CO2') or self.avg_values.get('CO2')
        humidity = metrics.get('Humidity') or self.avg_values.get('Humidity')
        temperature = metrics.get('Temperature') or self.avg_values.get('Temperature')
        occupancy = metrics.get('Occupancy') or self.avg_values.get('Occupancy')
        
        # time dimension calculation
        year = timeslot.year
        month = timeslot.month
        day = timeslot.day
        hour = timeslot.hour
        minute = timeslot.minute
        day_of_week = timeslot.weekday() + 1  # 1-7, Monday is 1
        is_weekend = day_of_week in [6, 7]
        
        # time of day category
        time_of_day_category = self._get_time_category(hour)
        
        # occupancy category
        occupancy_category = self._get_occupancy_category(occupancy)
        
        # get external data
        weather_data = self._get_weather_data(timeslot)
        calendar_data = self._get_calendar_data(timeslot)
        holiday_data = self._get_holiday_data(timeslot)
        
        # calculate derived features
        temp_diff = None
        humidity_diff = None
        co2_diff = None
        
        if weather_data:
            if temperature and weather_data.get('outdoor_temperature'):
                temp_diff = float(temperature) - weather_data['outdoor_temperature']
            if humidity and weather_data.get('outdoor_humidity'):
                humidity_diff = float(humidity) - weather_data['outdoor_humidity']
            if co2 and weather_data.get('outdoor_co2'):
                co2_diff = float(co2) - weather_data['outdoor_co2']
        
        # create wide table record
        wide_record = IAQWideV2(
            timeslot=timeslot,
            space_identifier=data['space_identifier'],
            level=data['level'],
            building_identifier=data['building_identifier'],
            
            # IAQ metrics
            co2=co2,
            humidity=humidity,
            temperature=temperature,
            occupancy=occupancy,
            
            # Time dimensions
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            day_of_week=day_of_week,
            is_weekend=is_weekend,
            
            # time of day and occupancy category
            time_of_day_category=time_of_day_category,
            occupancy_category=occupancy_category,
            
            # academic calendar information
            academic_term=calendar_data.get('term') if calendar_data else None,
            academic_week=calendar_data.get('week_number') if calendar_data else None,
            is_study_break=calendar_data.get('is_study_break', False) if calendar_data else False,
            is_exam_period=calendar_data.get('is_exam_period', False) if calendar_data else False,
            academic_event=calendar_data.get('event_name') if calendar_data else None,
            
            # holiday information
            is_public_holiday=holiday_data.get('is_holiday', False) if holiday_data else False,
            holiday_name=holiday_data.get('holiday_name') if holiday_data else None,
            is_nsw_school_holiday=holiday_data.get('is_school_holiday', False) if holiday_data else False,
            
            # weather information
            outdoor_temperature=weather_data.get('outdoor_temperature') if weather_data else None,
            outdoor_humidity=weather_data.get('outdoor_humidity') if weather_data else None,
            outdoor_co2=weather_data.get('outdoor_co2') if weather_data else None,
            weather_condition=weather_data.get('weather_condition') if weather_data else None,
            wind_speed=weather_data.get('wind_speed') if weather_data else None,
            atmospheric_pressure=weather_data.get('atmospheric_pressure') if weather_data else None,
            uv_index=weather_data.get('uv_index') if weather_data else None,
            
            # derived features
            temp_indoor_outdoor_diff=temp_diff,
            humidity_indoor_outdoor_diff=humidity_diff,
            co2_indoor_outdoor_diff=co2_diff,
            
            source="etl",
            created_at=datetime.utcnow()
        )
        
        return wide_record
    
    def _get_time_category(self, hour: int) -> str:
        """get time of day category"""
        if 6 <= hour < 12:
            return "morning"
        elif 12 <= hour < 18:
            return "afternoon"
        elif 18 <= hour < 22:
            return "evening"
        else:
            return "night"
    
    def _get_occupancy_category(self, occupancy: Optional[float]) -> str:
        """get occupancy category"""
        if occupancy is None:
            return "unknown"
        
        occupancy_val = float(occupancy)
        if occupancy_val == 0:
            return "empty"
        elif occupancy_val <= 0.3:
            return "low"
        elif occupancy_val <= 0.7:
            return "medium"
        else:
            return "high"
    
    def _get_weather_data(self, timeslot: datetime) -> Optional[Dict[str, Any]]:
        """get weather data"""
        try:
            return self.weather_service.get_weather_data(timeslot)
        except Exception as e:
            logger.warning(f"get weather data failed: {str(e)}")
            # return default outdoor CO2 concentration
            return {
                'outdoor_co2': 420.0,  # global average CO2 concentration
                'outdoor_temperature': None,
                'outdoor_humidity': None,
                'weather_condition': None,
                'wind_speed': None,
                'atmospheric_pressure': None,
                'uv_index': None
            }
    
    def _get_calendar_data(self, timeslot: datetime) -> Optional[Dict[str, Any]]:
        """get academic calendar data"""
        try:
            return self.calendar_service.get_calendar_data(timeslot)
        except Exception as e:
            logger.warning(f"get academic calendar data failed: {str(e)}")
            return None
    
    def _get_holiday_data(self, timeslot: datetime) -> Optional[Dict[str, Any]]:
        """get holiday data"""
        try:
            return self.holidays_service.get_holiday_data(timeslot)
        except Exception as e:
            logger.warning(f"get holiday data failed: {str(e)}")
            return None


def main():
    """main function"""
    transformer = FactToWideTransformer()
    
    # default: process the last 1 hour of data
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=1)
    
    if len(sys.argv) >= 3:
        start_time = datetime.fromisoformat(sys.argv[1])
        end_time = datetime.fromisoformat(sys.argv[2])
    
    try:
        result = transformer.transform_batch(start_time, end_time)
        logger.info(f"transform completed: {result}")
        
        # if transform is successful, trigger TFT prediction
        if result.get("processed_records", 0) > 0:
            trigger_tft_prediction(start_time, end_time)
        
    except Exception as e:
        logger.error(f"transform failed: {str(e)}")
        sys.exit(1)


def trigger_tft_prediction(start_time: datetime, end_time: datetime):
    """trigger TFT prediction task via Kafka message"""
    try:
        logger.info("ETL transformation completed successfully, triggering TFT prediction...")
        
        # send prediction trigger message via Kafka
        try:
            from kafka import KafkaProducer
            import json
            
            # Create Kafka producer
            producer = KafkaProducer(
                bootstrap_servers=['kafka:29092'],
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                request_timeout_ms=5000
            )
            
            # Create prediction trigger message
            prediction_message = {
                "trigger_type": "wide_table_updated",
                "timestamp": datetime.utcnow().isoformat(),
                "etl_time_range": {
                    "start_time": start_time.strftime('%Y-%m-%d %H:%M:%S'),
                    "end_time": end_time.strftime('%Y-%m-%d %H:%M:%S')
                },
                "trigger_source": "etl_transform_completion",
                "processed_records": "completed"  # ETL已完成标志
            }
            
            # Send message to TFT prediction topic
            future = producer.send('tft_prediction_requests', prediction_message)
            record_metadata = future.get(timeout=10)
            
            logger.info(f"TFT prediction trigger sent to Kafka successfully")
            logger.info(f"Topic: tft_prediction_requests, Partition: {record_metadata.partition}, Offset: {record_metadata.offset}")
            logger.info(f"Message: {prediction_message}")
            
            producer.close()
            
        except Exception as kafka_error:
            logger.error(f"Failed to send TFT prediction trigger via Kafka: {kafka_error}")
            # Fallback: create trigger file
            trigger_file = "/app/logs/tft_trigger.flag"
            with open(trigger_file, "w") as f:
                f.write(f"TFT_TRIGGER:{datetime.utcnow().isoformat()}\n")
            logger.info(f"Fallback: TFT trigger file created: {trigger_file}")
        
    except Exception as e:
        logger.error(f"TFT prediction trigger failed: {str(e)}")


if __name__ == "__main__":
    main()