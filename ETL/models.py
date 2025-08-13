"""
ETL module data model definitions
"""
from sqlalchemy import Column, Integer, String, DateTime, BigInteger, Text, Index, Boolean, DECIMAL, UniqueConstraint
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal as PyDecimal
from config.database import Base


class IAQFactV2(Base):
    """
    IAQ fact table V2 - Historical data uploaded via API, used for TFT training
    """
    __tablename__ = "iaq_fact_v2"
    
    id = Column(Integer, primary_key=True, index=True)
    # CSV original fields
    timeslot = Column(DateTime, nullable=False, comment="Timestamp")
    space_identifier = Column(String(50), nullable=False, comment="Space identifier")
    level = Column(String(10), comment="Level")
    building_identifier = Column(String(50), comment="Building identifier")
    metric = Column(String(50), nullable=False, comment="Metric type")
    value = Column(DECIMAL(10, 2), comment="Measured value")
    
    # ETL metadata
    kafka_offset = Column(BigInteger, comment="Kafka message offset")
    source = Column(String(50), default="kafka", comment="Data source")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="Update time")
    
    # Indexes and constraints
    __table_args__ = (
        Index('idx_iaq_fact_v2_timeslot', 'timeslot'),
        Index('idx_iaq_fact_v2_space_metric', 'space_identifier', 'metric'),
        Index('idx_iaq_fact_v2_timeslot_space', 'timeslot', 'space_identifier'),
        # Unique constraint to prevent duplicate data
        UniqueConstraint('timeslot', 'space_identifier', 'metric', name='uq_iaq_fact_v2_unique'),
    )


class IAQWideV2(Base):
    """
    IAQ wide table V2 - Enhanced information wide table format
    """
    __tablename__ = "iaq_wide_v2"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic dimensions (from CSV)
    timeslot = Column(DateTime, nullable=False, comment="Timestamp")
    space_identifier = Column(String(50), nullable=False, comment="Space identifier")
    level = Column(String(10), comment="Level")
    building_identifier = Column(String(50), comment="Building identifier")
    
    # IAQ metrics (converted from long table)
    co2 = Column(DECIMAL(10, 2), comment="CO2 concentration (ppm)")
    humidity = Column(DECIMAL(10, 2), comment="Humidity (%)")
    temperature = Column(DECIMAL(10, 2), comment="Indoor temperature (°C)")
    occupancy = Column(DECIMAL(10, 2), comment="Occupancy rate")
    
    # Time dimension extension
    year = Column(Integer, comment="Year")
    month = Column(Integer, comment="Month")
    day = Column(Integer, comment="Day")
    hour = Column(Integer, comment="Hour")
    minute = Column(Integer, comment="Minute")
    day_of_week = Column(Integer, comment="Day of week (1-7)")
    is_weekend = Column(Boolean, comment="Is weekend")
    
    # UNSW academic calendar information
    academic_term = Column(String(20), comment="Term1/Term2/Term3/Summer")
    academic_week = Column(Integer, comment="Week number (1-10)")
    is_study_break = Column(Boolean, comment="Is study break")
    is_exam_period = Column(Boolean, comment="Is exam period")
    academic_event = Column(String(200), comment="Major school events")
    
    # Australia public holiday information
    is_public_holiday = Column(Boolean, comment="Is public holiday")
    holiday_name = Column(String(100), comment="Holiday name")
    is_nsw_school_holiday = Column(Boolean, comment="Is NSW school holiday")
    
    # Weather information (from external API)
    outdoor_temperature = Column(DECIMAL(5, 2), comment="Outdoor temperature (°C)")
    outdoor_humidity = Column(DECIMAL(5, 2), comment="Outdoor humidity (%)")
    outdoor_co2 = Column(DECIMAL(10, 2), comment="Outdoor CO2 concentration (ppm)")
    weather_condition = Column(String(50), comment="Weather condition")
    wind_speed = Column(DECIMAL(5, 2), comment="Wind speed (km/h)")
    atmospheric_pressure = Column(DECIMAL(6, 2), comment="Atmospheric pressure (hPa)")
    uv_index = Column(DECIMAL(3, 1), comment="UV index")
    
    # Derived features
    temp_indoor_outdoor_diff = Column(DECIMAL(5, 2), comment="Indoor-outdoor temperature difference")
    humidity_indoor_outdoor_diff = Column(DECIMAL(5, 2), comment="Indoor-outdoor humidity difference")
    co2_indoor_outdoor_diff = Column(DECIMAL(10, 2), comment="Indoor-outdoor CO2 concentration difference")
    time_of_day_category = Column(String(20), comment="Time of day category")
    occupancy_category = Column(String(20), comment="Occupancy category")
    
    # ETL metadata
    source = Column(String(50), default="etl", comment="Data source")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="Update time")
    
    # Unique constraints and indexes
    __table_args__ = (
        Index('idx_iaq_wide_v2_timeslot', 'timeslot'),
        Index('idx_iaq_wide_v2_timeslot_space', 'timeslot', 'space_identifier'),
        Index('idx_iaq_wide_v2_academic_term', 'academic_term'),
        Index('idx_iaq_wide_v2_is_public_holiday', 'is_public_holiday'),
        # Unique constraint to prevent duplicate data
        UniqueConstraint('timeslot', 'space_identifier', name='uq_iaq_wide_v2_unique'),
    )


