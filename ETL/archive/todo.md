# ETL System Development Status - Archive

## Project Overview

UNSW Indoor Air Quality (IAQ) monitoring system ETL pipeline - complete transformation from sensor data to analysis-ready data.

**Data Flow**: `CSV Raw Data → Kafka Queue → PostgreSQL Long Table → Wide Table (with external data)`

**Tech Stack**: PostgreSQL (port 5433) + Kafka + Airflow + Python

## System Architecture

### Data Tables
- **Long Table (iaq_fact_v2)**: 172,700 records, CSV-compatible raw data
- **Wide Table (iaq_wide_v2)**: 43,188 records, 39 fields analysis-ready data including:
  - IAQ metrics: CO2, temperature, humidity, occupancy
  - Time dimensions: year/month/day/hour, weekday, time periods
  - External data: weather (85.1% real data), academic calendar, holidays
  - Derived features: indoor-outdoor differences

### Core Components
- **Data Extraction**: `extract/kafka_consumer_v2.py` - Kafka to long table
- **Data Transformation**: `transform/fact_to_wide.py` - long to wide table with external data
- **External Services**: `external/` - weather API, academic calendar, holidays
- **Data Quality**: dual deduplication, value range validation

## Completed Features

### Data Pipeline
- Complete ETL pipeline: CSV → Kafka → Long → Wide table
- Weather data integration (Open-Meteo API, 85.1% coverage)
- UNSW 2025 academic calendar and Australian public holidays
- Indoor-outdoor environmental parameter calculations
- Time dimension feature engineering

### Infrastructure
- PostgreSQL database (dedicated port 5433)
- Kafka message queue (topic: iaq_stream_v2)
- SQLAlchemy ORM models and table structures
- Batch data import and update mechanisms

### Code Quality
- File cleanup: removed 14 duplicate/obsolete files
- 31 core files + 6 archive files structure
- Development/production environment separation
- Comprehensive documentation

## Current Status

### Integration Issues
- **Airflow DAGs**: Some display failed status due to path/dependency issues
- **LLM Service**: Connection issues affecting some workflows
- **Solution**: Manual execution available, automated scheduling in progress

### Production Readiness
- **Data Processing**: Fully functional, tested with real data
- **API Integration**: Weather and calendar services operational
- **Monitoring**: Basic logging and error handling implemented
- **Deployment**: Docker containerized, ready for production

## System Commands

### Data Processing
```bash
# Database initialization
python scripts/create_tables.py

# Long table ETL
python extract/kafka_consumer_v2.py

# Wide table transformation
python transform/fact_to_wide.py --mode incremental

# Full pipeline
python pipelines/full_etl_pipeline.py
```

### Monitoring
```bash
# Check data status
python validate_etl_pipeline.py

# View processing statistics
python analyze_data.sh
```

## Architecture Files
```
ETL/
├── extract/           # Data ingestion from Kafka
├── transform/         # Long to wide table transformation
├── external/          # Weather, calendar, holiday APIs
├── pipelines/         # Complete ETL workflows
├── models.py          # SQLAlchemy table definitions
└── docs/              # Technical documentation
```

---

**Status**: Production Ready  
**Last Updated**: August 2025  
**Data Coverage**: 172,700+ sensor records, 85%+ external data integration