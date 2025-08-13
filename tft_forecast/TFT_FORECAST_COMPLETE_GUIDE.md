# TFT Indoor Air Quality Forecasting System - Full Guide

## Project Overview

This system uses a Temporal Fusion Transformer (TFT) to forecast indoor air quality for the next 7 days. It covers CO2, temperature, humidity, and occupancy, and can be paired with existing monitoring to support early warning and control adjustments.

### Core Features
- 7-day forecasts for CO2, temperature, humidity, and occupancy
- Weekly automated model retraining
- Automatic forecasting every 6 hours
- Model versioning with automatic switching
- Performance monitoring and drift detection
- Docker-based deployment
- Test suite with 33 passing tests

### Project Status
- Current state: complete

---

## Quick Start

### Method 1: One-command automated setup
```bash
# 1) Go to the project directory
cd tft_forecast

# 2) Run the launcher
./start-tft-system.sh

# Choose "1) Build and start the TFT system"
# The script will:
# - Build a Docker image with all dependencies
# - Start service containers
# - Verify environment components
# - Configure data persistence
```

### Method 2: Manual Docker deployment
```bash
# 1) Build the image
docker build -t tft-forecast:latest .

# 2) Start the stack
docker-compose up -d

# 3) Check logs
docker logs tft-forecast
```

### Method 3: Local environment
```bash
# 1) Create Conda env
conda env create -f environment.yml
conda activate tft_forecast

# 2) Verify CUDA availability
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"

# 3) Train
python scripts/train_model_complete.py

# 4) Run forecasts
python scripts/run_prediction_pipeline.py
```

---

## System Architecture

### Directory layout
```
tft_forecast/
├── models/              # TFT definition and model management
├── data/                # Data loading and preprocessing
├── prediction/          # Forecast execution and post-processing
├── monitoring/          # Monitoring and drift detection
├── tests/               # Test suite (33 tests)
├── airflow_dags/        # Airflow DAGs
└── deployment/          # Deployment configuration
```

### Tech Stack
- **Deep Learning**: PyTorch 1.12.1+cu113, PyTorch Forecasting 0.10.3
- **Data**: Pandas 1.5.3, NumPy 1.21.6
- **Database**: PostgreSQL (psycopg2-binary 2.9.7)
- **Containers**: Docker + docker-compose
- **Testing**: pytest 8.4.1 (33 tests)
- **Monitoring**: custom drift detection and alerting

---

## Requirements

### Hardware
- **CPU**: 4+ cores (8 recommended)
- **RAM**: 16 GB+ (32 GB recommended)
- **Storage**: 100 GB free
- **GPU**: CUDA 11.3 compatible (speeds up training)

### Software
- **OS**: Ubuntu 20.04+ / Debian 11+
- **Python**: 3.10
- **Docker**: 19.03+
- **PostgreSQL**: 13+

---

## Performance Metrics

### Forecast Accuracy (validated)
- **Overall MAPE**: 14.07% (meets production threshold)
- **Temperature**: 9.95% MAPE
- **Occupancy**: 0.06% MAPE
- **CO2**: 24.01% MAPE
- **Humidity**: 22.25% MAPE

### System Performance
- **Training time**: ~30 minutes (90 days of data)
- **Forecast time**: ~2 minutes (7-day horizon)
- **Memory during training**: ~8 GB
- **Disk footprint**: ~500 MB (model + data)

---

## Test Coverage

### Summary
- 33 / 33 tests passing
```bash
# Run all tests
python -m pytest tests/ -v

# Coverage report
python -m pytest tests/ --cov=. --cov-report=html
```

### Scope
- Configuration validation (12)
- Module integration (5)
- Data quality checks (2)
- End-to-end system tests (2)
- Airflow DAG tests (5)
- Kafka integration (1)
- Forecast pipeline (1)
- Paths and standardization (5)

---

## Docker Deployment Details

### Container configuration
- Base image: `python:3.10.12-bullseye` (works with older Docker versions)
- CUDA 11.3 support
- Runs as non-root
- Health checks for key components
- Persistent volumes for models and logs

### Automation features

**Entry script** (`docker-entrypoint.sh`) performs:
- Python and dependency verification
- PyTorch Lightning component checks
- Project module integrity checks
- Data directory existence checks
- Permission setup

**Startup verification output (example)**:
```text
TFT forecasting system starting...
Checking Python environment...
Python: 3.10.12
PyTorch: 1.12.1+cu113
Pandas: 1.5.3

Checking Lightning components...
PyTorch Lightning: 1.9.5
PyTorch Forecasting: 0.10.3
TFT Model: available

Checking project components...
DB config: loaded
Data loader: available

Environment ready. Starting services...
```

### Docker Compose
```yaml
version: '3.8'
services:
  tft-forecast:
    build: .
    container_name: tft-forecast
    restart: unless-stopped
    environment:
      - POSTGRES_SERVER=host.docker.internal
      - POSTGRES_PORT=5433
      - TFT_ENV=production
    volumes:
      - ./models:/app/models
      - ./logs:/app/logs
      - ./checkpoints:/app/checkpoints
    ports:
      - "8080:8000"
    healthcheck:
      test: ["CMD", "python3", "-c", "import pytorch_lightning; import pytorch_forecasting; print('OK')"]
```

### Why containers
- Clear, automated deployment path
- Self-check on startup
- Model/log persistence on host
- Basic health monitoring
- No extra setup on subsequent runs

---

## Database Integration

