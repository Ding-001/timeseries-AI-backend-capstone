FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    cron \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir pydantic-settings

# 复制ETL模块代码
COPY . .

# 创建日志目录
RUN mkdir -p /app/logs

# 复制cron配置文件
COPY etl_crontab /etc/cron.d/etl-cron

# 设置cron权限
RUN echo "# ETL定时任务配置" > /etc/cron.d/etl-cron && \
    echo "0 * * * * root /usr/bin/python3 /app/transform/fact_to_wide.py >> /app/logs/etl_cron.log 2>&1" >> /etc/cron.d/etl-cron && \
    echo "0 2 * * * root /usr/bin/python3 /app/initialize_base_data.py >> /app/logs/etl_stats.log 2>&1" >> /etc/cron.d/etl-cron && \
    echo "0 3 * * * root /usr/bin/python3 /app/export_wide_table_auto.py >> /app/logs/etl_stats.log 2>&1" >> /etc/cron.d/etl-cron && \
    echo "" >> /etc/cron.d/etl-cron && \
    chmod 0644 /etc/cron.d/etl-cron && \
    crontab /etc/cron.d/etl-cron

# 创建启动脚本
RUN echo '#!/bin/bash\n\
echo "Starting ETL container with cron scheduler..."\n\
\n\
# 等待数据库就绪\n\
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
# 自动创建数据库表\n\
echo "Creating database tables..."\n\
python3 scripts/create_tables.py || echo "Tables might already exist"\n\
\n\
# 自动初始化基础数据\n\
echo "Initializing base data..."\n\
python3 initialize_base_data.py || echo "Base data might already exist"\n\
\n\
# 安装cron配置\n\
echo "Installing cron configuration..."\n\
crontab /etc/cron.d/etl-cron\n\
\n\
# 启动cron守护进程\n\
echo "Starting cron daemon..."\n\
service cron start\n\
\n\
# 显示当前cron任务\n\
echo "Current cron jobs:"\n\
crontab -l\n\
\n\
# 创建日志文件\n\
echo "Creating log files..."\n\
touch /app/logs/etl_cron.log /app/logs/etl_stats.log\n\
\n\
# 记录启动完成\n\
echo "$(date): ETL container started successfully" >> /app/logs/etl_stats.log\n\
\n\
echo "ETL scheduler is running. Starting Kafka consumer..."\n\
# 启动Kafka消费者在后台\n\
python3 /app/etl_kafka_consumer.py >> /app/logs/etl_kafka.log 2>&1 &\n\
echo "Kafka consumer started. Monitoring logs..."\n\
tail -f /app/logs/etl_cron.log /app/logs/etl_stats.log /app/logs/etl_kafka.log' > /app/start_etl.sh \
    && chmod +x /app/start_etl.sh

# 设置环境变量
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# 暴露端口（如果需要健康检查）
EXPOSE 8000

CMD ["/app/start_etl.sh"]