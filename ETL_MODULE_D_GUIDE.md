# 🔄 IAQ宽表ETL模块 (Module D) 使用指南

## 📋 概述

模块D负责将长表格式的IAQ传感器数据转换为宽表格式，支持5种传感器类型的数据整合。

### 支持的传感器类型
- **CO2**: 二氧化碳浓度 (ppm)
- **Humidity**: 湿度百分比 (%)
- **Temperature1**: 温度传感器1 (°C)
- **Temperature2**: 温度传感器2 (°C)
- **Occupancy**: 占用率 (%)

## 🏗️ 架构设计

```
iaq_fact (长表)          etl_wide_v2.py          iaq_wide (宽表)
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│ ts              │      │                 │      │ ts              │
│ space           │ ───► │   PIVOT转换     │ ───► │ space           │
│ metric          │      │   + UPSERT      │      │ co2             │
│ value           │      │                 │      │ humidity        │
└─────────────────┘      └─────────────────┘      │ temp1           │
                                                  │ temp2           │
                                                  │ occupancy       │
                                                  └─────────────────┘
```

## 🚀 快速启动

### 方法1: 使用便捷脚本 (推荐)

```bash
# 增量同步
./run_etl.sh --incremental

# 全量同步
./run_etl.sh --full

# 查看统计信息
./run_etl.sh --stats

# 查看帮助
./run_etl.sh --help
```

### 方法2: 手动Docker命令

```bash
# 1. 启动基础服务
docker-compose up -d db backend

# 2. 启动ETL服务
docker-compose --profile etl up -d iaq-etl

# 3. 执行ETL操作
docker-compose exec iaq-etl python app/etl_wide_v2.py --mode incremental

# 4. 查看统计信息
docker-compose exec iaq-etl python app/etl_wide_v2.py --stats
```

### 方法3: 直接Python运行

```bash
# 在Backend目录下
cd Backend/backend

# 设置环境变量
export POSTGRES_SERVER=localhost
export POSTGRES_DB=app
export POSTGRES_USER=postgres
export POSTGRES_PASSWORD=changethis

# 运行ETL
python app/etl_wide_v2.py --mode incremental
```

## 📊 ETL模式说明

### 增量同步 (Incremental)
- 只处理上次同步后的新数据
- 高效，适合定期执行
- 根据 `iaq_wide` 表的最大时间戳确定起始点

```bash
./run_etl.sh --incremental --batch-size 5000
```

### 全量同步 (Full)
- 清空宽表，重新处理所有数据
- 适合初始化或数据修复
- 处理时间较长

```bash
./run_etl.sh --full
```

## 📈 监控和统计

### 查看宽表统计信息
```bash
./run_etl.sh --stats
```

输出示例：
```json
{
  "total_rows": 15420,
  "time_range": {
    "min_ts": "2025-01-01T00:00:00+11:00",
    "max_ts": "2025-01-01T23:59:00+11:00"
  },
  "space_count": 45,
  "completeness": {
    "co2_rate": 89.5,
    "humidity_rate": 87.2,
    "temp1_rate": 76.8,
    "temp2_rate": 74.1,
    "occupancy_rate": 62.3
  }
}
```

### 查看ETL日志
```bash
docker-compose logs iaq-etl
```

### 实时监控ETL进度
```bash
docker-compose logs -f iaq-etl
```

## 🗃️ 数据库表结构

### 源表: iaq_fact (长表)
```sql
CREATE TABLE iaq_fact (
    id SERIAL PRIMARY KEY,
    ts VARCHAR NOT NULL,
    space VARCHAR(100) NOT NULL,
    metric VARCHAR(50) NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    building VARCHAR(50),
    level VARCHAR(50),
    kafka_offset INTEGER,
    created_at VARCHAR NOT NULL
);
```

### 目标表: iaq_wide (宽表)
```sql
CREATE TABLE iaq_wide (
    ts TIMESTAMPTZ NOT NULL,
    space TEXT NOT NULL,
    co2 NUMERIC,
    humidity NUMERIC,
    temp1 NUMERIC,
    temp2 NUMERIC,
    occupancy NUMERIC,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY(ts, space)
);
```