class ElectricityFactV2(Base):
    """
    Electricity data fact table V2 - New version
    Store electricity consumption data
    """
    __tablename__ = "electricity_fact_v2"
    
    id = Column(Integer, primary_key=True, index=True)
    ts = Column(DateTime, nullable=False, comment="Measurement timestamp")
    building = Column(String(100), comment="Building identifier")
    space = Column(String(100), comment="Space identifier")
    level = Column(String(50), comment="Level identifier")
    room = Column(String(50), comment="Room identifier")
    metric = Column(String(50), comment="Metric type")
    value = Column(DECIMAL(10, 2), comment="Measured value")
    unit = Column(String(20), comment="Unit")
    source = Column(String(50), default="file", comment="Data source")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="Update time")
    
    # Indexes
    __table_args__ = (
        Index('idx_electricity_fact_v2_ts', 'ts'),
        Index('idx_electricity_fact_v2_space', 'space'),
        Index('idx_electricity_fact_v2_metric', 'metric'),
        Index('idx_electricity_fact_v2_ts_space', 'ts', 'space'),
    )


class UNSWAcademicCalendar(Base):
    """
    UNSW academic calendar table
    """
    __tablename__ = "unsw_academic_calendar"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, unique=True, comment="Day")
    academic_year = Column(Integer, comment="Academic year")
    term = Column(String(20), comment="Term")
    week_number = Column(Integer, comment="Week number")
    is_study_break = Column(Boolean, default=False, comment="Is study break")
    is_exam_period = Column(Boolean, default=False, comment="Is exam period")
    event_name = Column(String(200), comment="Event name")
    event_type = Column(String(50), comment="Event type")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    
    # Indexes
    __table_args__ = (
        Index('idx_unsw_calendar_date', 'date'),
        Index('idx_unsw_calendar_term', 'term'),
    )


class AustraliaPublicHolidays(Base):
    """
    Australia public holidays table
    """
    __tablename__ = "australia_public_holidays"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, unique=True, comment="Day")
    holiday_name = Column(String(100), comment="Holiday name")
    holiday_type = Column(String(50), comment="Holiday type (National/NSW State)")
    is_bank_holiday = Column(Boolean, comment="Is bank holiday")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    
    # Indexes
    __table_args__ = (
        Index('idx_aus_holidays_date', 'date'),
    )


class ETLJobLog(Base):
    """
    ETL job log table
    Record ETL task execution status and results
    """
    __tablename__ = "etl_job_log"
    
    id = Column(Integer, primary_key=True, index=True)
    job_name = Column(String(100), nullable=False, comment="Job name")
    job_type = Column(String(50), nullable=False, comment="Job type")
    start_time = Column(DateTime, nullable=False, comment="Start time")
    end_time = Column(DateTime, comment="End time")
    status = Column(String(20), nullable=False, comment="Status: running, success, failed")
    processed_records = Column(Integer, default=0, comment="Processed records count")
    error_records = Column(Integer, default=0, comment="Error records count")
    error_message = Column(Text, comment="Error message")
    job_metadata = Column(Text, comment="Additional metadata (JSON)")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    
    # Indexes
    __table_args__ = (
        Index('idx_etl_job_log_job_name', 'job_name'),
        Index('idx_etl_job_log_start_time', 'start_time'),
        Index('idx_etl_job_log_status', 'status'),
    )