#!/bin/bash

# TFT Prediction System Deployment Environment Configuration Example
# Copy this file to env_production.sh or env_shadow.sh and fill in actual values

# =============================================================================
# Basic Configuration
# =============================================================================

# Deployment environment identifier (production, staging, shadow, development)
export DEPLOY_ENV="shadow"

# Project path configuration
export TFT_PROJECT_PATH="/opt/tft_forecast"
export SHADOW_DEPLOY_PATH="/opt/shadow_deployments"

# =============================================================================  
# Database Configuration
# =============================================================================

# Production database
export PROD_DB_HOST="production-db.internal.com"
export PROD_DB_PORT="5432"
export PROD_DB_NAME="tft_production"
export PROD_DB_USER="tft_user"
export PROD_DB_PASSWORD="your_secure_production_password"

# Shadow/test environment database
export SHADOW_DB_HOST="shadow-db.internal.com"
export SHADOW_DB_PORT="5432" 
export SHADOW_DB_NAME="tft_shadow"
export SHADOW_DB_USER="tft_shadow_user"
export SHADOW_DB_PASSWORD="your_shadow_password"

# Development environment database
export DEV_DB_HOST="localhost"
export DEV_DB_PORT="5433"
export DEV_DB_NAME="app"
export DEV_DB_USER="postgres"
export DEV_DB_PASSWORD="changethis"

# =============================================================================
# Airflow Configuration
# =============================================================================

# Airflow database
export AIRFLOW_DB_HOST="airflow-db.internal.com"
export AIRFLOW_DB_PORT="5432"
export AIRFLOW_DB_NAME="airflow"
export AIRFLOW_DB_USER="airflow_user"
export AIRFLOW_DB_PASSWORD="airflow_password"

# Airflow Web server
export AIRFLOW_WEBSERVER_HOST="airflow.internal.com"
export AIRFLOW_WEBSERVER_PORT="8080"

# =============================================================================
# Email and Notification Configuration
# =============================================================================

# SMTP configuration
export SMTP_HOST="smtp.company.com"
export SMTP_PORT="587"
export SMTP_USER="tft-alerts@company.com"
export SMTP_PASSWORD="smtp_password"
export SMTP_FROM="tft-system@company.com"

# Notification email list
export ALERT_EMAILS="ops@company.com,dev-team@company.com"
export MAINTENANCE_EMAILS="ops@company.com"
export CRITICAL_ALERTS_EMAIL="oncall@company.com"

# Slack configuration (optional)
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
export SLACK_CHANNEL="#tft-alerts"

# =============================================================================
# Monitoring and Logging Configuration
# =============================================================================

# Logging configuration
export LOG_LEVEL="INFO"
export LOG_PATH="/var/log/tft-forecast"
export LOG_RETENTION_DAYS="30"

# Monitoring configuration
export ENABLE_MONITORING="true"
export MONITORING_INTERVAL_MINUTES="5"
export HEALTH_CHECK_TIMEOUT="60"

# Performance thresholds
export CPU_WARNING_THRESHOLD="70"
export CPU_CRITICAL_THRESHOLD="85"
export MEMORY_WARNING_THRESHOLD="75"
export MEMORY_CRITICAL_THRESHOLD="90"
export DISK_WARNING_THRESHOLD="80"
export DISK_CRITICAL_THRESHOLD="95"

# =============================================================================
# Business Configuration
# =============================================================================

# Prediction configuration
export PREDICTION_INTERVAL_HOURS="2"
export PREDICTION_HORIZON_HOURS="168"  # 7 days
export MIN_QUALITY_SCORE="70.0"

# Data quality thresholds
export CO2_MIN="300"
export CO2_MAX="2000"
export TEMPERATURE_MIN="15"
export TEMPERATURE_MAX="35"
export HUMIDITY_MIN="20"
export HUMIDITY_MAX="80"
export OCCUPANCY_MIN="0"
export OCCUPANCY_MAX="10"

# =============================================================================
# Security Configuration
# =============================================================================

# System user
export TFT_USER="tftuser"
export TFT_GROUP="tftuser"

# File permissions
export CONFIG_FILE_PERMISSION="600"
export LOG_FILE_PERMISSION="644"
export SCRIPT_PERMISSION="755"

