# TFT Prediction System Production Environment Deployment Checklist

## Deployment Overview

This document provides a deployment checklist and guide for migrating the TFT Indoor Air Quality Prediction System from development to production environment.

---

## Pre-deployment Checklist

### 1. System Environment Verification

#### Hardware Requirements
- **CPU**: Minimum 4 cores, recommended 8+ cores
- **Memory**: Minimum 16GB, recommended 32GB+
- **Storage**: Minimum 100GB available space, recommended SSD
- **Network**: Stable internal network connection, database access

#### Software Environment
- **Operating System**: Ubuntu 20.04 LTS or above
- **Python**: 3.8-3.11 (recommended 3.10)
- **Database**: PostgreSQL 13+
- **Redis**: 6.0+ (for Airflow)
- **Docker**: 20.10+ (optional)

#### Runtime Environment
```bash
# Verify Python version
python3 --version

# Verify package manager
pip3 --version

# Verify database connection
psql -h <host> -p <port> -U <user> -d <database> -c "SELECT version();"

# Verify system resources
free -h
df -h
lscpu
```

### 2. Code and Configuration Verification

#### Code Integrity
- All necessary Python modules included
- Model files complete and loadable
- Configuration file format correct
- Log configuration suitable for production
- Error handling covers all critical paths

#### Configuration Check
```bash
# Check project structure
ls -la /path/to/tft_forecast/
├── checkpoints/          # Model files
├── config/              # Configuration files
├── data/                # Data modules
├── prediction/          # Prediction modules
├── monitoring/          # Monitoring modules
├── airflow_dags/        # Workflows
└── requirements.txt     # Dependency list

# Verify configuration file
python3 -c "import json; print(json.load(open('config/prediction_pipeline_config.json')))"

# Check model files
ls -lh checkpoints/
```

### 3. Dependency and Package Verification

#### Create Production Environment
```bash
# Create virtual environment
python3 -m venv /opt/tft_forecast_env
source /opt/tft_forecast_env/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Verify key packages
python3 -c "import torch; print(f'PyTorch: {torch.__version__}')"
python3 -c "import pytorch_forecasting; print('PyTorch Forecasting: OK')"
python3 -c "import psycopg2; print('PostgreSQL: OK')"
```

---

## Deployment Steps

### Phase 1: Infrastructure Preparation

#### 1.1 Create System User
```bash
# Create dedicated user
sudo useradd -m -s /bin/bash tftuser
sudo usermod -aG sudo tftuser

# Set directory permissions
sudo mkdir -p /opt/tft_forecast
sudo chown -R tftuser:tftuser /opt/tft_forecast
```

#### 1.2 Deploy Application Code
```bash
# Switch to application user
sudo su - tftuser

# Clone code (or copy)
cd /opt
git clone <repository> tft_forecast
# Or: rsync -av /path/to/local/tft_forecast/ /opt/tft_forecast/

# Set permissions
chmod +x /opt/tft_forecast/scripts/*.py
```

#### 1.3 Configure Environment Variables
```bash
# Create environment configuration file
cat > /opt/tft_forecast/.env << EOF
# Database configuration
DB_HOST=production-db-host
DB_PORT=5432
DB_NAME=tft_production
DB_USER=tft_user
DB_PASSWORD=secure_password_here

# Application configuration
TFT_ENV=production
LOG_LEVEL=INFO
MODEL_PATH=/opt/tft_forecast/checkpoints/best_model.ckpt

# Monitoring configuration
ENABLE_MONITORING=true
ALERT_EMAIL=ops@yourcompany.com
EOF

# Set security permissions
chmod 600 /opt/tft_forecast/.env
```

### Phase 2: Database Configuration

#### 2.1 Production Database Preparation
```sql
-- Create production database
CREATE DATABASE tft_production;

-- Create application user
CREATE USER tft_user WITH PASSWORD 'secure_password_here';

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE tft_production TO tft_user;
GRANT USAGE ON SCHEMA public TO tft_user;
GRANT CREATE ON SCHEMA public TO tft_user;
```

#### 2.2 Data Migration
```bash
# Export development environment data (if needed)
pg_dump -h dev-host -U dev-user dev-database > tft_dev_backup.sql

# Import to production environment (structure only)
psql -h prod-host -U tft_user tft_production < schema_only.sql

# Verify table structure
psql -h prod-host -U tft_user tft_production -c "\dt"
```

### Phase 3: Service Configuration

