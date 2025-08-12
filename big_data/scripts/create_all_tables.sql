-- Create complete ETL data archive
CREATE DATABASE IF NOT EXISTS etl_archive;
USE etl_archive;

-- 1. IAQ fact table archive
CREATE EXTERNAL TABLE IF NOT EXISTS iaq_fact_archive (
    id BIGINT,
    timeslot TIMESTAMP,
    space_identifier STRING,
    level STRING,
    building_identifier STRING,
    metric STRING,
    value DECIMAL(10,2),
    kafka_offset BIGINT,
    source STRING,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)
PARTITIONED BY (year INT, month INT)
STORED AS PARQUET
LOCATION 'hdfs://namenode:9000/data/etl_archive/iaq_fact/'
TBLPROPERTIES ('parquet.compress'='SNAPPY');

-- 2. IAQ wide table archive
CREATE EXTERNAL TABLE IF NOT EXISTS iaq_wide_archive (
    id BIGINT,
    timeslot TIMESTAMP,
    space_identifier STRING,
    level STRING,
    building_identifier STRING,
    room_number STRING,
    unsw_term STRING,
    temperature DECIMAL(10,2),
    humidity DECIMAL(10,2),
    co2 DECIMAL(10,2),
    pm2_5 DECIMAL(10,2),
    pm10 DECIMAL(10,2),
    light DECIMAL(10,2),
    noise DECIMAL(10,2),
    motion DECIMAL(10,2),
    people_count DECIMAL(10,2),
    tvoc DECIMAL(10,2),
    is_weekend BOOLEAN,
    is_public_holiday BOOLEAN,
    is_study_period BOOLEAN,
    is_exam_period BOOLEAN,
    is_vacation BOOLEAN,
    hour_of_day INT,
    day_of_week INT,
    week_of_year INT,
    month_of_year INT,
    quarter_of_year INT,
    is_daytime BOOLEAN,
    season STRING,
    outdoor_temp DECIMAL(10,2),
    outdoor_humidity DECIMAL(10,2),
    outdoor_pressure DECIMAL(10,2),
    outdoor_wind_speed DECIMAL(10,2),
    outdoor_wind_direction DECIMAL(10,2),
    outdoor_visibility DECIMAL(10,2),
    weather_condition STRING,
    timezone_offset INT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)
PARTITIONED BY (year INT, month INT)
STORED AS PARQUET
LOCATION 'hdfs://namenode:9000/data/etl_archive/iaq_wide/'
TBLPROPERTIES ('parquet.compress'='SNAPPY');

-- 3. IAQ prediction results table archive
CREATE EXTERNAL TABLE IF NOT EXISTS iaq_predictions_archive (
    id BIGINT,
    prediction_date TIMESTAMP,
    space_identifier STRING,
    level STRING,
    building_identifier STRING,
    room_number STRING,
    unsw_term STRING,
    predicted_temperature DECIMAL(10,2),
    predicted_humidity DECIMAL(10,2),
    predicted_co2 DECIMAL(10,2),
    predicted_pm2_5 DECIMAL(10,2),
    predicted_pm10 DECIMAL(10,2),
    predicted_light DECIMAL(10,2),
    predicted_noise DECIMAL(10,2),
    predicted_motion DECIMAL(10,2),
    predicted_people_count DECIMAL(10,2),
    predicted_tvoc DECIMAL(10,2),
    prediction_confidence DECIMAL(5,4),
    model_version STRING,
    is_weekend BOOLEAN,
    is_public_holiday BOOLEAN,
    is_study_period BOOLEAN,
    is_exam_period BOOLEAN,
    is_vacation BOOLEAN,
    hour_of_day INT,
    day_of_week INT,
    week_of_year INT,
    month_of_year INT,
    quarter_of_year INT,
    is_daytime BOOLEAN,
    season STRING,
    outdoor_temp DECIMAL(10,2),
    outdoor_humidity DECIMAL(10,2),
    outdoor_pressure DECIMAL(10,2),
    outdoor_wind_speed DECIMAL(10,2),
    outdoor_wind_direction DECIMAL(10,2),
    outdoor_visibility DECIMAL(10,2),
    weather_condition STRING,
    timezone_offset INT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    archived_at TIMESTAMP
)
PARTITIONED BY (year INT, month INT)
STORED AS PARQUET
LOCATION 'hdfs://namenode:9000/data/etl_archive/iaq_predictions/'
TBLPROPERTIES ('parquet.compress'='SNAPPY');

-- 4. Electricity data table archive
CREATE EXTERNAL TABLE IF NOT EXISTS electricity_fact_archive (
    id BIGINT,
    timeslot TIMESTAMP,
    building_identifier STRING,
    meter_identifier STRING,
    electricity_usage DECIMAL(15,2),
    peak_demand DECIMAL(15,2),
    power_factor DECIMAL(5,4),
    voltage DECIMAL(10,2),
    current_reading DECIMAL(10,2),
    frequency DECIMAL(10,2),
    source STRING,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)
PARTITIONED BY (year INT, month INT)
STORED AS PARQUET
LOCATION 'hdfs://namenode:9000/data/etl_archive/electricity_fact/'
TBLPROPERTIES ('parquet.compress'='SNAPPY');

-- 5. ETL job log table (not partitioned, small data volume)
CREATE EXTERNAL TABLE IF NOT EXISTS etl_job_log_archive (
    id BIGINT,
    job_name STRING,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    status STRING,
    records_processed BIGINT,
    records_inserted BIGINT,
    records_updated BIGINT,
    records_failed BIGINT,
    error_message STRING,
    created_at TIMESTAMP
)
STORED AS PARQUET
LOCATION 'hdfs://namenode:9000/data/etl_archive/etl_job_log/'
TBLPROPERTIES ('parquet.compress'='SNAPPY');

-- 6. UNSW academic calendar table (dimension table, not partitioned)
CREATE EXTERNAL TABLE IF NOT EXISTS unsw_academic_calendar_archive (
    id BIGINT,
    date_value DATE,
    term_name STRING,
    term_type STRING,
    week_number INT,
    is_study_period BOOLEAN,
    is_exam_period BOOLEAN,
    is_vacation BOOLEAN,
    academic_year INT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)
STORED AS PARQUET
LOCATION 'hdfs://namenode:9000/data/etl_archive/unsw_academic_calendar/'
TBLPROPERTIES ('parquet.compress'='SNAPPY');

-- 7. Australia public holidays table (dimension table, not partitioned)
CREATE EXTERNAL TABLE IF NOT EXISTS australia_public_holidays_archive (
    id BIGINT,
    holiday_date DATE,
    holiday_name STRING,
    holiday_type STRING,
    state STRING,
    is_national BOOLEAN,
    created_at TIMESTAMP
)
STORED AS PARQUET
LOCATION 'hdfs://namenode:9000/data/etl_archive/australia_public_holidays/'
TBLPROPERTIES ('parquet.compress'='SNAPPY');

-- Create HDFS directories
-- Need to execute: 
-- hdfs dfs -mkdir -p /data/etl_archive/iaq_fact /data/etl_archive/iaq_wide /data/etl_archive/iaq_predictions
-- hdfs dfs -mkdir -p /data/etl_archive/electricity_fact /data/etl_archive/etl_job_log 
-- hdfs dfs -mkdir -p /data/etl_archive/unsw_academic_calendar /data/etl_archive/australia_public_holidays