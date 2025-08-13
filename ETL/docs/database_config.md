# ETL Database Configuration

## PostgreSQL Configuration

### Connection Details

- Host: localhost
- Port: 5433
- Database: app
- Username: postgres
- Password: changethis
- Container: etl_db_1

### Connection String

```
postgresql://postgres:changethis@localhost:5433/app
```

### Docker Container

- Image: postgres:13-alpine
- Health Check: pg_isready -U postgres -d app
- Volume: postgres_data_etl

## Kafka Configuration

### Connection Details

- Bootstrap Server: localhost:9092
- Topic: iaq_stream_v2
- Consumer Group: etl_consumer_group_v2
- Container: etl_kafka_1

### Kafka UI

- URL: http://localhost:8082
- Container: etl_kafka-ui_1

### Zookeeper

- Port: 2181
- Container: etl_zookeeper_1

## Service Commands

### Start ETL Services

```bash
cd /path/to/ETL
docker-compose -f docker-compose-etl.yml up -d
```

### Check Service Status

```bash
docker-compose -f docker-compose-etl.yml ps
```

### Stop Services

```bash
docker-compose -f docker-compose-etl.yml down
```

### View Database Logs

```bash
docker logs etl_db_1
```

### Connect to Database

```bash
# Using docker exec
docker exec -it etl_db_1 psql -U postgres -d app

# Direct connection
PGPASSWORD=changethis psql -h localhost -p 5433 -U postgres -d app
```

## Database Tables

### Main Tables

1. **iaq_fact_v2** - IAQ fact table (matches CSV format)
2. **iaq_wide_v2** - IAQ wide table (with enriched data)
3. **unsw_academic_calendar** - UNSW academic calendar
4. **australia_public_holidays** - Australia public holidays
5. **etl_job_log** - ETL job logs

### Create Tables

```bash
python /path/to/ETL/create_tables.py
```

## Notes

1. Port 5433 avoids conflict with main PostgreSQL (port 5432)
2. All containers use etl\_ prefix for isolation
3. Data volume postgres_data_etl is separate from main project
4. Use stronger passwords and key management in production
