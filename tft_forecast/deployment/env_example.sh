#!/bin/bash

# TFT预测系统部署环境配置示例
# 复制此文件为 env_production.sh 或 env_shadow.sh 并填入实际值

# =============================================================================
# 基础配置
# =============================================================================

# 部署环境标识 (production, staging, shadow, development)
export DEPLOY_ENV="shadow"

# 项目路径配置
export TFT_PROJECT_PATH="/opt/tft_forecast"
export SHADOW_DEPLOY_PATH="/opt/shadow_deployments"

# =============================================================================  
# 数据库配置
# =============================================================================

# 生产环境数据库
export PROD_DB_HOST="production-db.internal.com"
export PROD_DB_PORT="5432"
export PROD_DB_NAME="tft_production"
export PROD_DB_USER="tft_user"
export PROD_DB_PASSWORD="your_secure_production_password"

# Shadow/测试环境数据库
export SHADOW_DB_HOST="shadow-db.internal.com"
export SHADOW_DB_PORT="5432" 
export SHADOW_DB_NAME="tft_shadow"
export SHADOW_DB_USER="tft_shadow_user"
export SHADOW_DB_PASSWORD="your_shadow_password"

# 开发环境数据库
export DEV_DB_HOST="localhost"
export DEV_DB_PORT="5433"
export DEV_DB_NAME="app"
export DEV_DB_USER="postgres"
export DEV_DB_PASSWORD="changethis"

# =============================================================================
# Airflow配置
# =============================================================================

# Airflow数据库
export AIRFLOW_DB_HOST="airflow-db.internal.com"
export AIRFLOW_DB_PORT="5432"
export AIRFLOW_DB_NAME="airflow"
export AIRFLOW_DB_USER="airflow_user"
export AIRFLOW_DB_PASSWORD="airflow_password"

# Airflow Web服务器
export AIRFLOW_WEBSERVER_HOST="airflow.internal.com"
export AIRFLOW_WEBSERVER_PORT="8080"

# =============================================================================
# 邮件和通知配置
# =============================================================================

# SMTP配置
export SMTP_HOST="smtp.company.com"
export SMTP_PORT="587"
export SMTP_USER="tft-alerts@company.com"
export SMTP_PASSWORD="smtp_password"
export SMTP_FROM="tft-system@company.com"

# 通知邮箱列表
export ALERT_EMAILS="ops@company.com,dev-team@company.com"
export MAINTENANCE_EMAILS="ops@company.com"
export CRITICAL_ALERTS_EMAIL="oncall@company.com"

# Slack配置（可选）
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
export SLACK_CHANNEL="#tft-alerts"

# =============================================================================
# 监控和日志配置
# =============================================================================

# 日志配置
export LOG_LEVEL="INFO"
export LOG_PATH="/var/log/tft-forecast"
export LOG_RETENTION_DAYS="30"

# 监控配置
export ENABLE_MONITORING="true"
export MONITORING_INTERVAL_MINUTES="5"
export HEALTH_CHECK_TIMEOUT="60"

# 性能阈值
export CPU_WARNING_THRESHOLD="70"
export CPU_CRITICAL_THRESHOLD="85"
export MEMORY_WARNING_THRESHOLD="75"
export MEMORY_CRITICAL_THRESHOLD="90"
export DISK_WARNING_THRESHOLD="80"
export DISK_CRITICAL_THRESHOLD="95"

# =============================================================================
# 业务配置
# =============================================================================

# 预测配置
export PREDICTION_INTERVAL_HOURS="2"
export PREDICTION_HORIZON_HOURS="168"  # 7天
export MIN_QUALITY_SCORE="70.0"

# 数据质量阈值
export CO2_MIN="300"
export CO2_MAX="2000"
export TEMPERATURE_MIN="15"
export TEMPERATURE_MAX="35"
export HUMIDITY_MIN="20"
export HUMIDITY_MAX="80"
export OCCUPANCY_MIN="0"
export OCCUPANCY_MAX="10"

# =============================================================================
# 安全配置
# =============================================================================

# 系统用户
export TFT_USER="tftuser"
export TFT_GROUP="tftuser"

# 文件权限
export CONFIG_FILE_PERMISSION="600"
export LOG_FILE_PERMISSION="644"
export SCRIPT_PERMISSION="755"

# 网络配置
export ALLOWED_NETWORKS="10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
export DB_CONNECTION_TIMEOUT="30"
export MAX_DB_CONNECTIONS="20"

# =============================================================================
# 备份配置
# =============================================================================

# 备份路径
export BACKUP_PATH="/backup/tft-forecast"
export BACKUP_RETENTION_DAYS="30"
export MODEL_BACKUP_RETENTION_COUNT="10"

# S3备份配置（可选）
export AWS_S3_BUCKET="tft-backups"
export AWS_S3_REGION="ap-southeast-2"
export AWS_ACCESS_KEY_ID="your_aws_access_key"
export AWS_SECRET_ACCESS_KEY="your_aws_secret_key"

# =============================================================================
# 性能和资源配置
# =============================================================================

# Python配置
export PYTHONPATH="$TFT_PROJECT_PATH:$PYTHONPATH"
export PYTORCH_CUDA_ALLOC_CONF="max_split_size_mb:128"
export OMP_NUM_THREADS="4"

