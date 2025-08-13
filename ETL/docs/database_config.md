# ETL Database Configuration Documentation

## PostgreSQL Database Configuration

### Connection Information
- **Host**: localhost
- **Port**: 5433
- **Database Name**: app
- **Username**: postgres
- **Password**: changethis
- **Container Name**: etl_db_1

### Complete Connection String
```
postgresql://postgres:changethis@localhost:5433/app
```

### Docker Container Information
- **Image**: postgres:13-alpine
- **Health Check**: pg_isready -U postgres -d app
- **Data Volume**: postgres_data_etl

## Kafka Configuration

### Connection Information
- **Bootstrap Server**: localhost:9092
- **Topic**: iaq_stream_v2
- **Consumer Group**: etl_consumer_group_v2
- **Container Name**: etl_kafka_1

### Topic Configuration
```bash
# Create topic with proper partitioning
kafka-topics.sh --create \
  --bootstrap-server localhost:9092 \
  --topic iaq_stream_v2 \
  --partitions 3 \
  --replication-factor 1
```

### Consumer Configuration
```python
KAFKA_CONFIG = {
    'bootstrap_servers': ['localhost:9092'],
    'group_id': 'etl_consumer_group_v2',
    'auto_offset_reset': 'latest',
    'enable_auto_commit': True,
    'session_timeout_ms': 30000,
    'heartbeat_interval_ms': 10000
}
```

## Environment Variables

### PostgreSQL Environment
```bash
POSTGRES_HOST=localhost
POSTGRES_PORT=5433
POSTGRES_DB=app
POSTGRES_USER=postgres
POSTGRES_PASSWORD=changethis
```

### Kafka Environment
```bash
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=iaq_stream_v2
KAFKA_CONSUMER_GROUP=etl_consumer_group_v2
```

### Application Environment
```bash
# Logging level
LOG_LEVEL=INFO

# Batch processing settings
BATCH_SIZE=1000
PROCESSING_INTERVAL=30

# External API settings
WEATHER_API_KEY=your_api_key_here
WEATHER_API_URL=https://api.weatherapi.com/v1

# Data quality settings
ENABLE_VALIDATION=true
VALIDATION_STRICT_MODE=false
```

## Docker Compose Configuration

### Service Dependencies
```yaml
services:
  etl_db:
    image: postgres:13-alpine
    container_name: etl_db_1
    ports:
      - "5433:5432"
    environment:
      POSTGRES_DB: app
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: changethis
    volumes:
      - postgres_data_etl:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d app"]
      interval: 10s
      timeout: 5s
      retries: 5

  etl_kafka:
    image: confluentinc/cp-kafka:latest
    container_name: etl_kafka_1
    ports:
      - "9092:9092"
    environment:
      KAFKA_ZOOKEEPER_CONNECT: zookeeper:2181
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://localhost:9092
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
```

## Network Configuration

### Internal Communication
- **Database Network**: etl_network
- **Service Discovery**: Container names as hostnames
- **Port Mapping**: External ports mapped to standard internal ports

### Security Considerations
- **Database**: Password authentication (development only)
- **Kafka**: No authentication (development only)
- **Network**: Isolated Docker network for inter-service communication

## Monitoring and Health Checks

### Database Health Check
```bash
# Check PostgreSQL connectivity
pg_isready -h localhost -p 5433 -U postgres -d app
```

### Kafka Health Check
```bash
# Check Kafka broker status
kafka-broker-api-versions.sh --bootstrap-server localhost:9092
```

### Application Health Check
```bash
# Check ETL service status
curl -f http://localhost:8000/health || exit 1
```

## Backup and Recovery

### Database Backup
```bash
# Create backup
pg_dump -h localhost -p 5433 -U postgres -d app > etl_backup_$(date +%Y%m%d).sql

# Restore backup
psql -h localhost -p 5433 -U postgres -d app < etl_backup_20250813.sql
```

### Kafka Topic Backup
```bash
# Export topic data
kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 \
  --topic iaq_stream_v2 \
  --from-beginning > kafka_backup_$(date +%Y%m%d).json
```

## Performance Tuning

### PostgreSQL Optimization
```sql
-- Connection settings
max_connections = 100
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 4MB

-- WAL settings for better performance
wal_buffers = 16MB
checkpoint_completion_target = 0.9
```

### Kafka Optimization
```properties
# Producer settings
batch.size=16384
linger.ms=10
compression.type=snappy

# Consumer settings
fetch.min.bytes=1024
fetch.max.wait.ms=500
max.partition.fetch.bytes=1048576
```

## Troubleshooting

### Common Issues
1. **Connection Refused**: Check if containers are running
2. **Permission Denied**: Verify user credentials and permissions
3. **Out of Memory**: Adjust container memory limits
4. **Disk Full**: Monitor and clean up old data/logs

### Diagnostic Commands
```bash
# Check container logs
docker logs etl_db_1
docker logs etl_kafka_1

# Check container status
docker ps --filter name=etl

# Check network connectivity
docker exec etl_db_1 pg_isready
docker exec etl_kafka_1 kafka-topics.sh --list --bootstrap-server localhost:9092
```