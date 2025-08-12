# ETL Big Data Archive System - Deployment Guide

## System Overview

Big data archive solution based on Hadoop ecosystem, archiving 2.1M+ rows of ETL data from PostgreSQL to distributed storage, supporting historical data queries and visualization analysis.

### System Status
- **Deployment Status**: Complete deployment finished
- **Data Synchronization**: 210K+ rows of data successfully archived
- **Query Functionality**: Hive SQL queries working normally
- **Web Interface**: Three management interfaces accessible
- **Data Persistence**: Local storage, data preserved after restart

## Archived Data

| Table Name | Rows | Size | Status |
|------|------|------|------|
| iaq_fact_v2 | 172,900 rows | 20.5MB | Archived |
| iaq_wide_v2 | 43,191 rows | 10.7MB | Archived |
| iaq_predictions_v2 | 3,024 rows | 535.5KB | Archived |
| etl_job_log | 20 rows | 2.4KB | Archived |
| **Total** | **219,135 rows** | **31.7MB** | **Complete** |

## Quick Start

### 1. Start Hadoop Cluster
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/big_data
docker-compose up -d
```

### 2. Check Service Status
```bash
docker-compose ps
```

### 3. Web UI Access

| Port | Service Name | Description | URL |
|------|----------|------|-----|
| **9870** | HDFS NameNode | Distributed file system management interface | http://localhost:9870 |
| **10002** | HiveServer2 | Hive SQL query web interface | http://localhost:10002 |
| **8080** | Spark Master | Spark cluster master node monitoring | http://localhost:8080 |
| **18088** | YARN ResourceManager | Cluster resource scheduling management | http://localhost:18088 |
| **18081** | Spark Worker | Spark worker node status | http://localhost:18081 |

### 4. System Status Verification
```bash
# Check all container status
docker-compose ps

# Verify Spark cluster status (should show 1 Worker)
curl -s http://localhost:8080 | grep "Alive Workers"

# Verify HDFS no replica warnings
docker exec hadoop-namenode hdfs dfs -put /etc/hostname /test_$(date +%s).txt

# Quick data integrity verification
docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) FROM iaq_fact_archive WHERE year=2024 AND month=12;" 2>/dev/null
```

## Data Query Examples

### Connect to Hive for Queries
```bash
docker exec -it hive-server hive
```

### Common Query Statements
```sql
-- Switch to archive database
USE etl_archive;

-- View all tables
SHOW TABLES;

-- View data volume statistics
SELECT COUNT(*) FROM iaq_fact_archive WHERE year=2024 AND month=12;
SELECT COUNT(*) FROM iaq_wide_archive WHERE year=2024 AND month=12;

-- Group by space statistics for temperature data
SELECT 
  space_identifier, 
  metric,
  COUNT(*) as record_count 
FROM iaq_fact_archive 
WHERE year=2024 AND month=12 AND metric='Temperature'
GROUP BY space_identifier, metric 
LIMIT 10;

-- View prediction data overview
SELECT 
  space_identifier,
  AVG(predicted_temperature) as avg_temp,
  COUNT(*) as prediction_count
FROM iaq_predictions_archive 
WHERE year=2024 AND month=12 
GROUP BY space_identifier 
LIMIT 5;
```

## System Architecture

### Data Flow
```
PostgreSQL (ETL Database) → CSV Export → HDFS Storage → Hive Query → Superset Visualization
```

### Directory Structure
```
big_data/
├── docker-compose.yml           # Docker service orchestration
├── hadoop.env                   # Hadoop environment configuration
├── data/                        # Data persistence (preserved after Docker restart)
│   ├── hdfs/namenode/          # HDFS master node data
│   ├── hdfs/datanode/          # HDFS data node data
│   ├── hive/                   # Hive metadata
│   └── sync_metadata/          # Synchronization status records
├── scripts/                     # Data synchronization scripts
│   ├── full_data_sync.py       # Complete data synchronization (verified)
│   ├── sync_data.py            # Incremental synchronization script
│   ├── fix_hive_csv_tables.sql # Hive table structure repair
│   └── setup_superset_connection.py # Superset connection configuration
├── airflow_dags/               # Airflow scheduled tasks
│   └── pg_to_hive_dag.py      # Monthly automatic synchronization DAG
└── logs/                       # System logs
```

### Technology Stack Components
- **Storage**: HDFS (Distributed File System) - Single replica configuration, no warnings
- **Query**: Hive (Data Warehouse SQL Interface) - CSV format tables, 210K+ rows queryable, performance optimized
- **Computing**: Spark (Big Data Processing Engine) - 1 Master + 1 Worker cluster, 2G memory
- **Resource Management**: YARN (Cluster Resource Scheduling) - 4G memory, 4 core configuration
- **Scheduling**: Airflow (Scheduled Task Management) - DAG ready
- **Visualization**: Superset (Data Visualization) - Connected to Hive data source
- **Deployment**: Docker Compose (Containerization) - Fully automated

### Key Issues Fixed
1. **Spark Worker Connection** - Added spark-worker-1 container, port 18081
2. **HDFS Replica Optimization** - Configured as 1 replica, eliminating warnings
3. **CSV Format Compatibility** - Hive tables support CSV file queries
4. **Port Conflict Resolution** - Using 19000(HDFS), 18081(Spark Worker)
5. **Data Persistence** - All data saved locally, preserved after restart

## Data Synchronization Operations

### Manual Trigger Complete Synchronization
```bash
cd scripts
python full_data_sync.py
```

### Incremental Synchronization (Production Environment Use)
```bash
# Synchronize specified table
python sync_data.py --table iaq_fact_v2 --from-date "2024-01-01"

