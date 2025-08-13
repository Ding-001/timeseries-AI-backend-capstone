# ETL System Development Status and Task List

## Project Overview

ETL data processing pipeline for UNSW Indoor Air Quality (IAQ) monitoring system, implementing complete transformation from sensor data to analysis-ready data.

**Data Flow**: `Raw CSV Data → Kafka Message Queue → PostgreSQL Fact Table → Wide Table (with external data)`

**Technology Stack**: PostgreSQL (port 5433) + Kafka + Airflow + Python

## Core Architecture

### 1. Data Table Structure

- **Fact Table (iaq_fact_v2)**: 172,700 records, raw data matching CSV format
- **Wide Table (iaq_wide_v2)**: 43,188 records, 39-field analysis-ready data including:
  - IAQ Metrics: CO2, temperature, humidity, occupancy
  - Time Dimensions: year, month, day, hour, minute, weekday, time categories
  - External Data: weather (85.1% real data), academic calendar, holidays
  - Derived Features: indoor-outdoor temperature/humidity/CO2 differences

### 2. Core Modules

- **Data Extraction**: `extract/kafka_consumer_v2.py` - Consume data from Kafka to fact table
- **Data Transformation**: `transform/fact_to_wide.py` - Transform fact to wide table with external data
- **External Services**: `external/` - Weather API, academic calendar, holiday services
- **Data Quality**: Dual deduplication (application + database constraints), value range validation

### 3. Data Quality Assurance

- **Deduplication**: Unique constraints on fact table `(timeslot,space_identifier,metric)` and wide table `(timeslot,space_identifier)`
- **Data Validation**: Range checks for CO2 (300-5000ppm), temperature (-10-50°C), humidity (0-100%)
- **External Data**: Use default values when weather API fails to ensure data integrity
- **Error Recovery**: Batch transaction processing with automatic rollback on failure

## Completed Features

### Data Processing Pipeline

- [x] Complete ETL pipeline: CSV → Kafka → Fact Table → Wide Table
- [x] Fact table: 172,700 records (deduplicated), Wide table: 43,188 records
- [x] Weather data integration (Open-Meteo API, 85.1% coverage)
- [x] UNSW 2025 academic calendar and Australia public holidays
- [x] Indoor-outdoor environmental parameter difference calculations
- [x] Time dimension feature engineering and occupancy classification

### System Infrastructure

- [x] PostgreSQL database connection (isolated port 5433)
- [x] Kafka message queue integration (topic: iaq_stream_v2)
- [x] SQLAlchemy ORM models and table structures
- [x] Cyclic sensor data simulator
- [x] Batch data import and update mechanisms

### Code Quality and Maintenance

- [x] File cleanup: Removed 14 duplicate/obsolete files
- [x] Code structure: 31 core files + 6 archive files
- [x] Configuration management: Development/production environment separation
- [x] Documentation: Detailed table design and API specifications

## Current Issues and Solutions

### Airflow Integration Status

- **Issue**: DAG files exist but some show failed status
- **Cause**: Container path issues, missing dependencies, LLM service connection
- **Solution**:
  - Fixed ETL module path mapping in containers
  - Added error handling to avoid LLM service dependency
  - Simplified DAG to reduce complex dependencies

### Currently Available DAGs

- `simple_etl_pipeline.py` - Simplified ETL pipeline (environment check + data processing)
- `llm_insight_pipeline.py` - LLM insight analysis pipeline
- `iaq_data_pipeline.py` - Basic data pipeline

## Pending Tasks

_All ETL-related tasks are currently completed_

## Key File Structure

```
ETL/
├── config/          # Configuration files
├── extract/         # Data extraction (Kafka consumer)
├── transform/       # Data transformation (fact → wide table)
├── external/        # External data services
├── utils/           # Utility modules
├── scripts/         # Database scripts
├── simulate/        # Data simulator
├── archive/         # Archive files (6 optional files)
└── docs/           # Documentation

airflow/dags/        # Airflow scheduling files
```

## Run Commands

### Data Processing

```bash
# Database initialization
python scripts/create_tables.py

# Start Kafka consumer
python extract/kafka_consumer_v2.py

# Execute fact to wide table transformation
python transform/fact_to_wide.py

# Batch update weather data
python scripts/update_weather_data.py
```

### Data Simulation

```bash
# Test mode (small data)
python simulate/cyclic_sensor_simulator.py test

# Full import
python simulate/cyclic_sensor_simulator.py full

# Continuous simulation
python simulate/cyclic_sensor_simulator.py
```

### Data Analysis

```bash
# Data export
python export_wide_table_auto.py

# ETL pipeline validation
python validate_etl_pipeline.py

# Data quality check
python test_etl_pipeline.py
```

## Configuration Details

### Current Configuration

- **Database**: postgresql://postgres:changethis@localhost:5433/app
- **Kafka**: localhost:9092, topic: iaq_stream_v2, consumer group: etl_consumer_group_v3
- **Batch Processing**: 100 records/batch, 30s interval (normal) / 500 records/batch, 0s delay (fast import)
- **Airflow**: localhost:8081 (avoiding port conflicts)

### Data Quality Metrics

- **Data Coverage**: 6.5 months historical data, 9 rooms, 4 IAQ metrics
- **Data Integrity**: Fact table records/4 ≈ Wide table records (43,175 expected vs 43,188 actual)
- **External Data**: 85.1% real weather data, complete academic calendar and holidays
- **Data Quality**: Duplicate records cleaned, built-in value range validation

## Important Notes

### System Integration

1. **Port Isolation**: ETL uses independent PostgreSQL (5433) to avoid conflicts with main system
2. **Consumer Group**: Uses v3 version to avoid conflicts with test environment
3. **Time Handling**: Unified UTC time storage, supports multiple format parsing
4. **Error Handling**: Batch transactions, failure rollback, external service degradation

### Data Processing

1. **NULL Value Handling**: Use default values when external data fails, compatible with TFT models
2. **Character Encoding**: Unified UTF-8 processing for Chinese room names
3. **Numeric Precision**: Use DECIMAL to ensure floating-point precision
4. **Deduplication Strategy**: Dual protection with application layer + database constraints

## Next Steps

_ETL system development completed, awaiting new tasks_

---

**Summary**: ETL system core functionality completed with excellent data quality. Focus now on Airflow integration and production environment deployment.