# Network configuration
export ALLOWED_NETWORKS="10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
export DB_CONNECTION_TIMEOUT="30"
export MAX_DB_CONNECTIONS="20"

# =============================================================================
# Backup Configuration
# =============================================================================

# Backup path
export BACKUP_PATH="/backup/tft-forecast"
export BACKUP_RETENTION_DAYS="30"
export MODEL_BACKUP_RETENTION_COUNT="10"

# S3 backup configuration (optional)
export AWS_S3_BUCKET="tft-backups"
export AWS_S3_REGION="ap-southeast-2"
export AWS_ACCESS_KEY_ID="your_aws_access_key"
export AWS_SECRET_ACCESS_KEY="your_aws_secret_key"

# =============================================================================
# Performance and Resource Configuration
# =============================================================================

# Python configuration
export PYTHONPATH="$TFT_PROJECT_PATH:$PYTHONPATH"
export PYTORCH_CUDA_ALLOC_CONF="max_split_size_mb:128"
export OMP_NUM_THREADS="4"

# Memory configuration
export PREDICTION_BATCH_SIZE="64"
export MAX_MEMORY_USAGE_MB="8192"

# Concurrency configuration
export MAX_CONCURRENT_PREDICTIONS="2"
export WORKER_PROCESSES="4"

# =============================================================================
# Development and Debug Configuration
# =============================================================================

# Debug mode
export DEBUG="false"
export VERBOSE_LOGGING="false"
export ENABLE_PROFILING="false"

# Test configuration
export RUN_TESTS_ON_DEPLOY="true"
export TEST_TIMEOUT="300"
export SKIP_MODEL_TESTS="false"

# =============================================================================
# Environment Specific Overrides
# =============================================================================

# Set specific values based on deployment environment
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
# Validation Functions
# =============================================================================

validate_config() {
    echo "Validating environment configuration..."
    
    # Required variables check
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
        echo "Error: The following required environment variables are not set:"
        printf '  %s\n' "${missing_vars[@]}"
        return 1
    fi
    
    echo "Environment configuration validation passed"
    return 0
}

# =============================================================================
# Configuration Display Functions
# =============================================================================

show_config() {
    echo "=========================================="
    echo "TFT Prediction System Deployment Configuration"
    echo "=========================================="
    echo "Deployment Environment: $DEPLOY_ENV"
    echo "Project Path: $TFT_PROJECT_PATH"
    echo "Database: $DB_HOST:$DB_PORT/$DB_NAME"
    echo "User: $DB_USER"
    echo "Log Level: $LOG_LEVEL"
    echo "Monitoring: $ENABLE_MONITORING"
    echo "Prediction Interval: ${PREDICTION_INTERVAL_HOURS} hours"
    echo "Prediction Horizon: ${PREDICTION_HORIZON_HOURS} hours"
    echo "Quality Threshold: $MIN_QUALITY_SCORE"
    echo "=========================================="
}

# =============================================================================
# Usage Instructions
# =============================================================================

usage() {
    cat << EOF
TFT Prediction System Environment Configuration

Usage:
    source env_example.sh           # Load default configuration
    source env_production.sh       # Load production environment configuration
    source env_shadow.sh           # Load Shadow environment configuration

Configuration Validation:
    validate_config                 # Validate configuration completeness

Configuration Display:
    show_config                    # Show current configuration

Environment Variable Categories:
    - Basic Configuration: deployment environment, paths
    - Database Configuration: database connections for each environment
    - Notification Configuration: email, Slack
    - Monitoring Configuration: thresholds, intervals
    - Business Configuration: prediction parameters, quality thresholds
    - Security Configuration: users, permissions, network
    - Backup Configuration: paths, retention policies
    - Performance Configuration: memory, concurrency

Notes:
    1. Use secure passwords for production environment
    2. Ensure network configuration meets security requirements
    3. Regularly rotate keys and certificates
    4. Monitor log file size and permissions
EOF
}

# =============================================================================
# Auto Execution
# =============================================================================

# If this script is executed directly, show usage instructions
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    usage
    echo
    echo "Current environment configuration:"
    show_config
    echo
    validate_config
fi

# Export all TFT related environment variables
export TFT_CONFIG_LOADED="true"
export TFT_CONFIG_VERSION="1.0.0"
export TFT_CONFIG_TIMESTAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

echo "TFT environment configuration loaded (Environment: $DEPLOY_ENV)"