#### 3.1 Create Systemd Services
```bash
# Prediction service
sudo tee /etc/systemd/system/tft-prediction.service << EOF
[Unit]
Description=TFT Prediction Service
After=network.target postgresql.service

[Service]
Type=simple
User=tftuser
Group=tftuser
WorkingDirectory=/opt/tft_forecast
Environment=PATH=/opt/tft_forecast_env/bin
ExecStart=/opt/tft_forecast_env/bin/python -m prediction.predictor
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Monitoring service
sudo tee /etc/systemd/system/tft-monitoring.service << EOF
[Unit]
Description=TFT Monitoring Service
After=network.target postgresql.service

[Service]
Type=simple
User=tftuser
Group=tftuser
WorkingDirectory=/opt/tft_forecast
Environment=PATH=/opt/tft_forecast_env/bin
ExecStart=/opt/tft_forecast_env/bin/python -m monitoring.system_monitor
Restart=always
RestartSec=30
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Enable services
sudo systemctl daemon-reload
sudo systemctl enable tft-prediction.service
sudo systemctl enable tft-monitoring.service
```

#### 3.2 Configure Log Rotation
```bash
sudo tee /etc/logrotate.d/tft-forecast << EOF
/var/log/tft-forecast/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 tftuser tftuser
    postrotate
        systemctl reload tft-prediction.service
        systemctl reload tft-monitoring.service
    endscript
}
EOF
```

### Phase 4: Airflow Integration

#### 4.1 Install Airflow
```bash
# Install Airflow
pip install apache-airflow[postgres,redis]==2.8.0

# Initialize database
airflow db init

# Create admin user
airflow users create \
    --username admin \
    --firstname TFT \
    --lastname Admin \
    --role Admin \
    --email admin@yourcompany.com
```

#### 4.2 Configure Airflow
```bash
# Configure airflow.cfg
cat >> $AIRFLOW_HOME/airflow.cfg << EOF
[core]
dags_folder = /opt/tft_forecast/airflow_dags
plugins_folder = /opt/tft_forecast/airflow_plugins
base_log_folder = /var/log/airflow
remote_logging = False
executor = LocalExecutor

[database]
sql_alchemy_conn = postgresql+psycopg2://airflow_user:airflow_password@localhost/airflow

[webserver]
base_url = http://localhost:8080
web_server_port = 8080

[smtp]
smtp_host = smtp.yourcompany.com
smtp_starttls = True
smtp_ssl = False
smtp_user = airflow@yourcompany.com
smtp_password = smtp_password
smtp_port = 587
smtp_mail_from = airflow@yourcompany.com
EOF
```

---

## Security Configuration

### 1. Network Security
```bash
# Configure firewall
sudo ufw enable
sudo ufw allow ssh
sudo ufw allow from <internal_network> to any port 5432  # PostgreSQL
sudo ufw allow from <internal_network> to any port 8080  # Airflow
```

### 2. File Permissions
```bash
# Set security permissions
chmod 600 /opt/tft_forecast/config/*.json
chmod 600 /opt/tft_forecast/.env
chmod 755 /opt/tft_forecast/scripts/
chown -R tftuser:tftuser /opt/tft_forecast/
```

### 3. Key Management
- Use strong passwords for database
- Encrypt sensitive information in configuration files
- Regularly rotate keys and certificates
- Use secrets management system (e.g., HashiCorp Vault)

---

## Monitoring and Alerts

### 1. System Monitoring
```bash
# Install monitoring tools
sudo apt install htop iotop nethogs

# Configure Prometheus Node Exporter (optional)
wget https://github.com/prometheus/node_exporter/releases/download/v1.6.1/node_exporter-1.6.1.linux-amd64.tar.gz
tar xvfz node_exporter-1.6.1.linux-amd64.tar.gz
sudo cp node_exporter-1.6.1.linux-amd64/node_exporter /usr/local/bin/
```

### 2. Application Monitoring
- Configure log aggregation (ELK Stack or similar)
- Set up performance metrics collection
- Configure alert rules
- Set up health check endpoints

### 3. Database Monitoring
```sql
-- Create monitoring view
CREATE VIEW prediction_stats AS
SELECT 
    DATE(prediction_date) as date,
    COUNT(*) as total_predictions,
    AVG(CASE WHEN co2 BETWEEN 300 AND 1500 THEN 1 ELSE 0 END) as quality_ratio
FROM iaq_predictions_v2
WHERE prediction_date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY DATE(prediction_date);
```

---

## Testing and Validation

### 1. Functional Testing
```bash
# Test database connection
python3 -c "
from data.data_loader import IAQDataLoader
loader = IAQDataLoader()
print('Database connection:', loader.test_connection())
"

# Test model loading
python3 -c "
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
print('Model loaded successfully')
"

# Test end-to-end prediction
python3 -c "
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
success = predictor.predict_and_save()
print('Prediction test:', 'Success' if success else 'Failed')
"
```

