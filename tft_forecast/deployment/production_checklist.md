# TFT预测系统生产环境部署清单

## 🎯 部署概述

本文档提供TFT室内空气质量预测系统从开发环境迁移到生产环境的完整清单和指南。

---

## 📋 预部署检查清单

### 1. 系统环境验证 ✅

#### 硬件要求
- [ ] **CPU**: 最少4核，推荐8核以上
- [ ] **内存**: 最少16GB，推荐32GB以上
- [ ] **存储**: 最少100GB可用空间，推荐SSD
- [ ] **网络**: 稳定的内网连接，访问数据库

#### 软件环境
- [ ] **操作系统**: Ubuntu 20.04 LTS或以上
- [ ] **Python**: 3.8-3.11（推荐3.10）
- [ ] **数据库**: PostgreSQL 13+
- [ ] **Redis**: 6.0+（用于Airflow）
- [ ] **Docker**: 20.10+（可选）

#### 运行时环境
```bash
# 验证Python版本
python3 --version

# 验证包管理器
pip3 --version

# 验证数据库连接
psql -h <host> -p <port> -U <user> -d <database> -c "SELECT version();"

# 验证系统资源
free -h
df -h
lscpu
```

### 2. 代码和配置验证 ✅

#### 代码完整性
- [ ] 所有必要的Python模块已包含
- [ ] 模型文件完整且可加载
- [ ] 配置文件格式正确
- [ ] 日志配置适合生产环境
- [ ] 错误处理覆盖所有关键路径

#### 配置检查
```bash
# 检查项目结构
ls -la /path/to/tft_forecast/
├── checkpoints/          # 模型文件
├── config/              # 配置文件
├── data/                # 数据模块
├── prediction/          # 预测模块
├── monitoring/          # 监控模块
├── airflow_dags/        # 工作流
└── requirements.txt     # 依赖清单

# 验证配置文件
python3 -c "import json; print(json.load(open('config/prediction_pipeline_config.json')))"

# 检查模型文件
ls -lh checkpoints/
```

### 3. 依赖和包验证 ✅

#### 创建生产环境
```bash
# 创建虚拟环境
python3 -m venv /opt/tft_forecast_env
source /opt/tft_forecast_env/bin/activate

# 升级pip
pip install --upgrade pip

# 安装依赖
pip install -r requirements.txt

# 验证关键包
python3 -c "import torch; print(f'PyTorch: {torch.__version__}')"
python3 -c "import pytorch_forecasting; print('PyTorch Forecasting: OK')"
python3 -c "import psycopg2; print('PostgreSQL: OK')"
```

---

## 🚀 部署步骤

### Phase 1: 基础设施准备

#### 1.1 创建系统用户
```bash
# 创建专用用户
sudo useradd -m -s /bin/bash tftuser
sudo usermod -aG sudo tftuser

# 设置目录权限
sudo mkdir -p /opt/tft_forecast
sudo chown -R tftuser:tftuser /opt/tft_forecast
```

#### 1.2 部署应用代码
```bash
# 切换到应用用户
sudo su - tftuser

# 克隆代码（或复制）
cd /opt
git clone <repository> tft_forecast
# 或者: rsync -av /path/to/local/tft_forecast/ /opt/tft_forecast/

# 设置权限
chmod +x /opt/tft_forecast/scripts/*.py
```

#### 1.3 配置环境变量
```bash
# 创建环境配置文件
cat > /opt/tft_forecast/.env << EOF
# 数据库配置
DB_HOST=production-db-host
DB_PORT=5432
DB_NAME=tft_production
DB_USER=tft_user
DB_PASSWORD=secure_password_here

# 应用配置
TFT_ENV=production
LOG_LEVEL=INFO
MODEL_PATH=/opt/tft_forecast/checkpoints/best_model.ckpt

# 监控配置
ENABLE_MONITORING=true
ALERT_EMAIL=ops@yourcompany.com
EOF

# 设置安全权限
chmod 600 /opt/tft_forecast/.env
```

### Phase 2: 数据库配置

#### 2.1 生产数据库准备
```sql
-- 创建生产数据库
CREATE DATABASE tft_production;

-- 创建应用用户
CREATE USER tft_user WITH PASSWORD 'secure_password_here';

-- 授权
GRANT ALL PRIVILEGES ON DATABASE tft_production TO tft_user;
GRANT USAGE ON SCHEMA public TO tft_user;
GRANT CREATE ON SCHEMA public TO tft_user;
```

