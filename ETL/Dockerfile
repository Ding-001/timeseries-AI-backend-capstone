FROM python:3.11-slim

# set working directory
WORKDIR /app

# install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    cron \
    && rm -rf /var/lib/apt/lists/*

# copy dependency files
COPY requirements.txt .

# install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir pydantic-settings

# copy ETL module code
COPY . .

# create log directory
RUN mkdir -p /app/logs

# copy cron configuration file
COPY etl_crontab /etc/cron.d/etl-cron

# set cron permissions
RUN echo "# ETL scheduled task configuration" > /etc/cron.d/etl-cron && \
    echo "0 * * * * root /usr/bin/python3 /app/transform/fact_to_wide.py >> /app/logs/etl_cron.log 2>&1" >> /etc/cron.d/etl-cron && \
    echo "0 2 * * * root /usr/bin/python3 /app/initialize_base_data.py >> /app/logs/etl_stats.log 2>&1" >> /etc/cron.d/etl-cron && \
    echo "0 3 * * * root /usr/bin/python3 /app/export_wide_table_auto.py >> /app/logs/etl_stats.log 2>&1" >> /etc/cron.d/etl-cron && \
    echo "" >> /etc/cron.d/etl-cron && \
    chmod 0644 /etc/cron.d/etl-cron && \
    crontab /etc/cron.d/etl-cron

# create startup script
RUN echo '#!/bin/bash\n\
echo "Starting ETL container with cron scheduler..."\n\
\n\
# wait for database to be ready\n\
echo "Waiting for database to be ready..."\n\
for i in {1..30}; do\n\
  if pg_isready -h db -p 5432 -U postgres; then\n\
    echo "Database is ready!"\n\
    break\n\
  fi\n\
  echo "Database not ready yet, waiting... ($i/30)"\n\
  sleep 2\n\
done\n\
\n\
# automatically create database tables\n\
echo "Creating database tables..."\n\
python3 scripts/create_tables.py || echo "Tables might already exist"\n\
\n\
# automatically initialize base data\n\
echo "Initializing base data..."\n\
python3 initialize_base_data.py || echo "Base data might already exist"\n\
\n\
# install cron configuration\n\
echo "Installing cron configuration..."\n\
crontab /etc/cron.d/etl-cron\n\
\n\
# start cron daemon\n\
echo "Starting cron daemon..."\n\
service cron start\n\
\n\
# show current cron jobs\n\
echo "Current cron jobs:"\n\
crontab -l\n\
\n\
# create log files\n\
echo "Creating log files..."\n\
touch /app/logs/etl_cron.log /app/logs/etl_stats.log\n\
\n\
# record startup completion\n\
echo "$(date): ETL container started successfully" >> /app/logs/etl_stats.log\n\
\n\
echo "ETL scheduler is running. Starting Kafka consumer..."\n\
# start Kafka consumer in background\n\
python3 /app/etl_kafka_consumer.py >> /app/logs/etl_kafka.log 2>&1 &\n\
echo "Kafka consumer started. Monitoring logs..."\n\
tail -f /app/logs/etl_cron.log /app/logs/etl_stats.log /app/logs/etl_kafka.log' > /app/start_etl.sh \
    && chmod +x /app/start_etl.sh

# set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# expose port (if health check is needed)
EXPOSE 8000

CMD ["/app/start_etl.sh"]