# ETL Module

Independent ETL (Extract, Transform, Load) module responsible for data processing pipelines.

## Directory Structure

```
ETL/
├── extract/          # Data extraction modules
│   ├── __init__.py
│   ├── sensor_data.py    # Sensor data extraction
│   ├── database.py       # Database data extraction
│   └── kafka_consumer.py # Kafka message consumption
├── transform/        # Data transformation modules
│   ├── __init__.py
│   ├── cleaning.py       # Data cleaning
│   ├── aggregation.py    # Data aggregation
│   └── feature_engineering.py # Feature engineering
├── load/            # Data loading modules
│   ├── __init__.py
│   ├── database.py       # Database loading
│   └── file_output.py    # File output
├── pipelines/       # ETL pipeline definitions
│   ├── __init__.py
│   ├── iaq_pipeline.py   # IAQ data pipeline
│   └── electricity_pipeline.py # Electricity data pipeline
├── config/          # Configuration files
│   ├── __init__.py
│   ├── settings.py       # Configuration settings
│   └── database.py       # Database configuration
├── utils/           # Utility functions
│   ├── __init__.py
│   ├── logger.py         # Logging utilities
│   └── data_cleaner.py   # Data cleaning utilities
├── scripts/         # Operational scripts
│   ├── __init__.py
│   ├── create_tables.py  # Database table creation
│   └── update_weather_data.py # Weather data updates
├── tests/           # Test files
│   ├── __init__.py
│   └── test_etl_pipeline.py # ETL pipeline tests
├── archive/         # Archived/optional files
│   └── README.md         # Archive documentation
├── docs/            # Technical documentation
│   ├── table_design.md   # Database table design
│   └── database_config.md # Database configuration
├── models.py        # SQLAlchemy table definitions
├── requirements.txt # Python dependencies
└── README.md        # This file
```

## Core Features

### Data Extraction
- **Kafka Consumer**: Real-time data consumption from Kafka message queues
- **Database Extraction**: Historical data extraction from existing databases
- **Sensor Data Processing**: Direct sensor data file processing

### Data Transformation
- **Data Cleaning**: Handle missing values, outliers, and invalid data
- **Data Aggregation**: Time-based and spatial aggregation
- **Feature Engineering**: Create derived features and time dimensions
- **External Data Integration**: Weather, calendar, and holiday data enrichment

### Data Loading
- **Database Loading**: Efficient bulk loading into PostgreSQL
- **File Output**: Export processed data to various file formats
- **Real-time Updates**: Incremental data updates

## Key Components

### Long Table (iaq_fact_v2)
- Raw sensor data storage
- CSV-compatible format
- 172,700+ records processed
- Unique constraints: (timeslot, space_identifier, metric)

### Wide Table (iaq_wide_v2)
- Analysis-ready format
- 43,188+ records with 39 fields
- External data integration (85.1% weather data coverage)
- Unique constraints: (timeslot, space_identifier)

### External Data Sources
- **Weather API**: Open-Meteo integration
- **Academic Calendar**: UNSW 2025 calendar
- **Public Holidays**: Australian public holidays

## Configuration

### Database Settings
```python
POSTGRES_HOST = "localhost"
POSTGRES_PORT = 5433
POSTGRES_DB = "app"
POSTGRES_USER = "postgres"
POSTGRES_PASSWORD = "changethis"
```

### Kafka Settings
```python
KAFKA_BOOTSTRAP_SERVERS = "localhost:9092"
KAFKA_TOPIC = "iaq_stream_v2"
KAFKA_CONSUMER_GROUP = "etl_consumer_group_v2"
```

## Usage

### Basic ETL Pipeline
```bash
# Initialize database tables
python scripts/create_tables.py

# Run data extraction from Kafka
python extract/kafka_consumer_v2.py

# Transform data to wide table format
python transform/fact_to_wide.py --mode incremental

# Validate pipeline
python validate_etl_pipeline.py
```

### Data Processing Commands
```bash
# Full ETL pipeline execution
python pipelines/full_etl_pipeline.py

# Update weather data
python scripts/update_weather_data.py

# Run data quality checks
python utils/data_cleaner.py --validate
```

## Data Quality Assurance

### Validation Rules
- **CO2 Range**: 300-5000 ppm
- **Temperature Range**: -10°C to 50°C
- **Humidity Range**: 0-100%
- **Timeslot Format**: Valid timestamp format

### Deduplication
- Application-level deduplication
- Database unique constraints
- Batch processing with transaction rollback

### Error Handling
- Comprehensive logging
- Automatic fallback mechanisms
- Transaction-based operations

## Monitoring

### Performance Metrics
- Processing throughput: Records per second
- Data quality scores: Validation pass rates
- External API success rates: Weather data coverage
- System resource usage: Memory and CPU utilization

### Logging
- Structured JSON logging
- Configurable log levels
- Centralized log aggregation ready

## Dependencies

### Core Dependencies
- SQLAlchemy: Database ORM
- Pandas: Data manipulation
- Kafka-Python: Kafka integration
- Requests: HTTP API calls
- PostgreSQL: Primary database

### Development Dependencies
- Pytest: Testing framework
- Black: Code formatting
- Flake8: Code linting

## Testing

```bash
# Run all tests
python -m pytest tests/

# Run specific test
python -m pytest tests/test_etl_pipeline.py

# Run with coverage
python -m pytest --cov=ETL tests/
```

## Deployment

### Docker Integration
The ETL module is designed to work within the project's Docker ecosystem:
- Database containers (PostgreSQL)
- Message queue containers (Kafka)
- Application containers (ETL processors)

### Production Considerations
- Environment-specific configuration
- Resource monitoring and alerting
- Backup and recovery procedures
- Scaling strategies for high-volume data

## Documentation

- **Technical Design**: See `docs/table_design.md`
- **Configuration Guide**: See `docs/database_config.md`
- **Development History**: See `archive/todo.md`

## Contributing

1. Follow existing code structure and patterns
2. Add tests for new functionality
3. Update documentation as needed
4. Follow Python coding standards (PEP 8)

---

**Status**: Production Ready  
**Version**: 2.0  
**Last Updated**: August 2025