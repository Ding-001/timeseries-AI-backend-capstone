# ETL Database Table Design

## 1. Fact Table Design (iaq_fact_v2) - CSV Compatible

The fact table maintains 100% consistency with original CSV data, where each CSV row corresponds to one record in the fact table.

```sql
CREATE TABLE iaq_fact_v2 (
    id SERIAL PRIMARY KEY,
    -- CSV fields (exact match)
    timeslot TIMESTAMP NOT NULL,                    -- CSV Timeslot
    space_identifier VARCHAR(50) NOT NULL,          -- CSV SpaceIdentifier
    level VARCHAR(10),                              -- CSV Level
    building_identifier VARCHAR(50),                -- CSV BuildingIdentifier
    metric VARCHAR(50) NOT NULL,                    -- CSV Metric
    value DECIMAL(10,2),                           -- CSV Value

    -- ETL metadata
    kafka_offset BIGINT,                           -- Kafka message offset
    source VARCHAR(50) DEFAULT 'kafka',            -- Data source
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Insert time
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Update time

    -- Indexes
    INDEX idx_timeslot (timeslot),
    INDEX idx_space_metric (space_identifier, metric),
    INDEX idx_timeslot_space (timeslot, space_identifier)
);
```

## 2. Wide Table Design (iaq_wide_v2) - Enriched Data

The wide table consolidates all metrics for the same time and space into one row, enriched with contextual information.

```sql
CREATE TABLE iaq_wide_v2 (
    id SERIAL PRIMARY KEY,

    -- Base dimensions (from CSV)
    timeslot TIMESTAMP NOT NULL,
    space_identifier VARCHAR(50) NOT NULL,
    level VARCHAR(10),
    building_identifier VARCHAR(50),

    -- IAQ metrics (from fact table)
    co2 DECIMAL(10,2),                             -- CO2 concentration (ppm)
    humidity DECIMAL(10,2),                        -- Humidity (%)
    temperature DECIMAL(10,2),                     -- Indoor temperature (°C)
    occupancy DECIMAL(10,2),                       -- Occupancy rate

    -- Time dimensions
    year INT,                                      -- Year
    month INT,                                     -- Month
    day INT,                                       -- Day
    hour INT,                                      -- Hour
    minute INT,                                    -- Minute
    day_of_week INT,                              -- Day of week (1-7)
    is_weekend BOOLEAN,                           -- Weekend flag

    -- UNSW academic calendar
    academic_term VARCHAR(20),                     -- Term1/Term2/Term3/Summer
    academic_week INT,                             -- Week number (1-10)
    is_study_break BOOLEAN,                       -- Study break flag
    is_exam_period BOOLEAN,                       -- Exam period flag
    academic_event VARCHAR(200),                   -- Major events (e.g., O-Week)

    -- Australia public holidays
    is_public_holiday BOOLEAN,                    -- Public holiday flag
    holiday_name VARCHAR(100),                     -- Holiday name
    is_nsw_school_holiday BOOLEAN,               -- NSW school holiday flag

    -- Weather data (from external API)
    outdoor_temperature DECIMAL(5,2),              -- Outdoor temperature (°C)
    outdoor_humidity DECIMAL(5,2),                 -- Outdoor humidity (%)
    outdoor_co2 DECIMAL(10,2),                     -- Outdoor CO2 (ppm)
    weather_condition VARCHAR(50),                 -- Weather condition
    wind_speed DECIMAL(5,2),                      -- Wind speed (km/h)
    atmospheric_pressure DECIMAL(6,2),             -- Atmospheric pressure (hPa)
    uv_index DECIMAL(3,1),                        -- UV index

    -- Derived features
    temp_indoor_outdoor_diff DECIMAL(5,2),         -- Indoor-outdoor temperature diff
    humidity_indoor_outdoor_diff DECIMAL(5,2),     -- Indoor-outdoor humidity diff
    co2_indoor_outdoor_diff DECIMAL(10,2),         -- Indoor-outdoor CO2 diff
    time_of_day_category VARCHAR(20),             -- Time category
    occupancy_category VARCHAR(20),                -- Occupancy category

    -- ETL metadata
    source VARCHAR(50) DEFAULT 'etl',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Constraints and indexes
    UNIQUE KEY uk_timeslot_space (timeslot, space_identifier),
    INDEX idx_timeslot (timeslot),
    INDEX idx_academic_term (academic_term),
    INDEX idx_is_public_holiday (is_public_holiday)
);
```

## 3. Supporting Tables

### 3.1 UNSW Academic Calendar

```sql
CREATE TABLE unsw_academic_calendar (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    academic_year INT,
    term VARCHAR(20),
    week_number INT,
    is_study_break BOOLEAN DEFAULT FALSE,
    is_exam_period BOOLEAN DEFAULT FALSE,
    event_name VARCHAR(200),
    event_type VARCHAR(50),
    UNIQUE KEY uk_date (date)
);
```

### 3.2 Australia Public Holidays

