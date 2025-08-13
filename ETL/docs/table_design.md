# ETL Database Table Structure Design

## 1. Long Table Design (iaq_fact_v2) - CSV Compatible

The long table maintains 100% consistency with raw CSV data, where each CSV row corresponds to one record in the long table.

```sql
CREATE TABLE iaq_fact_v2 (
    id SERIAL PRIMARY KEY,
    -- Original CSV fields (fully consistent)
    timeslot TIMESTAMP NOT NULL,                    -- Corresponds to CSV Timeslot
    space_identifier VARCHAR(50) NOT NULL,          -- Corresponds to CSV SpaceIdentifier  
    level VARCHAR(10),                              -- Corresponds to CSV Level
    building_identifier VARCHAR(50),                -- Corresponds to CSV BuildingIdentifier
    metric VARCHAR(50) NOT NULL,                    -- Corresponds to CSV Metric
    value DECIMAL(10,2),                           -- Corresponds to CSV Value
    
    -- ETL metadata fields
    kafka_offset BIGINT,                           -- Kafka message offset
    source VARCHAR(50) DEFAULT 'kafka',            -- Data source
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Insert timestamp
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Update timestamp
    
    -- Index optimization
    INDEX idx_timeslot (timeslot),
    INDEX idx_space_metric (space_identifier, metric),
    INDEX idx_timeslot_space (timeslot, space_identifier)
);
```

### Unique Constraints
```sql
-- Prevent duplicate data entries
ALTER TABLE iaq_fact_v2 ADD CONSTRAINT uk_fact_record 
UNIQUE (timeslot, space_identifier, metric);
```

### Data Validation Rules
- **CO2 Range**: 300-5000 ppm
- **Temperature Range**: -10°C to 50°C  
- **Humidity Range**: 0-100%
- **Timeslot Format**: YYYY-MM-DD HH:MM:SS
- **Space Identifier**: Non-null building room codes

## 2. Wide Table Design (iaq_wide_v2) - Analysis Ready

The wide table transforms long table data into analysis-ready format with external data integration.

```sql
CREATE TABLE iaq_wide_v2 (
    id SERIAL PRIMARY KEY,
    
    -- Time dimensions
    timeslot TIMESTAMP NOT NULL,
    year INTEGER,
    month INTEGER,
    day INTEGER,
    hour INTEGER,
    minute INTEGER,
    weekday INTEGER,                    -- 1=Monday, 7=Sunday
    time_period VARCHAR(20),            -- morning/afternoon/evening/night
    
    -- Space dimensions
    space_identifier VARCHAR(50) NOT NULL,
    level VARCHAR(10),
    building_identifier VARCHAR(50),
    
    -- IAQ metrics (pivoted from long table)
    co2 DECIMAL(10,2),                 -- CO2 concentration (ppm)
    temp1 DECIMAL(10,2),               -- Temperature sensor 1 (°C)
    temp2 DECIMAL(10,2),               -- Temperature sensor 2 (°C) 
    humidity DECIMAL(10,2),            -- Relative humidity (%)
    occupancy DECIMAL(10,2),           -- Occupancy count
    
    -- External weather data
    outdoor_temp DECIMAL(10,2),        -- External temperature (°C)
    outdoor_humidity DECIMAL(10,2),    -- External humidity (%)
    weather_condition VARCHAR(50),     -- Weather description
    
    -- Calendar dimensions
    is_holiday BOOLEAN DEFAULT FALSE,   -- Public holiday flag
    is_academic_break BOOLEAN DEFAULT FALSE, -- Academic break flag
    semester VARCHAR(20),              -- Academic semester
    
    -- Derived features
    temp_diff_outdoor DECIMAL(10,2),   -- Indoor-outdoor temperature difference
    humidity_diff_outdoor DECIMAL(10,2), -- Indoor-outdoor humidity difference
    co2_above_threshold BOOLEAN,       -- CO2 > 1000ppm flag
    
    -- ETL metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes for query optimization
    INDEX idx_wide_timeslot (timeslot),
    INDEX idx_wide_space (space_identifier),
    INDEX idx_wide_time_space (timeslot, space_identifier),
    INDEX idx_wide_metrics (co2, temp1, humidity)
);
```

### Unique Constraints
```sql
-- One record per timeslot per space
ALTER TABLE iaq_wide_v2 ADD CONSTRAINT uk_wide_record 
UNIQUE (timeslot, space_identifier);
```

## 3. Data Transformation Logic

### Long to Wide Pivot Operation
```sql
-- Example transformation query
INSERT INTO iaq_wide_v2 (timeslot, space_identifier, co2, temp1, temp2, humidity, occupancy)
SELECT 
    timeslot,
    space_identifier,
    MAX(CASE WHEN metric = 'CO2' THEN value END) as co2,
    MAX(CASE WHEN metric = 'Temp1' THEN value END) as temp1,
    MAX(CASE WHEN metric = 'Temp2' THEN value END) as temp2,
    MAX(CASE WHEN metric = 'Humidity' THEN value END) as humidity,
    MAX(CASE WHEN metric = 'Occupancy' THEN value END) as occupancy
FROM iaq_fact_v2
WHERE timeslot >= '2025-01-01'
GROUP BY timeslot, space_identifier;
```

### External Data Integration
```sql
-- Weather data enrichment
UPDATE iaq_wide_v2 
SET 
    outdoor_temp = w.temperature,
    outdoor_humidity = w.humidity,
    weather_condition = w.condition
FROM weather_cache w
WHERE DATE(iaq_wide_v2.timeslot) = w.date;
```

## 4. Performance Optimization

### Partitioning Strategy
```sql
-- Monthly partitioning for large datasets
CREATE TABLE iaq_fact_v2_2025_01 PARTITION OF iaq_fact_v2
FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
```

### Query Performance
- **Long Table**: Optimized for real-time inserts and metric-based queries
- **Wide Table**: Optimized for analytical queries and ML feature extraction
- **Indexes**: Time-based and spatial indexes for fast filtering
- **Constraints**: Unique constraints prevent duplicates and ensure data quality

## 5. Data Quality Assurance

### Validation Rules
- Range validation for all numeric metrics
- Non-null constraints on critical dimensions
- Foreign key constraints where applicable
- Check constraints for categorical values

### Error Handling
- Transaction rollback on validation failures
- Default value handling for missing external data
- Comprehensive logging for troubleshooting
- Data quality metrics and monitoring