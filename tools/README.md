# project tools

this directory contains various tool scripts used in project development and operations.

## directory structure

```
tools/
├── kafka/           # Kafka tools
│   ├── test_kafka_connection.py  # Kafka connection test
│   └── kafka_consumer.py         # Kafka message viewer
└── README.md        # this file
```

## Kafka tools

### test_kafka_connection.py

**purpose**: test Kafka cluster connection status

```bash
cd tools/kafka
python test_kafka_connection.py
```

**features**:

- test Kafka producer connection
- test Kafka consumer connection
- check topic list
- send and receive test messages

### kafka_consumer.py

**purpose**: view Kafka messages in real-time

```bash
cd tools/kafka
python kafka_consumer.py
```

**features**:

- subscribe to iaq_stream topic
- display message content in real-time
- show message statistics
- support Ctrl+C graceful exit

## prerequisites

1. ensure Kafka service is started:

   ```bash
   docker-compose up -d zookeeper kafka
   ```

2. install Python dependencies:
   ```bash
   pip install kafka-python
   ```

## common usage

### debug data flow

1. start consumer: `python tools/kafka/kafka_consumer.py`
2. start sensor simulator: `python run_sensor_sim.py`
3. observe message flow

### verify environment

1. run connection test: `python tools/kafka/test_kafka_connection.py`
2. check if all components work properly

## notes

- these tools are mainly for development and debugging
- production environment recommends using Kafka UI interface (http://localhost:8081)
- to modify Kafka config, edit docker-compose.yml