```sql
CREATE TABLE australia_public_holidays (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    holiday_name VARCHAR(100),
    holiday_type VARCHAR(50),              -- National/NSW State
    is_bank_holiday BOOLEAN,
    UNIQUE KEY uk_date (date)
);
```

## 4. Fact to Wide Table Transformation

### 4.1 Transformation Steps

1. **Data Aggregation**: Aggregate records with same timeslot and space_identifier
2. **Metric Pivoting**: Pivot metric column values to wide table columns (co2, humidity, etc.)
3. **Time Dimension Calculation**: Extract year, month, day, hour, minute from timeslot
4. **External Data Joining**:
   - Query UNSW academic calendar for term information
   - Query public holidays for holiday information
   - Call weather API for outdoor weather data (including outdoor CO2)
5. **Derived Feature Calculation**: Calculate temperature diff, humidity diff, CO2 diff, time categories

### 4.2 Update Strategy

- **Incremental Update**: Process only new or modified data
- **Batch Processing**: Process data every 30 minutes
- **Idempotency**: Use UPSERT to ensure duplicate executions don't create duplicate data

### 4.3 SQL Example

```sql
INSERT INTO iaq_wide_v2 (
    timeslot, space_identifier, level, building_identifier,
    co2, humidity, temperature, occupancy,
    year, month, day, hour, minute, day_of_week, is_weekend,
    outdoor_co2, co2_indoor_outdoor_diff
    -- other fields...
)
SELECT
    f.timeslot,
    f.space_identifier,
    f.level,
    f.building_identifier,
    MAX(CASE WHEN f.metric = 'CO2' THEN f.value END) as co2,
    MAX(CASE WHEN f.metric = 'Humidity' THEN f.value END) as humidity,
    MAX(CASE WHEN f.metric = 'Temperature' THEN f.value END) as temperature,
    MAX(CASE WHEN f.metric = 'Occupancy' THEN f.value END) as occupancy,
    EXTRACT(YEAR FROM f.timeslot) as year,
    EXTRACT(MONTH FROM f.timeslot) as month,
    EXTRACT(DAY FROM f.timeslot) as day,
    EXTRACT(HOUR FROM f.timeslot) as hour,
    EXTRACT(MINUTE FROM f.timeslot) as minute,
    EXTRACT(DOW FROM f.timeslot) + 1 as day_of_week,
    EXTRACT(DOW FROM f.timeslot) IN (0, 6) as is_weekend,
    w.outdoor_co2,
    MAX(CASE WHEN f.metric = 'CO2' THEN f.value END) - w.outdoor_co2 as co2_indoor_outdoor_diff
FROM iaq_fact_v2 f
LEFT JOIN weather_data w ON DATE_TRUNC('hour', f.timeslot) = w.timestamp
WHERE f.timeslot >= :last_processed_time
GROUP BY f.timeslot, f.space_identifier, f.level, f.building_identifier, w.outdoor_co2
ON CONFLICT (timeslot, space_identifier)
DO UPDATE SET
    co2 = EXCLUDED.co2,
    humidity = EXCLUDED.humidity,
    temperature = EXCLUDED.temperature,
    occupancy = EXCLUDED.occupancy,
    outdoor_co2 = EXCLUDED.outdoor_co2,
    co2_indoor_outdoor_diff = EXCLUDED.co2_indoor_outdoor_diff,
    updated_at = CURRENT_TIMESTAMP;
```

## 5. Airflow Scheduling Design

### 5.1 DAG Structure

```
iaq_etl_pipeline (runs every 30 minutes)
├── 1. check_new_data_task
├── 2. extract_from_kafka_task
├── 3. transform_to_wide_table_task
│   ├── 3.1 aggregate_metrics
│   ├── 3.2 fetch_weather_data (including outdoor CO2)
│   ├── 3.3 fetch_academic_calendar
│   └── 3.4 fetch_public_holidays
├── 4. calculate_derived_features_task (including CO2 indoor-outdoor diff)
├── 5. data_quality_check_task
└── 6. update_etl_job_log_task
```

### 5.2 Scheduling Frequency

- **Main ETL Pipeline**: Every 30 minutes (matches data collection frequency)
- **Academic Calendar Update**: Daily at midnight
- **Public Holiday Update**: Monthly
- **Weather Data**: Every 30 minutes (synced with main pipeline)

### 5.3 Data Source Integration

- **Weather API**: OpenWeatherMap API or BOM (Bureau of Meteorology)
- **Outdoor CO2 Data**: Environmental monitoring station API or global average (~420ppm) as baseline
- **UNSW Academic Calendar**: Regular scraping from UNSW website or API
- **Australia Public Holidays**: Government open data API

## 6. Data Quality Assurance

1. **Completeness Check**: Ensure all required fields have values
2. **Range Check**:
   - Temperature (-10 to 50°C)
   - Humidity (0-100%)
   - CO2 (300-5000ppm)
3. **Consistency Check**:
   - Indoor CO2 should be higher than or close to outdoor CO2
   - CO2 difference should be within reasonable range
4. **Timeliness Check**: Data delay should not exceed 1 hour
