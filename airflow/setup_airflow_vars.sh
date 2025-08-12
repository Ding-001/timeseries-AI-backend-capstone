#!/bin/bash
# TFT Airflow variables setting script
# execute this script in the airflow container

airflow variables set TFT_PROJECT_PATH "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/tft_forecast"
airflow variables set DB_HOST "localhost"
airflow variables set DB_PORT "5433"
airflow variables set DB_NAME "app"
airflow variables set DB_USER "postgres"
airflow variables set DB_PASSWORD "changethis"
airflow variables set MIN_QUALITY_SCORE "70.0"
airflow variables set MODEL_PERFORMANCE_THRESHOLD "20.0"
airflow variables set TRAINING_EPOCHS "50"
airflow variables set TRAINING_BATCH_SIZE "64"
airflow variables set SHADOW_DEPLOYMENT_DURATION_HOURS "72"
airflow variables set AUTO_PROMOTION_THRESHOLD "15.0"
airflow variables set ADMIN_EMAIL "admin@yourcompany.com"
airflow variables set ALERT_EMAIL "alerts@yourcompany.com"
airflow variables set MAX_CPU_USAGE "90"
airflow variables set MAX_MEMORY_USAGE "95"
airflow variables set MAX_DISK_USAGE "95"

echo 'all airflow variables set!'
