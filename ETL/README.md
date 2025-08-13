# ETL Module

Independent ETL (Extract, Transform, Load) module for data processing pipelines.

## Directory Structure

```
ETL/
├── extract/          # Data extraction
│   ├── sensor_data.py    # Sensor data extraction
│   ├── database.py       # Database extraction
│   └── kafka_consumer.py # Kafka message consumption
├── transform/        # Data transformation
│   ├── cleaning.py       # Data cleaning
│   ├── aggregation.py    # Data aggregation
│   └── feature_engineering.py # Feature engineering
├── load/            # Data loading
│   ├── database.py       # Database loading
│   └── file_output.py    # File output
├── pipelines/       # ETL pipeline definitions
│   ├── iaq_pipeline.py   # IAQ data pipeline
│   └── electricity_pipeline.py # Electricity data pipeline
├── config/          # Configuration
│   ├── settings.py       # Settings
│   └── database.py       # Database config
├── utils/           # Utilities
│   ├── logger.py         # Logging
│   └── validators.py     # Data validation
└── tests/           # Test files
```

## Integration

- **Backend**: API interface for triggering ETL tasks
- **Airflow**: Scheduling and monitoring ETL pipelines
- **Data**: Storage for raw data and processed results
- **LLM**: Uses ETL-processed data for training and inference

## Usage

1. **Extract**: Get raw data from sensors, databases, or message queues
2. **Transform**: Clean, aggregate, and engineer features
3. **Load**: Store processed data to target systems
4. **Pipeline**: Combine ETL steps into complete data processing workflows
