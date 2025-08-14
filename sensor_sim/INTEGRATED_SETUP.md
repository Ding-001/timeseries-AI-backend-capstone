# integrated environment startup guide

## one-click startup for all services

all services are now integrated into the main project's docker-compose.yml!

### start complete environment

```bash
# start all services
docker-compose up -d

# or start only needed services
docker-compose up -d db backend frontend kafka zookeeper kafka-ui
```

### service port mapping

| service     | port | access address        | description         |
| ----------- | ---- | --------------------- | ------------------- |
| frontend    | 5173 | http://localhost:5173 | React dev server    |
| backend API | 8000 | http://localhost:8000 | FastAPI service     |
| PostgreSQL  | 5432 | localhost:5432        | database            |
| Adminer     | 8082 | http://localhost:8082 | database management |
| Kafka       | 9092 | localhost:9092        | message queue       |
| Kafka UI    | 8081 | http://localhost:8081 | Kafka management UI |
| MailCatcher | 1080 | http://localhost:1080 | email capture       |

### sensor simulator

```bash
# start sensor simulator
python sensor_sim/run_sensor_sim.py --acceleration-factor 100 --batch-size 5

# view real-time messages
python tools/kafka/kafka_consumer.py

# test Kafka connection
python tools/kafka/test_kafka_connection.py
```

## common operations

### check service status

```bash
docker-compose ps
```

### view logs

```bash
# view all service logs
docker-compose logs -f

# view specific service logs
docker-compose logs -f kafka
docker-compose logs -f backend
```

### restart services

```bash
# restart Kafka related services
docker-compose restart zookeeper kafka kafka-ui

# restart backend service
docker-compose restart backend
```

### stop services

```bash
# stop all services
docker-compose down

# stop and remove data volumes
docker-compose down -v
```

## health checks

all services have health checks configured:

- **PostgreSQL**: check database connection
- **Backend**: check API health endpoint
- **Kafka**: check topic list

services wait for dependent services to be healthy before starting.

## troubleshooting

### Kafka related issues

```bash
# check Kafka status
docker exec 9900-kafka-1 kafka-topics --list --bootstrap-server localhost:9092

# view consumer groups
docker exec 9900-kafka-1 kafka-consumer-groups --list --bootstrap-server localhost:9092
```

### port conflicts

if ports are occupied, modify port mapping in docker-compose.yml:

```yaml
ports:
  - "new_port:container_port"
```

### data persistence

data volume configuration:

- `postgres_data`: PostgreSQL data
- `kafka_data`: Kafka message data
- `zookeeper_data`: Zookeeper data

## development workflow

1. **start environment**: `docker-compose up -d`
2. **develop frontend**: code auto hot reload
3. **develop backend**: restart container after code changes
4. **test data flow**: run sensor simulator
5. **view data**: use Adminer or Kafka UI

## environment variables

configure via .env file:

```bash
# .env file example
POSTGRES_PASSWORD=your_password
SECRET_KEY=your_secret_key
OPENAI_API_KEY=your_openai_key
ENVIRONMENT=development
```

now the entire project environment is fully integrated, one command starts all services!
