"""
ETL module data model definition
"""
from sqlalchemy import Column, Integer, String, DateTime, BigInteger, Text, Index, Boolean, DECIMAL, UniqueConstraint
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal as PyDecimal
from config.database import Base


class IAQFactV2(Base):
    """
    IAQ fact table V2 - historical data uploaded by API, used for TFT training
    """
    __tablename__ = "iaq_fact_v2"

    id = Column(Integer, primary_key=True, index=True)
    # CSV original fields
    timeslot = Column(DateTime, nullable=False, comment="timestamp")
    space_identifier = Column(
        String(50), nullable=False, comment="space identifier")
    level = Column(String(10), comment="level")
    building_identifier = Column(String(50), comment="building identifier")
    metric = Column(String(50), nullable=False, comment="metric type")
    value = Column(DECIMAL(10, 2), comment="measurement value")

    # ETL metadata
    kafka_offset = Column(BigInteger, comment="Kafka message offset")
    source = Column(String(50), default="kafka", comment="Data source")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    updated_at = Column(DateTime, default=func.now(),
                        onupdate=func.now(), comment="Update time")

    # indexes and constraints
    __table_args__ = (
        Index('idx_iaq_fact_v2_timeslot', 'timeslot'),
        Index('idx_iaq_fact_v2_space_metric', 'space_identifier', 'metric'),
        Index('idx_iaq_fact_v2_timeslot_space',
              'timeslot', 'space_identifier'),
        # unique constraint to prevent duplicate data
        UniqueConstraint('timeslot', 'space_identifier',
                         'metric', name='uq_iaq_fact_v2_unique'),
    )


class IAQWideV2(Base):
    """
    IAQ wide table V2 - enhanced information wide table format
    """
    __tablename__ = "iaq_wide_v2"

    id = Column(Integer, primary_key=True, index=True)

    # base dimensions (from CSV)
    timeslot = Column(DateTime, nullable=False, comment="timestamp")
    space_identifier = Column(
        String(50), nullable=False, comment="space identifier")
    level = Column(String(10), comment="level")
    building_identifier = Column(String(50), comment="building identifier")

    # IAQ metrics (from long table)
    co2 = Column(DECIMAL(10, 2), comment="CO2 concentration (ppm)")
    humidity = Column(DECIMAL(10, 2), comment="humidity (%)")
    temperature = Column(DECIMAL(10, 2), comment="indoor temperature (°C)")
    occupancy = Column(DECIMAL(10, 2), comment="occupancy")

    # time dimension extension
    year = Column(Integer, comment="year")
    month = Column(Integer, comment="month")
    day = Column(Integer, comment="day")
    hour = Column(Integer, comment="hour")
    minute = Column(Integer, comment="minute")
    day_of_week = Column(Integer, comment="day of week (1-7)")
    is_weekend = Column(Boolean, comment="is weekend")

    # UNSW academic calendar information
    academic_term = Column(String(20), comment="Term1/Term2/Term3/Summer")
    academic_week = Column(Integer, comment="week number (1-10)")
    is_study_break = Column(Boolean, comment="is study break")
    is_exam_period = Column(Boolean, comment="is exam period")
    academic_event = Column(String(200), comment="major university event")

    # Australian public holidays information
    is_public_holiday = Column(Boolean, comment="is public holiday")
    holiday_name = Column(String(100), comment="holiday name")
    is_nsw_school_holiday = Column(Boolean, comment="is NSW school holiday")

    # weather information (from external API)
    outdoor_temperature = Column(
        DECIMAL(5, 2), comment="outdoor temperature (°C)")
    outdoor_humidity = Column(DECIMAL(5, 2), comment="outdoor humidity (%)")
    outdoor_co2 = Column(
        DECIMAL(10, 2), comment="outdoor CO2 concentration (ppm)")
    weather_condition = Column(String(50), comment="weather condition")
    wind_speed = Column(DECIMAL(5, 2), comment="wind speed (km/h)")
    atmospheric_pressure = Column(
        DECIMAL(6, 2), comment="atmospheric pressure (hPa)")
    uv_index = Column(DECIMAL(3, 1), comment="UV index")

    # derived features
    temp_indoor_outdoor_diff = Column(
        DECIMAL(5, 2), comment="indoor-outdoor temperature difference")
    humidity_indoor_outdoor_diff = Column(
        DECIMAL(5, 2), comment="indoor-outdoor humidity difference")
    co2_indoor_outdoor_diff = Column(
        DECIMAL(10, 2), comment="indoor-outdoor CO2 concentration difference")
    time_of_day_category = Column(String(20), comment="time of day category")
    occupancy_category = Column(String(20), comment="occupancy category")

    # ETL metadata
    source = Column(String(50), default="etl", comment="Data source")
    created_at = Column(DateTime, default=func.now(), comment="Creation time")
    updated_at = Column(DateTime, default=func.now(),
                        onupdate=func.now(), comment="Update time")

    # unique constraint and indexes
    __table_args__ = (
        Index('idx_iaq_wide_v2_timeslot', 'timeslot'),
        Index('idx_iaq_wide_v2_timeslot_space',
              'timeslot', 'space_identifier'),
        Index('idx_iaq_wide_v2_academic_term', 'academic_term'),
        Index('idx_iaq_wide_v2_is_public_holiday', 'is_public_holiday'),
        # unique constraint to prevent duplicate data
        UniqueConstraint('timeslot', 'space_identifier',
                         name='uq_iaq_wide_v2_unique'),
    )


