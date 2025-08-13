"""
ETL模块数据模型定义
"""
from sqlalchemy import Column, Integer, String, DateTime, BigInteger, Text, Index, Boolean, DECIMAL, UniqueConstraint
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal as PyDecimal
from config.database import Base


class IAQFactV2(Base):
    """
    IAQ事实表 V2 - API上传的历史数据，用于TFT训练
    """
    __tablename__ = "iaq_fact_v2"
    
    id = Column(Integer, primary_key=True, index=True)
    # CSV原始字段
    timeslot = Column(DateTime, nullable=False, comment="时间戳")
    space_identifier = Column(String(50), nullable=False, comment="空间标识")
    level = Column(String(10), comment="楼层")
    building_identifier = Column(String(50), comment="建筑物标识")
    metric = Column(String(50), nullable=False, comment="指标类型")
    value = Column(DECIMAL(10, 2), comment="测量值")
    
    # ETL元数据
    kafka_offset = Column(BigInteger, comment="Kafka message offset")
    source = Column(String(50), default="kafka", comment="Data source")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="Update time")
    
    # 索引和约束
    __table_args__ = (
        Index('idx_iaq_fact_v2_timeslot', 'timeslot'),
        Index('idx_iaq_fact_v2_space_metric', 'space_identifier', 'metric'),
        Index('idx_iaq_fact_v2_timeslot_space', 'timeslot', 'space_identifier'),
        # 唯一约束防止重复数据
        UniqueConstraint('timeslot', 'space_identifier', 'metric', name='uq_iaq_fact_v2_unique'),
    )


class IAQWideV2(Base):
    """
    IAQ宽表 V2 - 增强信息的宽表格式
    """
    __tablename__ = "iaq_wide_v2"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # 基础维度（来自CSV）
    timeslot = Column(DateTime, nullable=False, comment="时间戳")
    space_identifier = Column(String(50), nullable=False, comment="空间标识")
    level = Column(String(10), comment="楼层")
    building_identifier = Column(String(50), comment="建筑物标识")
    
    # IAQ指标（从长表转换）
    co2 = Column(DECIMAL(10, 2), comment="CO2浓度(ppm)")
    humidity = Column(DECIMAL(10, 2), comment="湿度(%)")
    temperature = Column(DECIMAL(10, 2), comment="室内温度(°C)")
    occupancy = Column(DECIMAL(10, 2), comment="占用率")
    
    # 时间维度扩展
    year = Column(Integer, comment="年份")
    month = Column(Integer, comment="月份")
    day = Column(Integer, comment="日期")
    hour = Column(Integer, comment="小时")
    minute = Column(Integer, comment="分钟")
    day_of_week = Column(Integer, comment="星期几(1-7)")
    is_weekend = Column(Boolean, comment="是否周末")
    
    # UNSW校历信息
    academic_term = Column(String(20), comment="Term1/Term2/Term3/Summer")
    academic_week = Column(Integer, comment="第几周(1-10)")
    is_study_break = Column(Boolean, comment="是否study break")
    is_exam_period = Column(Boolean, comment="是否考试周")
    academic_event = Column(String(200), comment="重大学校事件")
    
    # 澳洲节假日信息
    is_public_holiday = Column(Boolean, comment="是否公共假期")
    holiday_name = Column(String(100), comment="假期名称")
    is_nsw_school_holiday = Column(Boolean, comment="是否NSW学校假期")
    
    # 天气信息（从外部API获取）
    outdoor_temperature = Column(DECIMAL(5, 2), comment="室外温度(°C)")
    outdoor_humidity = Column(DECIMAL(5, 2), comment="室外湿度(%)")
    outdoor_co2 = Column(DECIMAL(10, 2), comment="室外CO2浓度(ppm)")
    weather_condition = Column(String(50), comment="天气状况")
    wind_speed = Column(DECIMAL(5, 2), comment="风速(km/h)")
    atmospheric_pressure = Column(DECIMAL(6, 2), comment="大气压(hPa)")
    uv_index = Column(DECIMAL(3, 1), comment="UV指数")
    
    # 衍生特征
    temp_indoor_outdoor_diff = Column(DECIMAL(5, 2), comment="室内外温差")
    humidity_indoor_outdoor_diff = Column(DECIMAL(5, 2), comment="室内外湿度差")
    co2_indoor_outdoor_diff = Column(DECIMAL(10, 2), comment="室内外CO2浓度差")
    time_of_day_category = Column(String(20), comment="时段分类")
    occupancy_category = Column(String(20), comment="占用分类")
    
    # ETL元数据
    source = Column(String(50), default="etl", comment="Data source")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="Update time")
    
    # 唯一约束和索引
    __table_args__ = (
        Index('idx_iaq_wide_v2_timeslot', 'timeslot'),
        Index('idx_iaq_wide_v2_timeslot_space', 'timeslot', 'space_identifier'),
        Index('idx_iaq_wide_v2_academic_term', 'academic_term'),
        Index('idx_iaq_wide_v2_is_public_holiday', 'is_public_holiday'),
        # 唯一约束防止重复数据
        UniqueConstraint('timeslot', 'space_identifier', name='uq_iaq_wide_v2_unique'),
    )


