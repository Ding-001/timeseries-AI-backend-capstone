-- Fix Hive table definitions to support CSV format
USE etl_archive;

-- Delete existing Parquet tables
DROP TABLE IF EXISTS iaq_fact_archive;
DROP TABLE IF EXISTS iaq_wide_archive;
DROP TABLE IF EXISTS iaq_predictions_archive;
DROP TABLE IF EXISTS electricity_fact_archive;
DROP TABLE IF EXISTS etl_job_log_archive;

-- Recreate as CSV format tables

-- 1. IAQ fact table (CSV format)
CREATE EXTERNAL TABLE iaq_fact_archive (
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
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 'hdfs://namenode:9000/data/etl_archive/iaq_fact/'
TBLPROPERTIES ("skip.header.line.count"="1");

-- 2. IAQ wide table (CSV format)  
CREATE EXTERNAL TABLE iaq_wide_archive (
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
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 'hdfs://namenode:9000/data/etl_archive/iaq_wide/'
TBLPROPERTIES ("skip.header.line.count"="1");

-- 3. IAQ predictions table (CSV format)
CREATE EXTERNAL TABLE iaq_predictions_archive (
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
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 'hdfs://namenode:9000/data/etl_archive/iaq_predictions/'
TBLPROPERTIES ("skip.header.line.count"="1");

-- 4. ETL job log (CSV format)
CREATE EXTERNAL TABLE etl_job_log_archive (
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
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 'hdfs://namenode:9000/data/etl_archive/etl_job_log/'
TBLPROPERTIES ("skip.header.line.count"="1");

-- Re-add partitions
ALTER TABLE iaq_fact_archive ADD PARTITION (year=2024, month=12) LOCATION '/data/etl_archive/iaq_fact/year=2024/month=12';
ALTER TABLE iaq_wide_archive ADD PARTITION (year=2024, month=12) LOCATION '/data/etl_archive/iaq_wide/year=2024/month=12';
ALTER TABLE iaq_predictions_archive ADD PARTITION (year=2024, month=12) LOCATION '/data/etl_archive/iaq_predictions/year=2024/month=12';