### 2. Performance Testing
```bash
# Load testing
for i in {1..10}; do
    echo "Test run $i"
    time python3 -m prediction.predictor
done

# Memory usage testing
while true; do
    ps aux | grep python | grep -v grep
    sleep 60
done
```

### 3. Fault Recovery Testing
- Database connection interruption recovery
- Model file corruption recovery
- Service abnormal exit restart
- Insufficient disk space handling

---

## Operations Procedures

### 1. Daily Checks
```bash
#!/bin/bash
# daily_check.sh

echo "=== TFT System Daily Check ==="
echo "Check time: $(date)"

# Check service status
systemctl status tft-prediction.service
systemctl status tft-monitoring.service

# Check logs
tail -n 50 /var/log/syslog | grep tft

# Check disk space
df -h | grep -E "/$|/opt"

# Check prediction data
psql -h localhost -U tft_user tft_production -c "
SELECT 
    COUNT(*) as total_predictions,
    MAX(prediction_date) as latest_prediction
FROM iaq_predictions_v2 
WHERE prediction_date >= CURRENT_DATE - INTERVAL '1 day';
"
```

### 2. Backup Strategy
```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backup/tft_forecast"
DATE=$(date +%Y%m%d_%H%M%S)

# Backup model files
tar -czf "$BACKUP_DIR/models_$DATE.tar.gz" /opt/tft_forecast/checkpoints/

# Backup configuration files
tar -czf "$BACKUP_DIR/config_$DATE.tar.gz" /opt/tft_forecast/config/

# Backup database
pg_dump -h localhost -U tft_user tft_production | gzip > "$BACKUP_DIR/db_$DATE.sql.gz"

# Clean backups older than 30 days
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +30 -delete
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +30 -delete
```

### 3. Update Process
```bash
#!/bin/bash
# update.sh

echo "Starting TFT system update..."

# Stop services
sudo systemctl stop tft-prediction.service
sudo systemctl stop tft-monitoring.service

# Backup current version
cp -r /opt/tft_forecast /opt/tft_forecast_backup_$(date +%Y%m%d)

# Update code
cd /opt/tft_forecast
git pull origin main

# Update dependencies
source /opt/tft_forecast_env/bin/activate
pip install -r requirements.txt

# Run tests
python3 -m pytest tests/ --verbose

# Restart services
sudo systemctl start tft-prediction.service
sudo systemctl start tft-monitoring.service

# Verify service status
sleep 10
systemctl status tft-prediction.service
systemctl status tft-monitoring.service

echo "Update completed"
```

---

## Troubleshooting

### Common Issues and Solutions

#### 1. Prediction Service Cannot Start
```bash
# Check logs
journalctl -u tft-prediction.service -f

# Check Python environment
source /opt/tft_forecast_env/bin/activate
python3 -c "import torch; print('PyTorch OK')"

# Check model files
ls -la /opt/tft_forecast/checkpoints/
```

#### 2. Database Connection Failure
```bash
# Check database service
sudo systemctl status postgresql

# Test connection
psql -h localhost -U tft_user tft_production -c "SELECT 1;"

# Check network
telnet localhost 5432
```

#### 3. Insufficient Memory
```bash
# Check memory usage
free -h
ps aux --sort=-%mem | head -20

# Adjust service configuration
sudo systemctl edit tft-prediction.service
# Add: Environment="PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128"
```

#### 4. Insufficient Disk Space
```bash
# Clean logs
sudo journalctl --vacuum-time=7d

# Clean temporary files
find /tmp -name "*.tmp" -mtime +1 -delete

# Compress old logs
gzip /var/log/tft-forecast/*.log.1
```

---

## Deployment Acceptance Criteria

### Functional Acceptance
- System can successfully load models
- Can read historical data from database
- Can generate prediction results and save to database
- Prediction quality check passes
- Monitoring and alert system works normally
- Airflow DAG can execute successfully

### Performance Acceptance
- Single prediction completion time < 5 minutes
- System memory usage < 80%
- Average CPU usage < 70%
- Database query response time < 2 seconds

### Reliability Acceptance
- Continuous operation for 7 days without abnormal exit
- Automatic recovery after service restart
- Can reconnect after database connection exception
- Log records complete and queryable

### Security Acceptance
- All sensitive configuration file permissions correct
- Network access control configured correctly
- User permissions minimized
- Logs do not contain sensitive information

--- 