#### 2.2 数据迁移
```bash
# 导出开发环境数据（如需要）
pg_dump -h dev-host -U dev-user dev-database > tft_dev_backup.sql

# 导入到生产环境（仅结构）
psql -h prod-host -U tft_user tft_production < schema_only.sql

# 验证表结构
psql -h prod-host -U tft_user tft_production -c "\dt"
```

### Phase 3: 服务配置

#### 3.1 创建Systemd服务
```bash
# 预测服务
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

# 监控服务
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

# 启用服务
sudo systemctl daemon-reload
sudo systemctl enable tft-prediction.service
sudo systemctl enable tft-monitoring.service
```

#### 3.2 配置日志轮转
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

### Phase 4: Airflow集成

#### 4.1 安装Airflow
```bash
# 安装Airflow
pip install apache-airflow[postgres,redis]==2.8.0

# 初始化数据库
airflow db init

# 创建管理员用户
airflow users create \
    --username admin \
    --firstname TFT \
    --lastname Admin \
    --role Admin \
    --email admin@yourcompany.com
```

#### 4.2 配置Airflow
```bash
# 配置airflow.cfg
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

## 🔒 安全配置

### 1. 网络安全
```bash
# 配置防火墙
sudo ufw enable
sudo ufw allow ssh
sudo ufw allow from <internal_network> to any port 5432  # PostgreSQL
sudo ufw allow from <internal_network> to any port 8080  # Airflow
```

### 2. 文件权限
```bash
# 设置安全权限
chmod 600 /opt/tft_forecast/config/*.json
chmod 600 /opt/tft_forecast/.env
chmod 755 /opt/tft_forecast/scripts/
chown -R tftuser:tftuser /opt/tft_forecast/
```

### 3. 密钥管理
- [ ] 数据库密码使用强密码
- [ ] 配置文件中的敏感信息加密存储
- [ ] 定期轮换密钥和证书
- [ ] 使用secrets管理系统（如HashiCorp Vault）

---

## 📊 监控和警报

### 1. 系统监控
```bash
# 安装监控工具
sudo apt install htop iotop nethogs

# 配置Prometheus Node Exporter（可选）
wget https://github.com/prometheus/node_exporter/releases/download/v1.6.1/node_exporter-1.6.1.linux-amd64.tar.gz
tar xvfz node_exporter-1.6.1.linux-amd64.tar.gz
sudo cp node_exporter-1.6.1.linux-amd64/node_exporter /usr/local/bin/
```

### 2. 应用监控
- [ ] 配置日志聚合（ELK Stack或类似）
- [ ] 设置性能指标收集
- [ ] 配置警报规则
- [ ] 设置健康检查端点

### 3. 数据库监控
```sql
-- 创建监控视图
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

## 🧪 测试和验证

### 1. 功能测试
```bash
# 测试数据库连接
python3 -c "
from data.data_loader import IAQDataLoader
loader = IAQDataLoader()
print('数据库连接:', loader.test_connection())
"

# 测试模型加载
python3 -c "
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
print('模型加载成功')
"

# 测试端到端预测
python3 -c "
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
success = predictor.predict_and_save()
print('预测测试:', '成功' if success else '失败')
"
```

### 2. 性能测试
```bash
# 负载测试
for i in {1..10}; do
    echo "测试运行 $i"
    time python3 -m prediction.predictor
done

# 内存使用测试
while true; do
    ps aux | grep python | grep -v grep
    sleep 60
done
```

### 3. 故障恢复测试
- [ ] 数据库连接中断恢复
- [ ] 模型文件损坏恢复
- [ ] 服务异常退出重启
- [ ] 磁盘空间不足处理

---

## 🔄 运维程序

### 1. 每日检查
```bash
#!/bin/bash
# daily_check.sh

echo "=== TFT系统每日检查 ==="
echo "检查时间: $(date)"

# 检查服务状态
systemctl status tft-prediction.service
systemctl status tft-monitoring.service

# 检查日志
tail -n 50 /var/log/syslog | grep tft

# 检查磁盘空间
df -h | grep -E "/$|/opt"

# 检查预测数据
psql -h localhost -U tft_user tft_production -c "
SELECT 
    COUNT(*) as total_predictions,
    MAX(prediction_date) as latest_prediction
FROM iaq_predictions_v2 
WHERE prediction_date >= CURRENT_DATE - INTERVAL '1 day';
"
```

### 2. 备份策略
```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backup/tft_forecast"
DATE=$(date +%Y%m%d_%H%M%S)

# 备份模型文件
tar -czf "$BACKUP_DIR/models_$DATE.tar.gz" /opt/tft_forecast/checkpoints/

# 备份配置文件
tar -czf "$BACKUP_DIR/config_$DATE.tar.gz" /opt/tft_forecast/config/

# 备份数据库
pg_dump -h localhost -U tft_user tft_production | gzip > "$BACKUP_DIR/db_$DATE.sql.gz"

# 清理30天前的备份
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +30 -delete
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +30 -delete
```

### 3. 更新流程
```bash
#!/bin/bash
# update.sh

echo "开始更新TFT系统..."

# 停止服务
sudo systemctl stop tft-prediction.service
sudo systemctl stop tft-monitoring.service

# 备份当前版本
cp -r /opt/tft_forecast /opt/tft_forecast_backup_$(date +%Y%m%d)

# 更新代码
cd /opt/tft_forecast
git pull origin main

# 更新依赖
source /opt/tft_forecast_env/bin/activate
pip install -r requirements.txt

# 运行测试
python3 -m pytest tests/ --verbose

# 重启服务
sudo systemctl start tft-prediction.service
sudo systemctl start tft-monitoring.service

# 验证服务状态
sleep 10
systemctl status tft-prediction.service
systemctl status tft-monitoring.service

echo "更新完成"
```

---

## 📞 故障处理

### 常见问题和解决方案

#### 1. 预测服务无法启动
```bash
# 检查日志
journalctl -u tft-prediction.service -f

# 检查Python环境
source /opt/tft_forecast_env/bin/activate
python3 -c "import torch; print('PyTorch OK')"

# 检查模型文件
ls -la /opt/tft_forecast/checkpoints/
```

#### 2. 数据库连接失败
```bash
# 检查数据库服务
sudo systemctl status postgresql

# 测试连接
psql -h localhost -U tft_user tft_production -c "SELECT 1;"

# 检查网络
telnet localhost 5432
```

#### 3. 内存不足
```bash
# 检查内存使用
free -h
ps aux --sort=-%mem | head -20

# 调整服务配置
sudo systemctl edit tft-prediction.service
# 添加: Environment="PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128"
```

#### 4. 磁盘空间不足
```bash
# 清理日志
sudo journalctl --vacuum-time=7d

# 清理临时文件
find /tmp -name "*.tmp" -mtime +1 -delete

# 压缩旧日志
gzip /var/log/tft-forecast/*.log.1
```

---

## ✅ 部署验收标准

### 功能验收
- [ ] 系统能够成功加载模型
- [ ] 能够从数据库读取历史数据
- [ ] 能够生成预测结果并保存到数据库
- [ ] 预测质量检查通过
- [ ] 监控和警报系统正常工作
- [ ] Airflow DAG能够成功执行

### 性能验收
- [ ] 单次预测完成时间 < 5分钟
- [ ] 系统内存使用 < 80%
- [ ] CPU使用率平均 < 70%
- [ ] 数据库查询响应时间 < 2秒

### 可靠性验收
- [ ] 连续运行7天无异常退出
- [ ] 服务重启后自动恢复
- [ ] 数据库连接异常后能够重连
- [ ] 日志记录完整且可查询

### 安全验收
- [ ] 所有敏感配置文件权限正确
- [ ] 网络访问控制配置正确
- [ ] 用户权限最小化
- [ ] 日志不包含敏感信息

---

## 📚 运维文档

### 1. 联系信息
- **开发团队**: dev-team@yourcompany.com
- **运维团队**: ops-team@yourcompany.com
- **紧急联系**: +86-xxx-xxxx-xxxx

### 2. 相关链接
- **监控面板**: http://monitoring.internal/tft
- **日志系统**: http://logs.internal/tft
- **文档中心**: http://docs.internal/tft
- **源代码**: http://git.internal/tft

### 3. 变更记录
| 日期 | 版本 | 变更内容 | 负责人 |
|------|------|----------|--------|
| 2025-01-19 | 1.0.0 | 初始部署 | TFT Team |

---

**注意**: 本清单应根据实际生产环境进行调整和完善。在正式部署前，请务必在测试环境中验证所有步骤。