# 内存配置
export PREDICTION_BATCH_SIZE="64"
export MAX_MEMORY_USAGE_MB="8192"

# 并发配置
export MAX_CONCURRENT_PREDICTIONS="2"
export WORKER_PROCESSES="4"

# =============================================================================
# 开发和调试配置
# =============================================================================

# 调试模式
export DEBUG="false"
export VERBOSE_LOGGING="false"
export ENABLE_PROFILING="false"

# 测试配置
export RUN_TESTS_ON_DEPLOY="true"
export TEST_TIMEOUT="300"
export SKIP_MODEL_TESTS="false"

# =============================================================================
# 环境特定覆盖
# =============================================================================

# 根据部署环境设置特定值
case "$DEPLOY_ENV" in
    "production")
        export DB_HOST="$PROD_DB_HOST"
        export DB_PORT="$PROD_DB_PORT"
        export DB_NAME="$PROD_DB_NAME"
        export DB_USER="$PROD_DB_USER"
        export DB_PASSWORD="$PROD_DB_PASSWORD"
        export DEBUG="false"
        export LOG_LEVEL="INFO"
        ;;
    "shadow"|"staging")
        export DB_HOST="$SHADOW_DB_HOST"
        export DB_PORT="$SHADOW_DB_PORT"
        export DB_NAME="$SHADOW_DB_NAME"
        export DB_USER="$SHADOW_DB_USER"
        export DB_PASSWORD="$SHADOW_DB_PASSWORD"
        export DEBUG="false"
        export LOG_LEVEL="INFO"
        ;;
    "development")
        export DB_HOST="$DEV_DB_HOST"
        export DB_PORT="$DEV_DB_PORT"
        export DB_NAME="$DEV_DB_NAME"
        export DB_USER="$DEV_DB_USER"
        export DB_PASSWORD="$DEV_DB_PASSWORD"
        export DEBUG="true"
        export LOG_LEVEL="DEBUG"
        ;;
    *)
        echo "Warning: Unknown DEPLOY_ENV: $DEPLOY_ENV"
        ;;
esac

# =============================================================================
# 验证函数
# =============================================================================

validate_config() {
    echo "验证环境配置..."
    
    # 必需变量检查
    local required_vars=(
        "DEPLOY_ENV"
        "DB_HOST"
        "DB_PORT"
        "DB_NAME"
        "DB_USER"
        "DB_PASSWORD"
        "TFT_PROJECT_PATH"
    )
    
    local missing_vars=()
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var:-}" ]]; then
            missing_vars+=("$var")
        fi
    done
    
    if [[ ${#missing_vars[@]} -gt 0 ]]; then
        echo "Error: 以下必需的环境变量未设置:"
        printf '  %s\n' "${missing_vars[@]}"
        return 1
    fi
    
    echo "环境配置验证通过"
    return 0
}

# =============================================================================
# 配置展示函数
# =============================================================================

show_config() {
    echo "=========================================="
    echo "TFT预测系统部署配置"
    echo "=========================================="
    echo "部署环境: $DEPLOY_ENV"
    echo "项目路径: $TFT_PROJECT_PATH"
    echo "数据库: $DB_HOST:$DB_PORT/$DB_NAME"
    echo "用户: $DB_USER"
    echo "日志级别: $LOG_LEVEL"
    echo "监控: $ENABLE_MONITORING"
    echo "预测间隔: ${PREDICTION_INTERVAL_HOURS}小时"
    echo "预测跨度: ${PREDICTION_HORIZON_HOURS}小时"
    echo "质量阈值: $MIN_QUALITY_SCORE"
    echo "=========================================="
}

# =============================================================================
# 使用说明
# =============================================================================

usage() {
    cat << EOF
TFT预测系统环境配置

使用方法:
    source env_example.sh           # 加载默认配置
    source env_production.sh       # 加载生产环境配置
    source env_shadow.sh           # 加载Shadow环境配置

配置验证:
    validate_config                 # 验证配置完整性

配置展示:
    show_config                    # 显示当前配置

环境变量分类:
    - 基础配置: 部署环境、路径
    - 数据库配置: 各环境数据库连接
    - 通知配置: 邮件、Slack
    - 监控配置: 阈值、间隔
    - 业务配置: 预测参数、质量阈值
    - 安全配置: 用户、权限、网络
    - 备份配置: 路径、保留策略
    - 性能配置: 内存、并发

注意事项:
    1. 生产环境请使用安全密码
    2. 确保网络配置符合安全要求
    3. 定期轮换密钥和证书
    4. 监控日志文件大小和权限
EOF
}

# =============================================================================
# 自动执行
# =============================================================================

# 如果直接执行此脚本，显示使用说明
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    usage
    echo
    echo "当前环境配置:"
    show_config
    echo
    validate_config
fi

# 导出所有TFT相关的环境变量
export TFT_CONFIG_LOADED="true"
export TFT_CONFIG_VERSION="1.0.0"
export TFT_CONFIG_TIMESTAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

echo "TFT环境配置已加载 (环境: $DEPLOY_ENV)"