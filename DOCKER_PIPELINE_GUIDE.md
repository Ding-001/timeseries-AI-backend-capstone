# IAQ data pipeline Docker deployment guide

## overview

this project implements a complete IAQ (indoor air quality) data processing pipeline, including:

- **Module A**: sensor data simulator (Producer-SIM)
- **Module B**: Kafka message queue cluster
- **Module C**: consumer-PostgreSQL storage (Consumer-PG)
- **Web interface**: FastAPI backend + management interface

## architecture

```
sensor simulator → Kafka → consumer → PostgreSQL → Web API
   (Module A)    (Module B)   (Module C)     database    backend interface
```

## quick start

### method 1: one-click startup for complete pipeline

```bash
# start complete data pipeline
chmod +x start_full_pipeline.sh
./start_full_pipeline.sh
```

### method 2: step-by-step startup

```bash
# 1. start infrastructure (database, Kafka, backend)
docker-compose up -d --build db kafka zookeeper backend

# 2. wait for services to start (about 30 seconds)
docker-compose ps

# 3. start complete pipeline (including sensor simulator and consumer)
docker-compose --profile full up -d --build
```

### method 3: start only basic services (manual testing)

```bash
# start only infrastructure, manually run sensor and consumer
docker-compose up -d --build db kafka zookeeper backend
```

## service access addresses

| service     | address               | description                    |
| ----------- | --------------------- | ------------------------------ |
| backend API | http://localhost:8000 | FastAPI interface and docs     |
| Kafka UI    | http://localhost:8081 | Kafka cluster management UI    |
| Adminer     | http://localhost:8080 | database management interface  |
| MailCatcher | http://localhost:1080 | development email testing tool |

## data flow monitoring

### view real-time logs

```bash
# view sensor simulator logs
docker-compose logs -f sensor-simulator

# view consumer logs
docker-compose logs -f iaq-consumer

# view all service logs
docker-compose --profile full logs -f
```

### database check

```bash
# connect to database to check data
docker-compose exec db psql -U postgres -d app

# view data count statistics
docker-compose exec db psql -U postgres -d app -c "
SELECT metric, COUNT(*) as count
FROM iaq_fact
GROUP BY metric
ORDER BY count DESC;
"
```

## configuration options

### sensor simulator configuration

edit `sensor_sim/config.yaml`:

```yaml
simulation:
  acceleration_factor: 5 # time acceleration factor
  loop_forever: false # whether to loop send
  batch_size: 1 # batch size

  # enable/disable specific sensor types
  worksheets:
    - name: "CO2"
      metric: "CO2"
      enabled: true
    - name: "Humidity"
      metric: "Humidity"
      enabled: true
    # ... other sensors
```

### consumer configuration

configure via environment variables:

```bash
# modify in docker-compose.yml
environment:
  - KAFKA_GROUP_ID=production_iaq_consumer
  - KAFKA_BATCH_SIZE=100
  - KAFKA_BATCH_TIMEOUT=5.0
```

## development mode

### code hot reload

sensor simulator and backend support code hot reload:

```bash
# auto restart services after code changes
docker-compose --profile full up -d --build
```

### independent testing

```bash
# run only infrastructure
docker-compose up -d db kafka zookeeper backend

# manually run sensor simulator
cd sensor_sim && python run_sensor_sim.py

# manually run consumer
cd Backend/backend && python consumer_manager.py start
```

## performance monitoring

### system status check

```bash
# check all service status
docker-compose --profile full ps

# check service health status
docker-compose --profile full exec backend curl -f http://localhost:8000/api/v1/utils/health-check/
```

### data processing statistics

```bash
# view Kafka topic info
docker-compose exec kafka kafka-topics --bootstrap-server localhost:9092 --describe --topic iaq_stream

# view consumer group status
docker-compose exec kafka kafka-consumer-groups --bootstrap-server localhost:9092 --describe --group production_iaq_consumer
```

## troubleshooting

### common issues

1. **port conflicts**

   ```bash
   # check port usage
   lsof -i :5432  # PostgreSQL
   lsof -i :9092  # Kafka
   lsof -i :8000  # Backend
   ```

2. **service startup order**

   ```bash
   # ensure startup in order
   docker-compose up -d db zookeeper
   sleep 10
   docker-compose up -d kafka
   sleep 20
   docker-compose up -d backend
   sleep 10
   docker-compose --profile full up -d
   ```

3. **network connection issues**
   ```bash
   # check Docker network
   docker network ls
   docker network inspect 9900_default
   ```

### reset system

```bash
# stop all services and clean data
docker-compose --profile full down -v

# rebuild and start
docker-compose --profile full up -d --build
```

## data schema

### IAQ data table structure

```sql
CREATE TABLE iaq_fact (
    id SERIAL PRIMARY KEY,
    ts VARCHAR NOT NULL,           -- timestamp
    building VARCHAR(50),          -- building
    space VARCHAR(100) NOT NULL,   -- space identifier
    level VARCHAR(50),             -- floor level
    metric VARCHAR(50) NOT NULL,   -- metric type
    value DOUBLE PRECISION NOT NULL, -- value
    kafka_offset INTEGER,          -- Kafka offset
    created_at VARCHAR NOT NULL    -- creation time
);
```

### supported metric types

- `CO2`: carbon dioxide concentration (ppm)
- `Humidity`: humidity percentage (%)
- `Temperature1`: temperature sensor 1 (°C)
- `Temperature2`: temperature sensor 2 (°C)
- `Occupancy`: occupancy rate (%)

## extension features

### add new sensor types

1. add new worksheet in Excel file
2. update `sensor_sim/config.yaml`
3. restart sensor simulator

### customize data processing

1. modify `Backend/backend/app/kafka_consumer.py`
2. add new data validation and transformation logic
3. rebuild consumer service

---

## start using now!

```bash
./start_full_pipeline.sh
```

data will automatically flow from sensor simulator to PostgreSQL database, the entire pipeline runs completely automated!