class ElectricityFactV2(Base):
    """
    电力数据事实表 V2 - 新版本
    存储电力消耗数据
    """
    __tablename__ = "electricity_fact_v2"
    
    id = Column(Integer, primary_key=True, index=True)
    ts = Column(DateTime, nullable=False, comment="测量时间戳")
    building = Column(String(100), comment="建筑物标识")
    space = Column(String(100), comment="空间标识")
    level = Column(String(50), comment="楼层标识")
    room = Column(String(50), comment="房间标识")
    metric = Column(String(50), comment="指标类型")
    value = Column(DECIMAL(10, 2), comment="测量值")
    unit = Column(String(20), comment="单位")
    source = Column(String(50), default="file", comment="数据来源")
    created_at = Column(DateTime, default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="更新时间")
    
    # 索引
    __table_args__ = (
        Index('idx_electricity_fact_v2_ts', 'ts'),
        Index('idx_electricity_fact_v2_space', 'space'),
        Index('idx_electricity_fact_v2_metric', 'metric'),
        Index('idx_electricity_fact_v2_ts_space', 'ts', 'space'),
    )


class UNSWAcademicCalendar(Base):
    """
    UNSW校历表
    """
    __tablename__ = "unsw_academic_calendar"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, unique=True, comment="日期")
    academic_year = Column(Integer, comment="学年")
    term = Column(String(20), comment="学期")
    week_number = Column(Integer, comment="第几周")
    is_study_break = Column(Boolean, default=False, comment="是否study break")
    is_exam_period = Column(Boolean, default=False, comment="是否考试周")
    event_name = Column(String(200), comment="事件名称")
    event_type = Column(String(50), comment="事件类型")
    created_at = Column(DateTime, default=func.now(), comment="创建时间")
    
    # 索引
    __table_args__ = (
        Index('idx_unsw_calendar_date', 'date'),
        Index('idx_unsw_calendar_term', 'term'),
    )


class AustraliaPublicHolidays(Base):
    """
    澳洲节假日表
    """
    __tablename__ = "australia_public_holidays"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, unique=True, comment="日期")
    holiday_name = Column(String(100), comment="假期名称")
    holiday_type = Column(String(50), comment="假期类型(National/NSW State)")
    is_bank_holiday = Column(Boolean, comment="是否银行假期")
    created_at = Column(DateTime, default=func.now(), comment="创建时间")
    
    # 索引
    __table_args__ = (
        Index('idx_aus_holidays_date', 'date'),
    )


class ETLJobLog(Base):
    """
    ETL任务日志表
    记录ETL任务的执行状态和结果
    """
    __tablename__ = "etl_job_log"
    
    id = Column(Integer, primary_key=True, index=True)
    job_name = Column(String(100), nullable=False, comment="任务名称")
    job_type = Column(String(50), nullable=False, comment="任务类型")
    start_time = Column(DateTime, nullable=False, comment="开始时间")
    end_time = Column(DateTime, comment="结束时间")
    status = Column(String(20), nullable=False, comment="状态: running, success, failed")
    processed_records = Column(Integer, default=0, comment="处理记录数")
    error_records = Column(Integer, default=0, comment="错误记录数")
    error_message = Column(Text, comment="错误信息")
    job_metadata = Column(Text, comment="额外元数据(JSON)")
    created_at = Column(DateTime, default=func.now(), comment="创建时间")
    
    # 索引
    __table_args__ = (
        Index('idx_etl_job_log_job_name', 'job_name'),
        Index('idx_etl_job_log_start_time', 'start_time'),
        Index('idx_etl_job_log_status', 'status'),
    )