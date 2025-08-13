# IAQ sensor data simulator

## overview

IAQ sensor data simulator reads IAQ (indoor air quality) data files and sends data to Kafka message queue with specified time sequence and acceleration factor.

## features

- CSV and XLSX data file support
- configurable acceleration factor (e.g., 5x speed)
- loop playback support
- batch sending optimization
- real-time statistics and logging
- graceful exit (SIGINT/SIGTERM support)
- flexible configuration system

## installation

```bash
pip install -r requirements.txt
```

## configuration

config file `config.yaml`:

```yaml
kafka:
  bootstrap_servers: "kafka:9092"
  topic: "iaq_stream"

simulation:
  data_path: "./data/data_preprocessing/data_set/C27 2025 IAQ data.xlsx"
  acceleration_factor: 5
  loop_forever: false
  batch_size: 1

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  stats_interval: 10 # seconds
```

## usage

### basic usage

```bash
# use default config
python -m sensor_sim.main

# specify config file
python -m sensor_sim.main --config /path/to/config.yaml
```

### command line options

```bash
# override data file path
python -m sensor_sim.main --data-path /path/to/data.xlsx

# set acceleration factor
python -m sensor_sim.main --acceleration-factor 10

# enable loop playback
python -m sensor_sim.main --loop

# set batch size
python -m sensor_sim.main --batch-size 10

# specify Kafka server
python -m sensor_sim.main --kafka-servers localhost:9092

# specify Kafka topic
python -m sensor_sim.main --topic my_topic

# dry run mode (no Kafka sending)
python -m sensor_sim.main --dry-run
```

## data format

input data file should contain these columns:

- `Timeslot`: timestamp
- `SpaceIdentifier`: space identifier
- `Metric`: metric name
- `Value`: value

## output format

JSON message format sent to Kafka:

```json
{
  "ts": "2025-01-01T12:00:00",
  "space": "Room_001",
  "metric": "CO2",
  "value": 450.5,
  "timestamp": 1704110400000
}
```

## logging and monitoring

simulator prints statistics periodically:

```
Loop: 1 | Sent: 1000 | TPS: 85.2 | Success Rate: 99.8% | Latest TS: 2025-01-01T12:00:00 | Runtime: 120.5s
```

information includes:

- current loop count
- sent message count
- transactions per second (TPS)
- success rate
- latest timestamp
- runtime

## notes

1. **memory usage**: large CSV/XLSX files load entirely to memory, ensure sufficient RAM
2. **network optimization**: use `batch_size > 1` to reduce network interactions
3. **time precision**: acceleration factor affects time interval precision
4. **signal handling**: supports Ctrl+C or SIGTERM graceful exit

## troubleshooting

1. **Kafka connection failed**: check if Kafka server is running, network connection is normal
2. **data file read failed**: confirm file path is correct, format meets requirements
3. **insufficient memory**: for large files, consider increasing system memory or optimizing data processing logic

## development and extension

module structure:

- `data_loader.py`: data loading and preprocessing
- `kafka_producer.py`: Kafka producer wrapper
- `simulator.py`: main simulation logic
- `main.py`: command line entry program