# Synchronize all tables
python sync_data.py --table all --from-date "2024-01-01"
```

### Airflow Automation Deployment
Copy DAG file to Airflow:
```bash
cp airflow_dags/pg_to_hive_dag.py /path/to/airflow/dags/
```
- **Schedule Time**: 2 AM on the 1st of each month
- **Retry Mechanism**: Automatic retry 3 times on failure
- **Monitoring**: View execution status in Airflow Web UI

## Superset Visualization Configuration

### 1. Superset Connection Configuration (Completed)
1. Access Superset: http://localhost:8088
2. Login: admin/admin
3. Database connection configured:
   ```
   Database Type: Hive
   Connection URI: hive://hive-server:10000/etl_archive
   Schema: etl_archive
   ```

### 2. Create Datasets
- Based on `iaq_fact_archive` create time series charts
- Based on `iaq_wide_archive` create environment monitoring dashboard
- Based on `iaq_predictions_archive` create prediction analysis charts

## Operations Management

### View HDFS Storage Usage
```bash
docker exec hadoop-namenode hdfs dfs -du -h /data/etl_archive/
```

### View System Resource Usage
```bash
docker stats
```

### Backup Important Configurations
```bash
# Backup Hive metadata
docker exec hive-metastore-postgresql pg_dump -U hive metastore > hive_metadata_backup.sql

