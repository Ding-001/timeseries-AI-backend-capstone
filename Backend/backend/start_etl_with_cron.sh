#!/bin/bash

# ETL container startup script - start cron and keep container running

set -e

echo "Starting ETL container with cron scheduler..."

# create logs directory
mkdir -p /app/logs

# install cron configuration
echo "Installing cron configuration..."
crontab /app/etl_crontab

# start cron service
echo "Starting cron daemon..."
cron

# output current cron jobs
echo "Current cron jobs:"
crontab -l

# record startup time
echo "$(date): ETL container with cron started" >> /app/logs/etl_cron.log

# keep container running and output logs
echo "ETL scheduler is running. Monitoring logs..."
tail -f /app/logs/etl_cron.log /app/logs/etl_stats.log 2>/dev/null || tail -f /dev/null