class ElectricityFactV2(Base):
    """
    Electricity fact table V2 - new version
    store electricity consumption data
    """
    __tablename__ = "electricity_fact_v2"

    id = Column(Integer, primary_key=True, index=True)
    ts = Column(DateTime, nullable=False, comment="measurement timestamp")
    building = Column(String(100), comment="building identifier")
    space = Column(String(100), comment="space identifier")
    level = Column(String(50), comment="level identifier")
    room = Column(String(50), comment="room identifier")
    metric = Column(String(50), comment="metric type")
    value = Column(DECIMAL(10, 2), comment="measurement value")
    unit = Column(String(20), comment="unit")
    source = Column(String(50), default="file", comment="data source")
    created_at = Column(DateTime, default=func.now(), comment="creation time")
    updated_at = Column(DateTime, default=func.now(),
                        onupdate=func.now(), comment="update time")

    # indexes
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
    date = Column(DateTime, nullable=False, unique=True, comment="date")
    academic_year = Column(Integer, comment="academic year")
    term = Column(String(20), comment="term")
    week_number = Column(Integer, comment="week number")
    is_study_break = Column(Boolean, default=False, comment="is study break")
    is_exam_period = Column(Boolean, default=False, comment="is exam period")
    event_name = Column(String(200), comment="event name")
    event_type = Column(String(50), comment="event type")
    created_at = Column(DateTime, default=func.now(), comment="creation time")

    # indexes
    __table_args__ = (
        Index('idx_unsw_calendar_date', 'date'),
        Index('idx_unsw_calendar_term', 'term'),
    )


class AustraliaPublicHolidays(Base):
    """
    Australian public holidays table
    """
    __tablename__ = "australia_public_holidays"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, unique=True, comment="date")
    holiday_name = Column(String(100), comment="holiday name")
    holiday_type = Column(
        String(50), comment="holiday type (National/NSW State)")
    is_bank_holiday = Column(Boolean, comment="is bank holiday")
    created_at = Column(DateTime, default=func.now(), comment="creation time")

    # indexes
    __table_args__ = (
        Index('idx_aus_holidays_date', 'date'),
    )


class ETLJobLog(Base):
    """
    ETL task log table
    record the execution status and result of ETL tasks
    """
    __tablename__ = "etl_job_log"

    id = Column(Integer, primary_key=True, index=True)
    job_name = Column(String(100), nullable=False, comment="task name")
    job_type = Column(String(50), nullable=False, comment="task type")
    start_time = Column(DateTime, nullable=False, comment="start time")
    end_time = Column(DateTime, comment="end time")
    status = Column(String(20), nullable=False,
                    comment="status: running, success, failed")
    processed_records = Column(Integer, default=0, comment="processed records")
    error_records = Column(Integer, default=0, comment="error records")
    error_message = Column(Text, comment="error message")
    job_metadata = Column(Text, comment="extra metadata (JSON)")
    created_at = Column(DateTime, default=func.now(), comment="creation time")

    # indexes
    __table_args__ = (
        Index('idx_etl_job_log_job_name', 'job_name'),
        Index('idx_etl_job_log_start_time', 'start_time'),
        Index('idx_etl_job_log_status', 'status'),
    )