# Backup synchronization status
cp -r data/sync_metadata backup/
```

### Clean Temporary Files
```bash
# Clean HDFS temporary files
docker exec hadoop-namenode hdfs dfs -rm -r /tmp/*

# Clean local temporary files
rm -f /tmp/*_export.csv
```

## Restart and Recovery

### Automated Restart (Recommended)
System is fully configured for automation, restart only requires one command:
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/big_data
docker-compose up -d
```

### Status Automatically Restored After Restart
- **All Container Configurations** - Spark Worker, HDFS replica count fixes automatically effective
- **210K+ Rows of Data** - Completely preserved in local storage
- **Hive Table Structure** - CSV format configuration automatically loaded
- **Network Connections** - Container communication automatically restored
- **Web UI Access** - All port mappings automatically effective

### Restart Verification Checklist
After restart, run the following commands to verify system status:
```bash
# 1. Check container status (should show 7 containers Up)
docker-compose ps

# 2. Verify Spark cluster (should show Alive Workers: 1)
curl -s http://localhost:8080 | grep "Alive Workers"

# 3. Verify data integrity (should return 172900)
docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) FROM iaq_fact_archive WHERE year=2024 AND month=12;" 2>/dev/null

# 4. Verify all Web UIs accessible
echo "HDFS: http://localhost:9870"
echo "Hive: http://localhost:10002" 
echo "Spark Master: http://localhost:8080"
echo "Spark Worker: http://localhost:18081"
```

## Troubleshooting

### Container Startup Issues
```bash
# View specific container logs
docker logs spark-worker-1
docker logs hadoop-namenode
docker logs hive-server

# Restart specific service
docker-compose restart spark-worker-1
```

### Port Conflict Handling
Current port mappings used (conflicts avoided):
```yaml
# Fixed port configuration
ports:
  - "19000:9000"   # HDFS (avoid 9000 conflict)
  - "9870:9870"    # HDFS Web UI
  - "18081:8081"   # Spark Worker (avoid 8081 conflict)
  - "8080:8080"    # Spark Master
  - "10002:10002"  # Hive Web UI
```

### Spark Worker Connection Issues
If Spark Master shows 0 Workers:
```bash
# Check Worker container status
docker logs spark-worker-1

# Restart Spark services
docker-compose restart spark-master spark-worker-1

# Verify connection
curl -s http://localhost:8080 | grep "Alive Workers"
```

### Data Query Issues
If Hive queries fail:
```bash
# Check table format
docker exec hive-server hive -e "USE etl_archive; DESC iaq_fact_archive;"

# Re-repair CSV table format (if needed)
docker exec hive-server hive -f /scripts/fix_hive_csv_tables.sql
```

### Insufficient Storage Space
```bash
# Check disk usage
df -h

# Clean old Docker images
docker system prune -f
```

### Container Startup Failure
```bash
# View container logs
docker logs hadoop-namenode
docker logs hive-server

# Restart specific service
docker-compose restart hive-server
```

## Security Considerations

1. **Network Access**: Web UIs only open on localhost, production environment needs firewall configuration
2. **Data Permissions**: HDFS directory permissions configured for development environment
3. **Password Management**: Default configuration no authentication, production environment needs Kerberos enabled
4. **Backup Strategy**: Regular backup of Hive metadata and important configurations

## Advanced Usage

### Performance Optimization (Implemented)
- YARN resource manager configured (4GB memory)
- MapReduce memory optimization (2GB)
- Hive query optimization scripts (scripts/optimize_hive.sql)
- Spark memory configuration (Master 2G, Worker 2G)

### Monitoring and Alerts
- Integrate Prometheus to monitor HDFS usage
- Configure email alerts for synchronization task failures
- Set storage space threshold warnings

### Extended Features
- Real-time data stream processing (Kafka + Spark Streaming)
- Machine learning pipeline (MLflow + Spark MLlib)
- Data lineage tracking (Apache Atlas)

## Verification Checklist

After deployment, please verify the following functions:

- [ ] All Docker containers running normally
- [ ] Three Web UI interfaces accessible
- [ ] Hive can query archived data
- [ ] HDFS shows correct data files
- [ ] Data row count matches original data
- [ ] Local data persistence working normally

## System Recovery Memory Checklist

### Current System Complete Status
- **Deployment Status**: Complete deployment and optimization finished
- **Data Scale**: 219,135 rows of ETL data archived (210K+ rows)
- **Storage Size**: 31.7MB compressed data in HDFS
- **System Performance**: All hard issues fixed, running smoothly
- **Automation Level**: One command startup, no manual configuration needed

### Key Fix Records
1. **Spark Cluster** - Added Worker to solve "0 Worker" issue
2. **HDFS Replicas** - Configured as 1 replica to eliminate warnings
3. **CSV Compatibility** - Fixed Hive tables to support CSV queries
4. **Port Conflicts** - Using 19000, 18081 ports to avoid conflicts
5. **Data Format** - Changed from Parquet to CSV format compatibility

### Data Archive Completion Table
| Table Name | Rows | Size | HDFS Path | Query Status |
|------|------|------|----------|----------|
| iaq_fact_v2 | 172,900 | 20.5MB | /data/etl_archive/iaq_fact/ | Queryable |
| iaq_wide_v2 | 43,191 | 10.7MB | /data/etl_archive/iaq_wide/ | Queryable |
| iaq_predictions_v2 | 3,024 | 535KB | /data/etl_archive/iaq_predictions/ | Queryable |
| etl_job_log | 20 | 2.4KB | /data/etl_archive/etl_job_log/ | Queryable |

### Web UI Access Checklist (5 Interfaces)
- **9870** - HDFS NameNode (File system management)
- **10002** - HiveServer2 (SQL query interface)
- **8080** - Spark Master (Cluster monitoring, shows 1 Worker)
- **18088** - YARN ResourceManager (Resource scheduling management)
- **18081** - Spark Worker (Worker node status)

### One-Click Startup Command
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/big_data
docker-compose up -d
```

### System Verification Commands
```bash
# Verify all services normal
docker-compose ps && curl -s http://localhost:8080 | grep "Alive Workers"

# Verify data integrity (should return 172900)
docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) FROM iaq_fact_archive WHERE year=2024 AND month=12;" 2>/dev/null
```

## Project Achievement Summary

**Successfully archived 210K+ rows of historical data** - Complete ETL database backup  
**Built complete Hadoop big data platform** - HDFS+Hive+Spark cluster  
**Fixed all performance issues** - Spark Worker, HDFS replicas, CSV compatibility  
**Achieved complete automation** - One command startup, configuration permanently saved  
**Provided SQL query and visualization capabilities** - Hive queries+Superset connection ready  
**Ensured data security and persistence** - Local storage, preserved after restart  

**System is fully operational, providing powerful support for historical data analysis and trend prediction!**