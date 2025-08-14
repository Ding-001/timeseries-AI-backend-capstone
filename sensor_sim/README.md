# Sensor Data Simulator - Building IAQ Data Streaming

## Overview

A Python-based sensor data simulator that reads indoor air quality (IAQ) data from Excel/CSV files and streams sensor measurements to Apache Kafka with configurable time acceleration and playback controls. This module provides realistic sensor data simulation for building monitoring systems.

## Features

- **Multi-format Support**: CSV and XLSX data file processing
- **Time Acceleration**: Configurable acceleration factor for faster data replay
- **Loop Playback**: Continuous data streaming with loop support
- **Batch Processing**: Optimized batch sending to reduce network overhead
- **Real-time Monitoring**: Live statistics and performance metrics
- **Graceful Shutdown**: SIGINT/SIGTERM signal handling for clean exits
- **Flexible Configuration**: YAML-based configuration system
- **Multi-worksheet Support**: Process multiple sensor types from single Excel file

## Prerequisites

### Required Data File

**IMPORTANT**: Before starting the simulator, you must place a properly formatted data file at:

```
sensor_sim/data/building.xlsx
```

The file must be named exactly `building.xlsx` and placed in the `sensor_sim/data/` directory. If this file is missing, the simulator will fail to start.

### Installation

```bash
cd sensor_sim
pip install -r requirements.txt
```

## Configuration

### Configuration File

The simulator uses a YAML configuration file `config.yaml` with the following structure:

```yaml
kafka:
  bootstrap_servers: "kafka:29092"
  topic: "iaq_stream"
  
simulation:
  data_path: "data/building.xlsx"
  # Support multiple worksheets of sensor data
  worksheets:
    - name: "CO2"
      metric: "CO2"
      enabled: true
    - name: "Humidity" 
      metric: "Humidity"
      enabled: true
    - name: "Temp1"
      metric: "Temperature1"
      enabled: true
    - name: "Temp2"
      metric: "Temperature2"
      enabled: true
    - name: "Occupancy"
      metric: "Occupancy"
      enabled: true
      value_column: "Percentage Full"
  acceleration_factor: 5
  loop_forever: false
  batch_size: 1
  
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  stats_interval: 10  # seconds
```

## Usage

### Docker Setup (Recommended)

```bash
# Start the sensor simulator using Docker Compose
docker-compose up sensor-simulator

# View simulator logs
docker-compose logs -f sensor-simulator
```

### Standalone Usage

```bash
# Use default configuration
python -m sensor_sim.main

# Specify custom config file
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

## Data Format Requirements

### Excel File Structure

The `building.xlsx` file must contain multiple worksheets, each representing a different sensor type:

#### Required Worksheets
- **CO2**: Carbon dioxide measurements
- **Humidity**: Relative humidity measurements  
- **Temp1**: Primary temperature sensor data
- **Temp2**: Secondary temperature sensor data
- **Occupancy**: Room occupancy data

#### Required Columns (per worksheet)
- `Timeslot`: ISO timestamp (e.g., "2025-01-01T12:00:00")
- `SpaceIdentifier`: Room/space identifier (e.g., "Room_001")
- `Value`: Sensor measurement value
- For occupancy data: `Percentage Full` column is used instead of `Value`

#### Example Data Format
```
Timeslot                | SpaceIdentifier | Value
2025-01-01T12:00:00    | Room_001        | 450.5
2025-01-01T12:15:00    | Room_001        | 465.2
```

## Output Format

### Kafka Message Format

The simulator streams JSON messages to Kafka with the following structure:

```json
{
  "ts": "2025-01-01T12:00:00",
  "space": "Room_001",
  "metric": "CO2",
  "value": 450.5,
  "timestamp": 1704110400000
}
```

### Message Fields
- `ts`: Original timestamp from source data
- `space`: Room or space identifier
- `metric`: Sensor measurement type (CO2, Humidity, Temperature1, Temperature2, Occupancy)
- `value`: Measurement value
- `timestamp`: Unix timestamp in milliseconds

## Monitoring and Statistics

### Real-time Statistics

The simulator displays periodic status updates:

```
Loop: 1 | Sent: 232 | TPS: 0.00 | Success Rate: 100.00% | Latest TS: N/A | Runtime: 200.3s
```

### Metrics Explained
- **Loop**: Current loop iteration (if loop_forever is enabled)
- **Sent**: Total number of messages successfully sent to Kafka
- **TPS**: Transactions per second (throughput)
- **Success Rate**: Percentage of successful message deliveries
- **Latest TS**: Most recent timestamp processed from data
- **Runtime**: Total execution time in seconds

### Performance Monitoring
- Statistics are logged every 10 seconds (configurable)
- Failed message deliveries are tracked and reported
- Graceful shutdown provides final statistics summary

## Important Notes

### Performance Considerations
1. **Memory Usage**: Large Excel files are loaded entirely into memory - ensure sufficient RAM
2. **Network Optimization**: Use `batch_size > 1` to reduce Kafka network overhead
3. **Time Precision**: Higher acceleration factors may affect timestamp precision
4. **File Size**: Monitor system resources when processing large datasets

### Operational Notes
1. **Signal Handling**: Supports Ctrl+C (SIGINT) and SIGTERM for graceful shutdown
2. **Data Validation**: Invalid timestamps or malformed data rows are skipped with warnings
3. **Kafka Connectivity**: Simulator will retry failed Kafka connections with exponential backoff
4. **Worksheet Processing**: Disabled worksheets in configuration are automatically skipped

## Troubleshooting

### Common Issues

#### File Not Found Error
```bash
FileNotFoundError: [Errno 2] No such file or directory: 'data/building.xlsx'
```
**Solution**: Ensure `building.xlsx` file exists in `sensor_sim/data/` directory

#### Kafka Connection Failed
```bash
KafkaError: Failed to connect to Kafka broker
```
**Solutions**:
- Verify Kafka service is running: `docker-compose ps kafka`
- Check network connectivity and bootstrap servers configuration
- Ensure Kafka topic exists or auto-creation is enabled

#### Data Format Issues
```bash
ValueError: Invalid timestamp format
```
**Solutions**:
- Verify Excel worksheets contain required columns
- Check timestamp format matches ISO standard
- Ensure SpaceIdentifier and Value columns are properly formatted

#### Memory Issues
```bash
MemoryError: Unable to allocate memory
```
**Solutions**:
- Increase system memory allocation
- Process data in smaller batches
- Consider data preprocessing to reduce file size

## Development and Architecture

### Module Structure

```
sensor_sim/
├── config.yaml              # Configuration file
├── data/
│   └── building.xlsx        # Required data file (user provided)
├── data_loader.py           # Excel/CSV data loading and preprocessing
├── kafka_producer.py        # Kafka producer wrapper with error handling
├── simulator.py             # Main simulation logic and message streaming
├── main.py                  # Command line entry point
├── run_sensor_sim.py        # Docker container entry point
├── requirements.txt         # Python dependencies
└── Dockerfile              # Container build configuration
```

### Key Components
- **Data Loader**: Handles multi-worksheet Excel processing and data validation
- **Kafka Producer**: Manages message streaming with batch optimization and retry logic
- **Simulator**: Orchestrates data flow with time acceleration and loop controls
- **Configuration Manager**: Processes YAML settings and command line overrides

### Extension Points
- Add new sensor types by updating worksheet configuration
- Implement custom data transformations in `data_loader.py`
- Extend message formats in `kafka_producer.py`
- Add new acceleration algorithms in `simulator.py`
