# TFT Prediction System Airflow DAGs

This directory contains Airflow workflow definitions for the TFT Indoor Air Quality Prediction System.

## DAG Overview

### 1. tft_prediction_dag.py
- **Function**: Main prediction pipeline
- **Schedule**: Executes every 2 hours
- **Tasks**:
  - System health check
  - Data availability check
  - Model file validation
  - Execute prediction
  - Prediction quality validation
  - Monitoring and alerts
  - Data cleanup
  - Success notification

### 2. tft_maintenance_dag.py
- **Function**: Daily system maintenance
- **Schedule**: Executes daily at 2:00 AM
- **Tasks**:
  - Daily health check
  - System backup
  - System cleanup
  - System diagnostics
  - Model performance check
  - Generate maintenance report
  - Send maintenance summary

## Deployment Configuration

### 1. Airflow Variable Configuration

Configure the following variables in Airflow Web UI:

```bash
# Project path
TFT_PROJECT_PATH=/path/to/tft_forecast

# Database configuration
DB_HOST=localhost
DB_PORT=5433
DB_NAME=app
DB_USER=postgres
DB_PASSWORD=changethis

# Quality threshold
MIN_QUALITY_SCORE=70.0
```

### 2. Environment Preparation

#### Install Dependencies
```bash
# Install Airflow
pip install apache-airflow[postgres,redis]

# Install TFT project dependencies
pip install -r requirements.txt
```

#### Configure Airflow
```bash
# Initialize database
airflow db init

# Create user
airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@yourcompany.com

# Set DAG directory
export AIRFLOW__CORE__DAGS_FOLDER=/path/to/tft_forecast/airflow_dags
```

### 3. Connection Configuration

Configure the following connections in Airflow Web UI:

#### PostgreSQL Connection
- **Connection ID**: `postgres_default`
- **Connection Type**: `Postgres`
- **Host**: `localhost`
- **Schema**: `app`
- **Login**: `postgres`
- **Password**: `changethis`
- **Port**: `5433`

### 4. Email Notification Configuration

Configure SMTP settings in `airflow.cfg`:

```ini
[smtp]
smtp_host = smtp.gmail.com
smtp_starttls = True
smtp_ssl = False
smtp_user = your-email@gmail.com
smtp_password = your-app-password
smtp_port = 587
smtp_mail_from = your-email@gmail.com
```

## Monitoring and Alerts

### 1. DAG Monitoring

- **Web UI**: Monitor DAG run status through Airflow Web UI
- **Logs**: View task logs to understand detailed execution
- **Alerts**: Configure email alerts to get failure notifications

### 2. Custom Metrics

DAGs will push the following metrics to XCom:
- System health status
- Prediction quality score
- Alert count
- Cleanup results

### 3. Fault Handling

#### Common Issues
1. **Model file missing**: Check if model training is completed
2. **Database connection failure**: Verify database service status
3. **Insufficient system resources**: Check CPU/memory usage
4. **Prediction quality decline**: Consider model retraining

#### Recovery Strategies
- **Auto retry**: DAG configured with automatic retry mechanism
- **Backup tasks**: Prediction tasks have Bash backup solutions
- **Skip strategy**: Maintenance tasks allow partial failures

## Performance Optimization

### 1. Parallel Execution
- Check tasks execute in parallel to improve efficiency
- Independent tasks have no dependency relationships

### 2. Resource Management
- Set task timeout to avoid infinite waiting
- Limit maximum active runs

### 3. Data Transfer
- Use XCom to pass data between tasks
- Avoid passing large data objects

## Security Considerations

### 1. Credential Management
- Use Airflow variables to store sensitive information
- Avoid hardcoding passwords in code

### 2. Access Control
- Configure appropriate user roles
- Restrict DAG editing permissions

### 3. Log Security
- Avoid leaking sensitive information in logs
- Regularly clean old logs

## Extension Guide

### 1. Add New Tasks
```python
def new_task_function(**context):
    # Task logic
    pass

new_task = PythonOperator(
    task_id='new_task',
    python_callable=new_task_function,
    dag=dag
)

# Add to dependency chain
existing_task >> new_task
```

### 2. Integrate External Systems
- **Email system**: Later if needed, can add email alert system

### 3. Custom Sensors
```python
from airflow.sensors.base import BaseSensorOperator

class CustomSensor(BaseSensorOperator):
    def poke(self, context):
        # Custom check logic
        return True
```

## Troubleshooting

### 1. View Logs
```bash
# View task logs
airflow tasks log tft_prediction_pipeline run_prediction 2025-01-01

# View DAG logs
airflow dags show tft_prediction_pipeline
```

### 2. Manual Testing
```bash
# Test single task
airflow tasks test tft_prediction_pipeline run_prediction 2025-01-01

# Backfill historical data
airflow dags backfill tft_prediction_pipeline -s 2025-01-01 -e 2025-01-02
```

### 3. Debug Mode
- Set debug=True in development environment
- Use print statements to output debug information
- Check XCom data transfer