### Connection
```python
# ETL database connection
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 5433,  # ETL DB port
    'database': 'app',
    'user': 'postgres'
}
```

### Tables
- **Input**: `iaq_wide_v2` - historical IAQ data (39 fields)
- **Output**: `iaq_predictions_v2` - 7-day forecasts
- **Monitoring**: `model_performance_log` - performance tracking

---

## API & Messaging

### FastAPI endpoints
```python
GET  /tft/health          # health check
POST /tft/predict         # submit a forecast request
GET  /tft/predictions     # query historical forecasts
GET  /tft/model/status    # model status
POST /tft/model/retrain   # trigger retraining
```

### Kafka
- Ingests real-time IAQ sensor data
- Supports asynchronous forecasting
- Event-driven processing
- Consumer scripts: `start_kafka_consumer.py`, `kafka_consumer.py`

### Shadow deployment
Use `deployment/shadow_deploy.sh` for production-style shadow runs:
```bash
# Environment
export SHADOW_DB_HOST="shadow-db.internal.com"
export SHADOW_DB_PORT="5432"
export SHADOW_DEPLOY_PATH="/opt/shadow_deployments"

# Run shadow deployment
./deployment/shadow_deploy.sh
```

**Capabilities**:
- Isolated DB and deployment path
- Full validation of loading and forecasting
- A/B comparison of model versions
- One-step rollback

---

## Automated Workflows

### Five production-grade Airflow DAGs

1. **Forecast execution** (`tft_prediction_dag.py`)  
   - Schedule: every 2 hours  
   - Flow: health check → data availability → model validation → forecasting → quality checks  
   - Error handling: exceptions captured with notifications  
   - Backups: automatic backup and recovery

2. **System maintenance** (`tft_maintenance_dag.py`)  
   - Schedule: daily 02:00  
   - Flow: health check → backup → cleanup → diagnostics → performance checks → report  
   - Optimization: DB cleanup and performance tuning

3. **Model training**: weekly training and baseline benchmarking  
4. **Shadow deployment**: automated shadow runs and A/B verification  
5. **Lifecycle management**: training → promotion → deprecation

### Monitoring & Alerts

#### Dimensions
- System resources: CPU, memory, disk
- Service health: DB connectivity, model files, forecast outputs
- Forecast quality: MAPE, distribution checks, business rules
- Performance: latency, query time, inference time

#### Seven data quality checks
1. Basic info: dtypes, field completeness, volume
2. Missing values: per-field rates and impact
3. Value ranges: CO2, temperature, humidity, occupancy bounds
4. Outliers: Z-score and IQR
5. Time continuity: sampling interval and gaps
6. Duplicates: detection and cleanup hints
7. Quality score: 0-100 composite score with suggestions

#### Alert levels
- Warning: performance dips, quality issues
- Critical: system failures, forecast failures
- Alert aggregation to avoid storms

---

## Development & Maintenance

### Routine commands
```bash
# Status
python monitoring/system_monitor.py --status

# Manual training
python scripts/train_model_complete.py --days 90

# Forecasts
python scripts/run_prediction_pipeline.py --horizon 7

# Performance report
python evaluation/evaluation_manager.py --report
```

### Troubleshooting
```bash
# Tests
python -m pytest tests/test_config.py -v

# DB connectivity
python tests/test_db_predictions.py

# Model files
ls -la models/production_v*/
```

---

## Project Outcomes

### COMP9900 alignment
- Completeness (37.5%): core features implemented
- Technical quality (25%): non-trivial algorithms and architecture
- Code style & tests (25%): 33 tests with coverage
- UX (12.5%): stable demo and user-facing flow

### Key Technical Highlights

#### Deep learning
- Temporal Fusion Transformer (~429,437 parameters)
- Adaptive time-window selection
- Noise injection for stable targets (e.g., occupancy)
- Statistical inverse-normalization when a full normalizer is unavailable

#### Feature engineering (39 fields)
1. Rolling stats (windows 6, 12, 24, 48)
2. Cyclic encodings (hour/day-of-week/month via sin/cos)
3. Statistics: quantiles, CV, skewness, kurtosis
4. Interactions: temp-humidity, CO2-occupancy
5. Trends: first/second differences, rate of change, direction
6. Anomaly features: Z-score, IQR

#### Systems engineering
- End-to-end MLOps from data to deployment
- 5 DAGs covering lifecycle
- Multi-layer fault tolerance and fallbacks
- Modular boundaries and clear interfaces

#### Quality assurance
- 33 tests across config, integration, data quality, and workflows
- Business-rule validation with post-processing
- Parallel processing across multiple rooms (currently 9)
- Full containerization with environment checks on boot

#### Production deployment
- Shadow deployment with A/B comparison
- Versioned models and side-by-side performance
- Real-time monitoring from system to business metrics
- Rule-based forecast validation

---

## References

### Analysis & reports
- `TFT_MODEL_ANALYSIS_REPORT.md`
- `TFT_TEST_EVALUATION_ANALYSIS.md`
- `AIRFLOW_INTEGRATION_REPORT.md`

### Development & deployment
- `deployment/production_checklist.md`
- `deployment/env_example.sh`
- `deployment/shadow_deploy.sh`

### Testing
- `evaluation/README.md`

---

## Summary

The system covers training, forecasting, monitoring, and alerting end-to-end. With 33 tests and an overall MAPE of 14.07%, it meets the current deployment target. It supports containerized rollout and automated workflows, with a clear structure for ongoing maintenance and extension.

---

**Last updated**: 2025-08-12  
**Status**: Ready