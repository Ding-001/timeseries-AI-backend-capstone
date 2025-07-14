#!/bin/bash

# ETL容器启动脚本 - 启动cron并保持容器运行

set -e

echo "Starting ETL container with cron scheduler..."

# 创建日志目录
mkdir -p /app/logs

# 安装cron配置
echo "Installing cron configuration..."
crontab /app/etl_crontab

# 启动cron服务
echo "Starting cron daemon..."
cron

# 输出当前cron任务
echo "Current cron jobs:"
crontab -l

# 记录启动时间
echo "$(date): ETL container with cron started" >> /app/logs/etl_cron.log

# 保持容器运行并输出日志
echo "ETL scheduler is running. Monitoring logs..."
tail -f /app/logs/etl_cron.log /app/logs/etl_stats.log 2>/dev/null || tail -f /dev/null