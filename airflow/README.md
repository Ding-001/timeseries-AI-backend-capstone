# Airflow Data Pipeline System

> Apache Airflow 2.7.3 based intelligent building data processing and prediction task scheduling system

## What is Airflow?

Apache Airflow is a platform to programmatically author, schedule and monitor workflows. In this project, Airflow orchestrates:

- **Data Processing Pipelines**: Automated ETL processes for indoor air quality (IAQ) data
- **Machine Learning Workflows**: TFT model training, evaluation, and deployment
- **System Monitoring**: Health checks, backups, and maintenance tasks
- **LLM Integration**: AI-powered insights and analysis automation

## Quick Start

### Prerequisites

- Docker installed and running
- At least 2GB available memory
- Port 8081 available

### Deploy Airflow

```bash
cd airflow/
./start-official.sh
```

### Access Information

- **Web UI**: http://localhost:8081
- **Username**: admin
- **Password**: admin

## Testing Guide

### Available Test DAGs

#### 1. **simple_test** - Basic Functionality Test

**Purpose**: Verify core Airflow functionality

- Tasks: Hello World output + basic math calculation
- Dependencies: None
- Usage: Quick verification that Airflow is working

```bash
# Test basic functionality
docker exec airflow-standalone airflow dags test simple_test 2023-01-01
```

#### 2. **test_etl_pipeline** - ETL Environment Test

**Purpose**: Validate ETL environment and database connectivity

- Tasks: Python test → ETL validation → database check → bash test
- Dependencies: ETL project structure, database connection
- Usage: Comprehensive environment validation

```bash
# Test ETL integration
docker exec airflow-standalone airflow dags test test_etl_pipeline 2023-01-01
```

#### 3. **health_check** - System Health Test

**Purpose**: System resource and environment validation

- Tasks: bash test, python test, environment check, system info
- Dependencies: None
- Usage: System diagnostics and troubleshooting

```bash
# Trigger health check
docker exec airflow-standalone airflow dags trigger health_check
```

### Test Result Standards

- **Success**: All tasks green, no ERROR logs
- **Warning**: Some tasks succeed with warnings, system usable but needs attention
- **Failed**: Tasks show red status, requires troubleshooting

### Quick Test Commands

```bash
# 1. Basic functionality (recommended first)
docker exec airflow-standalone airflow dags test simple_test 2023-01-01

# 2. ETL environment validation
docker exec airflow-standalone airflow dags test test_etl_pipeline 2023-01-01

# 3. View all available DAGs
docker exec airflow-standalone airflow dags list

# 4. Check container status
docker ps | grep airflow-standalone
```

## Production DAGs

### Data Processing

- **iaq_data_pipeline**: Complete IAQ data processing and model prediction (every 6 hours)
- **simple_etl_pipeline**: Simplified ETL workflow simulation (every 2 hours)

### Machine Learning

- **tft_training_dag**: Automated TFT model training and version management (weekly)
- **tft_prediction_dag**: Real-time prediction and quality monitoring (every 2 hours)
- **tft_shadow_deployment**: Shadow deployment and model validation
- **tft_maintenance_dag**: System maintenance and monitoring

### AI Integration

- **llm_insight_pipeline**: LLM-powered insights and analysis (every 12 hours)

## Architecture

```
airflow/
├── dags/                    # DAG definitions
│   ├── simple_test.py       # Basic test
│   ├── test_etl_dag.py     # ETL test
│   ├── health_check.py     # System health
│   └── [production DAGs]   # ML & data pipelines
├── logs/                   # Execution logs
├── start-official.sh       # Deployment script
└── README.md              # This file
```

## Troubleshooting

### Common Issues

```bash
# Check task logs
docker exec airflow-standalone airflow tasks log dag_name task_name 2023-01-01

# Validate DAG syntax
docker exec airflow-standalone python /opt/airflow/dags/your_dag.py

# Restart service
docker stop airflow-standalone && ./start-official.sh
```

### Emergency Recovery

```bash
# Complete system reset
docker stop airflow-standalone
docker rm airflow-standalone
docker volume rm airflow-data
./start-official.sh
```

## Key Features

- **Containerized Deployment**: Single Docker container with SQLite database
- **Web-based Monitoring**: Rich UI for workflow visualization and management
- **Automated Scheduling**: Cron-based task scheduling with dependency management
- **Error Handling**: Retry mechanisms and failure notifications
- **Scalable Architecture**: Ready for production with minimal configuration

## Development

### Adding New DAGs

1. Create Python file in `dags/` directory
2. Define DAG with tasks and dependencies
3. Test manually: `airflow tasks test dag_name task_name date`
4. Enable in Web UI

### Best Practices

- Start with simple test DAGs to verify functionality
- Use meaningful task and DAG names
- Implement proper error handling and logging
- Test thoroughly before production deployment

---

**Deployment**: Docker Standalone Mode  
**Version**: Apache Airflow 2.7.3  
**Status**: Production Ready
