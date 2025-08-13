# IAQ wide table ETL module (Module D) usage guide

## overview

module D converts IAQ sensor data from long table format to wide table format, supporting data integration of 5 sensor types.

### supported sensor types

- **CO2**: carbon dioxide concentration (ppm)
- **Humidity**: humidity percentage (%)
- **Temperature1**: temperature sensor 1 (°C)
- **Temperature2**: temperature sensor 2 (°C)
- **Occupancy**: occupancy rate (%)

## architecture design

```
iaq_fact (long table)    etl_wide_v2.py          iaq_wide (wide table)
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│ ts              │      │                 │      │ ts              │
│ space           │ ───► │   PIVOT transform│ ───► │ space           │
│ metric          │      │   + UPSERT      │      │ co2             │
│ value           │      │                 │      │ humidity        │
└─────────────────┘      └─────────────────┘      │ temp1           │
                                                  │ temp2           │
                                                  │ occupancy       │
                                                  └─────────────────┘
```

## quick start

### method 1: use convenient script (recommended)

```bash
# incremental sync
./run_etl.sh --incremental

# full sync
./run_etl.sh --full

# view statistics
./run_etl.sh --stats

# view help
./run_etl.sh --help
```

### method 2: manual Docker commands

```bash
# 1. start basic services
docker-compose up -d db backend

# 2. start ETL service
docker-compose --profile etl up -d iaq-etl

# 3. execute ETL operation
docker-compose exec iaq-etl python app/etl_wide_v2.py --mode incremental

# 4. view statistics
docker-compose exec iaq-etl python app/etl_wide_v2.py --stats
```

### method 3: direct Python run

```bash
# in Backend directory
cd Backend/backend

# set environment variables
export POSTGRES_SERVER=localhost
export POSTGRES_DB=app
export POSTGRES_USER=postgres
export POSTGRES_PASSWORD=changethis

# run ETL
python app/etl_wide_v2.py --mode incremental
```

## ETL mode explanation

### incremental sync (Incremental)

- only process new data after last sync
- efficient, suitable for regular execution
- determine start point based on max timestamp in `iaq_wide` table

```bash
./run_etl.sh --incremental --batch-size 5000
```

### full sync (Full)

- clear wide table, reprocess all data
- suitable for initialization or data repair
- longer processing time

```bash
./run_etl.sh --full
```

## monitoring and statistics

### view wide table statistics

```bash
./run_etl.sh --stats
```

output example:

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

### view ETL logs

```bash
docker-compose logs iaq-etl
```

### real-time monitor ETL progress

```bash
docker-compose logs -f iaq-etl
```

## database table structure

### source table: iaq_fact (long table)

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

### target table: iaq_wide (wide table)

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

## advanced configuration

### batch size optimization

```bash
# small batch (suitable for low memory environments)
./run_etl.sh --incremental --batch-size 1000

# large batch (suitable for high performance environments)
./run_etl.sh --incremental --batch-size 50000
```

### environment variable configuration

```bash
# database connection
POSTGRES_SERVER=db
POSTGRES_PORT=5432
POSTGRES_DB=app
POSTGRES_USER=postgres
POSTGRES_PASSWORD=changethis

# ETL performance tuning
ETL_BATCH_SIZE=10000
ETL_LOG_LEVEL=INFO
```

## troubleshooting

### common issues

#### 1. "ETL file not found"

```bash
# ensure ETL service is started
docker-compose --profile etl up -d iaq-etl

# check if file exists
docker-compose exec iaq-etl ls -la app/
```

#### 2. "database connection failed"

```bash
# check database service status
docker-compose ps db

# check database health status
docker-compose exec db pg_isready -U postgres
```

#### 3. "Docker running slowly"

```bash
# clean Docker cache
docker system prune -f

# restart Docker Desktop
osascript -e 'quit app "Docker Desktop"'
sleep 5
open -a "Docker Desktop"
```

#### 4. "ETL processing timeout"

```bash
# reduce batch size
./run_etl.sh --incremental --batch-size 1000

# process data in batches
./run_etl.sh --incremental --batch-size 5000
```

### debug commands

```bash
# enter ETL container for debugging
docker-compose exec iaq-etl bash

# check Python environment
docker-compose exec iaq-etl python -c "import pandas, psycopg2; print('Dependencies OK')"

# manually test database connection
docker-compose exec iaq-etl python -c "
import psycopg2
conn = psycopg2.connect(
    host='db', port=5432, database='app',
    user='postgres', password='changethis'
)
print('Database connection OK')
conn.close()
"

# check table structure
docker-compose exec db psql -U postgres -d app -c "\d iaq_fact"
docker-compose exec db psql -U postgres -d app -c "\d iaq_wide"
```

## scheduled task setup

### use cron for scheduled execution

```bash
# edit crontab
crontab -e

# incremental sync every 15 minutes
*/15 * * * * cd /path/to/project && ./run_etl.sh --incremental >> /var/log/iaq_etl.log 2>&1

# full sync at 2 AM daily
0 2 * * * cd /path/to/project && ./run_etl.sh --full >> /var/log/iaq_etl_full.log 2>&1
```

### use systemd timer

```bash
# create service file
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

# create timer file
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

# enable and start timer
sudo systemctl enable iaq-etl.timer
sudo systemctl start iaq-etl.timer
```

## performance optimization tips

1. **batch size**: adjust based on available memory (1000-50000)
2. **incremental sync**: execute regularly, avoid data backlog
3. **index optimization**: ensure `iaq_fact(ts, space)` has index
4. **resource monitoring**: monitor CPU and memory usage
5. **log management**: regularly clean ETL log files

---

**module D is now fully configured and ready for use!**
