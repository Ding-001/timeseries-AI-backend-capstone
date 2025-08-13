#!/usr/bin/env python3
"""
长表到宽表的转换逻辑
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

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

Session = sessionmaker(bind=engine)


class FactToWideTransformer:
    """长表到宽表转换器"""
    
    def __init__(self):
        self.weather_service = WeatherDataService()
        self.calendar_service = AcademicCalendarService()
        self.holidays_service = HolidaysService()
        # 存储平均值用于空值填充
        self.avg_values = {}
    
    def transform_batch(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """
        转换指定时间范围的数据
        """
        session = Session()
        job_log = None
        
        try:
            # 先计算历史平均值用于空值填充
            self._calculate_average_values(session)
            # 记录ETL任务开始
            job_log = ETLJobLog(
                job_name="fact_to_wide_transform",
                job_type="transform",
                start_time=datetime.utcnow(),
                status="running"
            )
            session.add(job_log)
            session.commit()
            
            logger.info(f"开始转换时间范围: {start_time} 到 {end_time}")
            
            # 获取长表数据并按时间和空间分组
            fact_query = session.query(IAQFactV2).filter(
                and_(
                    IAQFactV2.timeslot >= start_time,
                    IAQFactV2.timeslot < end_time
                )
            ).all()
            
            if not fact_query:
                logger.info("没有找到需要转换的数据")
                return {"processed_records": 0}
            
            # 按(timeslot, space_identifier)分组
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
                    
                    # 检查是否已存在记录
                    existing = session.query(IAQWideV2).filter(
                        and_(
                            IAQWideV2.timeslot == wide_record.timeslot,
                            IAQWideV2.space_identifier == wide_record.space_identifier
                        )
                    ).first()
                    
                    if existing:
                        # 更新现有记录
                        for attr, value in wide_record.__dict__.items():
                            if not attr.startswith('_') and attr not in ['id']:
                                setattr(existing, attr, value)
                        existing.updated_at = datetime.utcnow()
                    else:
                        # 创建新记录
                        session.add(wide_record)
                    
                    processed_count += 1
                    
                except Exception as e:
                    logger.error(f"处理记录 {key} 时出错: {str(e)}")
                    continue
            
            session.commit()
            
            # 更新任务日志为成功
            job_log.end_time = datetime.utcnow()
            job_log.status = "success"
            job_log.processed_records = processed_count
            session.commit()
            
            logger.info(f"转换完成，处理了 {processed_count} 条记录")
            return {"processed_records": processed_count}
            
        except Exception as e:
            logger.error(f"转换过程中出错: {str(e)}")
            if job_log:
                job_log.end_time = datetime.utcnow()
                job_log.status = "failed"
                job_log.error_message = str(e)
                session.commit()
            raise
        finally:
            session.close()
    
    def _calculate_average_values(self, session):
        """计算历史平均值用于空值填充"""
        try:
            from sqlalchemy import func
            
            # 计算各指标的平均值
            avg_query = session.query(
                IAQFactV2.metric,
                func.avg(IAQFactV2.value).label('avg_value')
            ).filter(
                IAQFactV2.value.isnot(None)
            ).group_by(IAQFactV2.metric).all()
            
            for metric, avg_value in avg_query:
                self.avg_values[metric] = float(avg_value) if avg_value else 0.0
            
            logger.info(f"计算得到平均值: {self.avg_values}")
            
        except Exception as e:
            logger.warning(f"计算平均值时出错: {e}")
            # 设置默认平均值
            self.avg_values = {
                'CO2': 450.0,
                'Temperature': 22.0, 
                'Humidity': 60.0,
                'Occupancy': 2.0
            }
    
    def _create_wide_record(self, data: Dict[str, Any]) -> IAQWideV2:
        """创建宽表记录"""
        timeslot = data['timeslot']
        metrics = data['metrics']
        
        # 基础IAQ指标 - 使用平均值填充空值
        co2 = metrics.get('CO2') or self.avg_values.get('CO2')
        humidity = metrics.get('Humidity') or self.avg_values.get('Humidity')
        temperature = metrics.get('Temperature') or self.avg_values.get('Temperature')
        occupancy = metrics.get('Occupancy') or self.avg_values.get('Occupancy')
        
        # 时间维度计算
        year = timeslot.year
        month = timeslot.month
        day = timeslot.day
        hour = timeslot.hour
        minute = timeslot.minute
        day_of_week = timeslot.weekday() + 1  # 1-7，周一为1
        is_weekend = day_of_week in [6, 7]
        
        # 时段分类
        time_of_day_category = self._get_time_category(hour)
        
        # 占用率分类
        occupancy_category = self._get_occupancy_category(occupancy)
        
        # 获取外部数据
        weather_data = self._get_weather_data(timeslot)
        calendar_data = self._get_calendar_data(timeslot)
        holiday_data = self._get_holiday_data(timeslot)
        
        # 计算衍生特征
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
        
        # 创建宽表记录
        wide_record = IAQWideV2(
            timeslot=timeslot,
            space_identifier=data['space_identifier'],
            level=data['level'],
            building_identifier=data['building_identifier'],
            
            # IAQ指标
            co2=co2,
            humidity=humidity,
            temperature=temperature,
            occupancy=occupancy,
            
            # 时间维度
            year=year,
            month=month,
            day=day,
            hour=hour,
            minute=minute,
            day_of_week=day_of_week,
            is_weekend=is_weekend,
            
            # 时段和占用分类
            time_of_day_category=time_of_day_category,
            occupancy_category=occupancy_category,
            
            # 校历信息
            academic_term=calendar_data.get('term') if calendar_data else None,
            academic_week=calendar_data.get('week_number') if calendar_data else None,
            is_study_break=calendar_data.get('is_study_break', False) if calendar_data else False,
            is_exam_period=calendar_data.get('is_exam_period', False) if calendar_data else False,
            academic_event=calendar_data.get('event_name') if calendar_data else None,
            
            # 节假日信息
            is_public_holiday=holiday_data.get('is_holiday', False) if holiday_data else False,
            holiday_name=holiday_data.get('holiday_name') if holiday_data else None,
            is_nsw_school_holiday=holiday_data.get('is_school_holiday', False) if holiday_data else False,
            
            # 天气信息
            outdoor_temperature=weather_data.get('outdoor_temperature') if weather_data else None,
            outdoor_humidity=weather_data.get('outdoor_humidity') if weather_data else None,
            outdoor_co2=weather_data.get('outdoor_co2') if weather_data else None,
            weather_condition=weather_data.get('weather_condition') if weather_data else None,
            wind_speed=weather_data.get('wind_speed') if weather_data else None,
            atmospheric_pressure=weather_data.get('atmospheric_pressure') if weather_data else None,
            uv_index=weather_data.get('uv_index') if weather_data else None,
            
            # 衍生特征
            temp_indoor_outdoor_diff=temp_diff,
            humidity_indoor_outdoor_diff=humidity_diff,
            co2_indoor_outdoor_diff=co2_diff,
            
            source="etl",
            created_at=datetime.utcnow()
        )
        
        return wide_record
    
    def _get_time_category(self, hour: int) -> str:
        """获取时段分类"""
        if 6 <= hour < 12:
            return "morning"
        elif 12 <= hour < 18:
            return "afternoon"
        elif 18 <= hour < 22:
            return "evening"
        else:
            return "night"
    
    def _get_occupancy_category(self, occupancy: Optional[float]) -> str:
        """获取占用率分类"""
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
        """获取天气数据"""
        try:
            return self.weather_service.get_weather_data(timeslot)
        except Exception as e:
            logger.warning(f"获取天气数据失败: {str(e)}")
            # 返回默认的室外CO2浓度
            return {
                'outdoor_co2': 420.0,  # 全球平均CO2浓度
                'outdoor_temperature': None,
                'outdoor_humidity': None,
                'weather_condition': None,
                'wind_speed': None,
                'atmospheric_pressure': None,
                'uv_index': None
            }
    
    def _get_calendar_data(self, timeslot: datetime) -> Optional[Dict[str, Any]]:
        """获取校历数据"""
        try:
            return self.calendar_service.get_calendar_data(timeslot)
        except Exception as e:
            logger.warning(f"获取校历数据失败: {str(e)}")
            return None
    
    def _get_holiday_data(self, timeslot: datetime) -> Optional[Dict[str, Any]]:
        """获取节假日数据"""
        try:
            return self.holidays_service.get_holiday_data(timeslot)
        except Exception as e:
            logger.warning(f"获取节假日数据失败: {str(e)}")
            return None


def main():
    """主函数"""
    transformer = FactToWideTransformer()
    
    # 默认处理最近1小时的数据
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=1)
    
    if len(sys.argv) >= 3:
        start_time = datetime.fromisoformat(sys.argv[1])
        end_time = datetime.fromisoformat(sys.argv[2])
    
    try:
        result = transformer.transform_batch(start_time, end_time)
        logger.info(f"转换完成: {result}")
        
        # 如果转换成功，触发TFT预测
        # if result.get("processed_records", 0) > 0:
        #     trigger_tft_prediction()  # Commented out for debugging
        
    except Exception as e:
        logger.error(f"转换失败: {str(e)}")
        sys.exit(1)


def trigger_tft_prediction():
    """触发TFT预测任务"""
    try:
        logger.info("🔄 触发TFT预测任务...")
        
        # 调用TFT预测脚本
        import subprocess
        
        tft_cmd = [
            "python3", "/Users/dingshengyi/9900/tft_forecast/simple_prediction_test.py"
        ]
        
        # 由于TFT在宿主机上运行，需要通过docker exec调用宿主机命令
        # 这里我们创建一个标记文件，让外部监控程序处理TFT触发
        trigger_file = "/app/logs/tft_trigger.flag"
        
        with open(trigger_file, "w") as f:
            f.write(f"TFT_TRIGGER:{datetime.utcnow().isoformat()}\n")
        
        logger.info(f"✅ TFT触发标记已创建: {trigger_file}")
        
    except Exception as e:
        logger.error(f"❌ TFT预测触发失败: {str(e)}")


if __name__ == "__main__":
    main()