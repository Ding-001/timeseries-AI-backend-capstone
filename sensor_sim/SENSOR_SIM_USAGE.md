# IAQ sensor simulator

## overview

sensor simulator reads C27_2025_IAQ_data_long.xlsx file and simulates real-time data to Kafka.

## project structure

```
sensor_sim/
├── __init__.py
├── config.yaml          # configuration file
├── data_loader.py       # data loader
├── kafka_producer.py    # Kafka producer
├── simulator.py         # main simulator logic
├── main.py             # command line entry
├── test_simulator.py   # test script
├── requirements.txt    # dependencies
└── README.md          # detailed documentation
```

## features

- data file support: CSV and XLSX formats
- data preprocessing: auto column mapping (PropertyValue → Value)
- time simulation: acceleration factor support (e.g., 5x speed)
- loop playback: data loop support
- batch sending: batch optimization
- real-time stats: TPS, success rate, sent count
- graceful exit: SIGINT/SIGTERM signal handling
- logging: detailed logs and statistics

## installation

```bash
pip install pandas openpyxl kafka-python PyYAML
```

## configuration

`sensor_sim/config.yaml`:

```yaml
kafka:
  bootstrap_servers: "kafka:9092"
  topic: "iaq_stream"

simulation:
  data_path: "./data/data_preprocessing/data_set/ C27_2025_IAQ_data_long.xlsx"
  acceleration_factor: 5
  loop_forever: false
  batch_size: 1

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  stats_interval: 10
```

## usage

### 1. basic run

```bash
# use default config
python run_sensor_sim.py

# or
python -m sensor_sim.main
```

### 2. command line options

```bash
# specify config file
python run_sensor_sim.py --config sensor_sim/config.yaml

# override data file
python run_sensor_sim.py --data-path "path/to/your/data.xlsx"

# set acceleration factor
python run_sensor_sim.py --acceleration-factor 10

# enable loop playback
python run_sensor_sim.py --loop

# set batch size
python run_sensor_sim.py --batch-size 5

# specify Kafka config
python run_sensor_sim.py --kafka-servers "localhost:9092" --topic "my_topic"
```

### 3. test run

```bash
# run test suite
python sensor_sim/test_simulator.py
```

## data processing

### input format

- file: `C27_2025_IAQ_data_long.xlsx`
- columns: `BuildingIdentifier`, `SpaceIdentifier`, `Level`, `Timeslot`, `PropertyValue`
- data size: 172,100 rows
- time range: 2025-01-01 to 2025-04-14

### output JSON format

```json
{
  "ts": "2025-01-01T00:00:00+11:00",
  "space": "K-C27-G04",
  "metric": "IAQ",
  "value": 412,
  "timestamp": 1704110400000,
  "buildingidentifier": "C27",
  "level": "G"
}
```

## statistics

simulator shows real-time stats:

```
Loop: 1 | Sent: 1000 | TPS: 85.2 | Success Rate: 99.8% | Latest TS: 2025-01-01T12:00:00 | Runtime: 120.5s
```

## notes

1. **Kafka server**: start Kafka server first
2. **memory usage**: large file (~75MB) loads entirely to memory
3. **time simulation**: based on Timeslot field in data
4. **network optimization**: batch sending reduces network overhead

## troubleshooting

### common errors

1. **NoBrokersAvailable**: Kafka server not started or connection failed
2. **File not found**: data file path error
3. **Memory error**: insufficient memory, consider increasing system memory

### debugging

1. use test script to verify component functions
2. check log file `sensor_sim.log`
3. reduce acceleration factor to slow down sending
4. use small batch test data

## extensions

1. **data sources**: support database or API data sources
2. **protocols**: support other message protocols (e.g., MQTT)
3. **monitoring**: add Prometheus metrics
4. **configuration**: support dynamic config updates
5. **fault tolerance**: add retry and recovery mechanisms