## ⚙️ 高级配置

### 批处理大小优化
```bash
# 小批量 (适合内存较小的环境)
./run_etl.sh --incremental --batch-size 1000

# 大批量 (适合高性能环境)
./run_etl.sh --incremental --batch-size 50000
```

### 环境变量配置
```bash
# 数据库连接
POSTGRES_SERVER=db
POSTGRES_PORT=5432
POSTGRES_DB=app
POSTGRES_USER=postgres
POSTGRES_PASSWORD=changethis

# ETL性能调优
ETL_BATCH_SIZE=10000
ETL_LOG_LEVEL=INFO
```

## 🔧 故障排除

### 常见问题

#### 1. "找不到ETL文件"
```bash
# 确保ETL服务已启动
docker-compose --profile etl up -d iaq-etl

# 检查文件是否存在
docker-compose exec iaq-etl ls -la app/
```

#### 2. "数据库连接失败"
```bash
# 检查数据库服务状态
docker-compose ps db

# 检查数据库健康状态
docker-compose exec db pg_isready -U postgres
```

#### 3. "Docker运行缓慢"
```bash
# 清理Docker缓存
docker system prune -f

# 重启Docker Desktop
osascript -e 'quit app "Docker Desktop"'
sleep 5
open -a "Docker Desktop"
```

#### 4. "ETL处理超时"
```bash
# 减小批处理大小
./run_etl.sh --incremental --batch-size 1000

# 分批处理数据
./run_etl.sh --incremental --batch-size 5000
```

### 调试命令

```bash
# 进入ETL容器调试
docker-compose exec iaq-etl bash

# 查看Python环境
docker-compose exec iaq-etl python -c "import pandas, psycopg2; print('Dependencies OK')"

# 手动测试数据库连接
docker-compose exec iaq-etl python -c "
import psycopg2
conn = psycopg2.connect(
    host='db', port=5432, database='app', 
    user='postgres', password='changethis'
)
print('Database connection OK')
conn.close()
"

# 检查表结构
docker-compose exec db psql -U postgres -d app -c "\d iaq_fact"
docker-compose exec db psql -U postgres -d app -c "\d iaq_wide"
```

## 📅 定时任务设置

### 使用cron定时执行

```bash
# 编辑crontab
crontab -e

# 每15分钟执行增量同步
*/15 * * * * cd /path/to/project && ./run_etl.sh --incremental >> /var/log/iaq_etl.log 2>&1

# 每天凌晨2点执行全量同步
0 2 * * * cd /path/to/project && ./run_etl.sh --full >> /var/log/iaq_etl_full.log 2>&1
```

### 使用systemd定时器

```bash
# 创建服务文件
sudo tee /etc/systemd/system/iaq-etl.service << EOF
[Unit]
Description=IAQ ETL Incremental Sync
After=docker.service

[Service]
Type=oneshot
WorkingDirectory=/path/to/project
ExecStart=/path/to/project/run_etl.sh --incremental
User=your-user

[Install]
WantedBy=multi-user.target
EOF

# 创建定时器文件
sudo tee /etc/systemd/system/iaq-etl.timer << EOF
[Unit]
Description=Run IAQ ETL every 15 minutes
Requires=iaq-etl.service

[Timer]
OnCalendar=*:0/15
Persistent=true

[Install]
WantedBy=timers.target
EOF

# 启用并启动定时器
sudo systemctl enable iaq-etl.timer
sudo systemctl start iaq-etl.timer
```

## 📊 性能优化建议

1. **批处理大小**: 根据可用内存调整 (1000-50000)
2. **增量同步**: 定期执行，避免数据积压
3. **索引优化**: 确保 `iaq_fact(ts, space)` 有索引
4. **资源监控**: 监控CPU和内存使用情况
5. **日志管理**: 定期清理ETL日志文件

---

🎯 **模块D现在已完全配置并可投入使用！**