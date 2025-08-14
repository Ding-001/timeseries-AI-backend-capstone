# Building Sensor Data Analysis with Conversational AI - Created by Team Code Dance

[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=19724772&assignment_repo_type=AssignmentRepo)

A modern web application that democratises building sensor data analytics through conversational AI, enabling building managers to upload sensor data (CO2, temperature, humidity) and receive data-driven insights through natural language queries. The system includes real-time data streaming, machine learning predictions, and intelligent data processing pipelines.

## Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)
- [Git](https://git-scm.com/)
- [Git LFS](https://git-lfs.github.io/) (required for model files)

### Git LFS Setup (Required)

This project uses Git LFS (Large File Storage) to manage machine learning model files. Without proper Git LFS setup, you will only download pointer files instead of the actual model files, causing prediction functionality to fail.

#### Install Git LFS

```bash
# macOS
brew install git-lfs

# Ubuntu/Debian
sudo apt install git-lfs

# CentOS/RHEL
sudo yum install git-lfs

# Windows - Download installer from https://git-lfs.github.io/
```

#### Initialize and Pull LFS Files

```bash
# Initialize Git LFS (run once after installation)
git lfs install

# Pull all LFS files including model files
git lfs pull
```

#### Verify Model Files

```bash
# Check model file sizes - should be several MB, not just a few hundred bytes
ls -lh prediction_dev/models/production_v1/best_model.ckpt
ls -lh TFT/models/*/best_model.ckpt
```

If model files show only 132 bytes, they are LFS pointer files and you need to run `git lfs pull`.

**Important**: Skip this step at your own risk - the machine learning prediction features will not work without proper model files.

### One-Command Setup

```bash
# Clone the repository
git clone [repository-url]
cd capstone-project-25t2-9900-f16a-bread2

# First time setup - build and start all services
docker-compose up --build -d

# For subsequent runs - just start existing services (for already build)
docker-compose up -d

# Start complete data pipeline (including sensor simulator and ETL)
docker-compose --profile full up --build -d

# Check integrated setup guide (optional)
cat sensor_sim/INTEGRATED_SETUP.md
```

**Note**: Please ensure Docker Desktop is running on your computer!

The application will be available at:

- **Frontend**: http://localhost:5173 (Development with hot reload)
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Database Admin**: http://localhost:8080 (Adminer)
- **Email Debug**: http://localhost:1080 (MailCatcher)
- **Kafka UI**: http://localhost:8081 (Kafka management interface)
- **Qdrant**: http://localhost:6333 (Vector database)
- **Airflow**: http://localhost:8083

### Production Environment

```bash
# Start optimised production build with Nginx
docker-compose --profile prod up --build -d
```

- **Frontend (Prod)**: http://localhost:3000

### Specialized Profiles

```bash
# Start ETL services only
docker-compose --profile etl up -d

# Start sensor simulation services
docker-compose --profile sensor up -d

# Start complete data pipeline (sensor + ETL + ML)
docker-compose --profile full up -d
```

### Managing Services

```bash
# Stop all services (preserves database data)
docker-compose down

# Stop services and remove volumes (WARNING: deletes all data)
docker-compose down -v

# View logs for a specific service
docker-compose logs -f [service-name]

# View all service statuses
docker-compose ps

# Frontend test runner (optional)
docker-compose --profile test run --rm frontend-test

# Restart a specific service
docker-compose restart [service-name]
```

### Default Account for Login

- **Account**: admin@example.com
- **Password**: secret

## Project Overview

This full-stack application enables building managers to upload time-series sensor data and obtain forecasting insights through natural language queries. The system provides comprehensive data preprocessing, intelligent validation, and planned LLM integration for conversational analytics.

### Client

- **Client**: Alicia Dudek (CEO, DataCruiser)
- **Supervisors**: Flora Salim (CTO, UNSW Professor), Hao Xue (Chief Engineer, UNSW Lecturer)

### Team

25T2-COMP9900-F16A-Bread (Code Dance)

### Team Members

- **Jingfei Chen (z5521668)** - Team Leader, AI Developer
- **Haotian Deng (z5449610)** - Project Owner, Backend Developer
- **Shengyi Ding (z5453739)** - Backend Developer
- **Zizhen Liu (z5237506)** - Frontend Developer
- **Ciayi Chang (z5467129)** - Frontend Developer
- **Yuchen Bian (z5468765)** - AI Developer

## Features

### Current Implementation

- **User Authentication** - JWT-based login/registration with role management
- **File Upload System** - CSV/Excel support with intelligent validation
- **Data Processing** - Multi-process parallel processing with floor/room splitting
- **RESTful API** - FastAPI backend with comprehensive endpoints
- **Modern UI** - React frontend with responsive design and dark/light modes
- **Database Management** - PostgreSQL with migrations and admin interface
- **Containerised Deployment** - Docker setup with development/production profiles
- **Real-time Data Streaming** - Kafka message queue for sensor data streaming
- **Machine Learning** - TFT (Temporal Fusion Transformer) model for IAQ predictions
- **Vector Database** - Qdrant for semantic search and RAG capabilities
- **Data Pipeline** - Automated ETL processes with cron scheduling
- **Sensor Data Simulation** - CSV/XLSX support with configurable acceleration and loop playback
- **ETL Wide Table Conversion** - Automated long table to wide table transformation
- **Data Quality Monitoring** - Intelligent validation and anomaly detection
- **Real-time Statistics** - TPS, success rate, and performance monitoring

### Final Deliverables Summary

- Production-ready Docker setup (dev, prod, and optional Airflow profile)
- Robust testing for frontend with coverage gates and documented strategy
- End-to-end data flow: ingestion → storage → processing → forecasting → query interface
- Clear operational docs (this README) and defaults for quick start

### Future Enhancements (Optional)

- Deeper LLM integration for conversational analytics
- Additional time-series models and ensemble strategies
- Real-time dashboard widgets fed by Kafka streams
- Multi-building analytics and comparisons
- Mobile-friendly interface

## Tech Stack

**Frontend**: React, Vite, Tailwind CSS, React Router  
**Frontend Testing**: Vitest, React Testing Library, jsdom, @vitest/coverage-v8  
**Backend**: FastAPI, SQLAlchemy, Alembic, Uvicorn, Pydantic, Pandas, PyTorch Lightning  
**Database**: PostgreSQL (main DB: 17)  
**Streaming & Messaging**: Apache Kafka (7.4.x), Zookeeper  
**Orchestration**: Apache Airflow (Docker Compose profile `airflow`), Cron (ETL)  
**Visualization/BI**: Apache Superset, Redis (cache for Superset)  
**Machine Learning**: TFT (Temporal Fusion Transformer), PyTorch Forecasting, scikit-learn  
**Vector Database**: Qdrant  
**DevOps**: Docker, Docker Compose, Nginx  
**Developer Tools**: Adminer, MailCatcher, Kafka UI, ESLint (frontend), Ruff & Pytest (backend)  
**Data Processing**: Pandas, OpenPyXL, ETL automation  
**Optional LLM**: OpenAI API (configurable)

## Project Structure

```
capstone-project-25t2-9900-f16a-bread2/
├── frontend/                    # React app (Vite, RTL tests)
│   └── src/
│       ├── App.jsx
│       ├── Login.jsx
│       ├── UploadData.jsx
│       ├── AskQuestion.jsx
│       └── components/
├── Backend/                     # FastAPI backend
│   └── backend/
│       ├── app/
│       │   ├── alembic/
│       │   ├── api/
│       │   ├── chat_core/
│       │   ├── core/
│       │   ├── services/
│       │   ├── crud.py
│       │   ├── etl_wide.py
│       │   └── kafka_consumer.py
│       ├── model/
│       │   └── chatbot_latest.py
│       ├── preprocess/
│       └── tests/
├── airflow/                     # Airflow DAGs and configs (also integrated via compose profile)
│   ├── dags/
│   ├── scripts/
│   └── docker-compose.yml
├── ETL/                         # ETL pipeline (extract/transform/load, utils)
├── big_data/                    # Hadoop/Hive integration and Airflow DAGs
├── data/                        # Datasets and ML artifacts
│   ├── data_preprocessing/
│   ├── prediction/
│   └── TFT_data/
├── tft_forecast/                # TFT training/prediction with Airflow workflows
├── prediction_dev/              # TFT prediction models, serving assets, and Docker
│   ├── config/                  # Model and data configuration
│   ├── data/                    # Data loading and preprocessing
│   ├── models/                  # Trained TFT models
│   ├── prediction/              # Prediction pipeline and serving
│   └── training/                # Model training scripts
├── LLM/                         # LLM serving and training
├── superset/                    # Superset docker and configs
├── sensor_sim/                  # Sensor data simulator
│   ├── config.yaml             # Simulator configuration
│   ├── data_loader.py          # Data loading from CSV/XLSX
│   ├── simulator.py            # Main simulation logic
│   ├── kafka_producer.py       # Kafka message producer
│   └── README.md               # Usage documentation
├── tools/                       # Utility scripts (Kafka, etc.)
│   ├── kafka/                  # Kafka connection testing and consumer tools
│   └── README.md               # Tools documentation
├── docker-compose.yml           # Main orchestration (profiles: prod, test, airflow, etl, full)
└── README.md
```

## Docker Services

### Core Services

- **Frontend**: React application
  - Development: Vite dev server with hot reload (port 5173)
  - Production: Nginx with gzip compression and caching (port 3000)
  - Testing: Vitest + React Testing Library via `frontend-test` service
- **Airflow**: Scheduler, webserver (port 8083), triggerer, and Postgres (enabled by default)
- **Backend**: FastAPI application with automatic API documentation
  - Health checks at `/api/v1/utils/health-check/`
  - File upload and processing endpoints
  - RESTful API with JWT authentication

### Data Services

- **PostgreSQL 17**: Main database with persistent data volumes
- **Qdrant**: Vector database for semantic search and RAG
- **Adminer**: Web interface for database management (port 8080)

### Streaming & Processing

- **Apache Kafka**: Message queue for real-time data streaming (port 9092)
- **Zookeeper**: Kafka cluster management (port 12181)
- **Kafka UI**: Web interface for Kafka management (port 8081)
- **Sensor Simulator**: Generates and streams sensor data to Kafka
- **IAQ Consumer**: Processes streaming sensor data from Kafka
- **IAQ ETL**: Automated ETL pipeline with cron scheduling (profile: etl)
- **TFT Prediction Service**: Machine learning prediction service for IAQ forecasting

### Development Tools

- **MailCatcher**: Email debugging during development (port 1080)

## Frontend Testing (Vitest + React Testing Library)

The frontend testing uses Vitest + React Testing Library and is configured under `frontend`.

### Run frontend tests via Docker

- Option A: dedicated compose service (long-term)

  ```bash
  docker-compose --profile test run --rm frontend-test
  ```

  This runs `npm ci && npm run test:run` in a clean Node container. Coverage is exported to `frontend/coverage`.

- Option B: inside the running frontend container (dev mode)

  ```bash
  docker-compose exec frontend npm run test:run
  ```

  Note: `frontend-prod` is Nginx-only and cannot run tests.

- Option C: disposable container (no compose dependency)
  ```bash
  docker run --rm -v "${PWD}/frontend:/app" -w /app node:18-alpine sh -lc "npm ci && npm run test:run"
  ```

### Run tests locally

```bash
cd frontend
npm install
npm run test:run
```

### Coverage and scope

- Unit/integration tests cover:

  - `src/api.js`: token handling, login/register, connectivity checks, ask API happy/sad using fetch mocks
  - `src/ProtectedRoute.jsx`: guard redirect and allow
  - `src/UserContext.jsx`: theme/sidebar toggles, login/logout flow
  - `src/components/DataPreviewTable.jsx`: empty/processing/table rendering
  - `src/Login.jsx`: validation and successful login flow (mocked backend)

- E2E (optional):

  - Not included in CI yet. If added (Playwright/Cypress), it will depend on a live backend. Document alternatives if external failures occur.

- Coverage report:
  - Generated by v8 to `frontend/coverage` (lcov + html)
  - Threshold gates: lines/statements/functions >= 50%, branches >= 40% (see `vite.config.js`).
  - Open `frontend/coverage/index.html` for HTML report (include screenshots in your PDF if needed).

## Environment Configuration

Create a `.env` file with:

```bash
# Database
POSTGRES_USER=postgres
POSTGRES_PASSWORD=changethis
POSTGRES_DB=app

# Backend
DOMAIN=localhost
SECRET_KEY=changethis-secret-key-for-jwt
PROJECT_NAME=Code Dance

# Admin Account
FIRST_SUPERUSER=admin@example.com
FIRST_SUPERUSER_PASSWORD=secret

# CORS
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:5173"]

# Frontend API
VITE_API_URL=http://localhost:8000/api/v1

# Kafka Configuration
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
KAFKA_TOPIC=iaq_stream

# Sensor Simulator
SENSOR_SIM_ACCELERATION_FACTOR=5
SENSOR_SIM_BATCH_SIZE=1
SENSOR_SIM_LOOP_FOREVER=false

# ETL Configuration
ETL_BATCH_SIZE=10000
ETL_LOG_LEVEL=INFO

# TFT Model
TFT_MODEL_PATH=./prediction_dev/checkpoints/
TFT_PREDICTION_HORIZON=24

# OpenAI API (optional)
OPENAI_API_KEY=your-api-key-here
```

## Common Commands

### Development

```bash
# View service status
docker-compose ps

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f kafka

# View all logs
docker-compose logs -f

# Restart a specific service
docker-compose restart backend

# Rebuild a specific service
docker-compose build backend

# Rebuild and restart a service
docker-compose up -d --build backend

# Access containers
docker-compose exec backend bash
docker-compose exec db psql -U postgres -d app

# Check service health
docker-compose ps --format "table {{.Service}}\t{{.Status}}"
```

### Sensor Simulator & ETL

**Note**: Before starting the sensor simulator, ensure you have placed a properly formatted `building.xlsx` file in the `sensor_sim/data/` directory. The file must be named exactly `building.xlsx` and contain the required worksheet structure. See `sensor_sim/README.md` for detailed format requirements.

```bash
# Start sensor simulator
docker-compose --profile sensor up -d

# View sensor simulator logs
docker-compose logs -f sensor-simulator

# Start ETL services
docker-compose --profile etl up -d

# View ETL logs
docker-compose logs -f iaq-etl

# Run ETL manually
docker-compose exec iaq-etl python app/etl_wide_v2.py --mode incremental

# Check ETL statistics
docker-compose exec iaq-etl python app/etl_wide_v2.py --stats
```

### Database Operations

```bash
# Backup database
docker-compose exec db pg_dump -U postgres app > backup.sql

# Restore database
docker-compose exec -T db psql -U postgres app < backup.sql
```

### Cleanup

```bash
# Stop and remove containers
docker-compose down

# Remove volumes (deletes data)
docker-compose down -v

# Clean up images and system
docker system prune -a
```

## API Endpoints

### Authentication

- `POST /api/v1/login/access-token` - User login
- `POST /api/v1/signup` - User registration

### Data Management

- `POST /api/v1/data/upload/sensor-data` - Upload CSV/Excel files
- `GET /api/v1/data/` - Retrieve processed data
- `POST /api/v1/questions/ask` - Ask questions about data
- `GET /api/v1/questions/history` - Get question history

### User Management

- `GET /api/v1/users/me` - Current user info
- `PUT /api/v1/users/me` - Update profile

### Machine Learning & ETL

- `POST /api/v1/predictions/tft` - TFT model predictions
- `GET /api/v1/etl/status` - ETL pipeline status
- `POST /api/v1/etl/trigger` - Manual ETL trigger

Full API documentation available at http://localhost:8000/docs

## Manual Development Setup

If you prefer not to use Docker:

### Frontend Setup

```bash
cd Frontend
npm install
npm run dev
```

### Backend Setup

```bash
cd Backend/backend
pip install -e .
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Troubleshooting

### Port Conflicts

Modify port mappings in `docker-compose.yml`:

```yaml
ports:
  - "3001:80" # Change to available port
```

### Database Issues

1. Check service health: `docker-compose ps`
2. View logs: `docker-compose logs db backend`
3. Verify environment variables

### API Connection Issues

1. Ensure backend is running: `docker-compose logs backend`
2. Check `VITE_API_URL` configuration
3. Verify CORS settings

## Project Status

### Completed

- Full-stack architecture with React frontend and FastAPI backend
- Authentication (JWT), role-aware routes
- CSV/Excel upload with client-side validation and preview
- Data processing and ETL (batch + streaming via Kafka)
- Docker compose for dev/prod; optional Airflow integration
- PostgreSQL schema with migrations; Adminer for DB access
- ML (TFT) pipeline and prediction endpoints
- Vector search with Qdrant
- Frontend automated tests with coverage thresholds and Docker runnable
- Sensor data simulator with configurable acceleration and loop playback
- Real-time data streaming via Kafka with batch processing optimization
- ETL pipeline for wide table conversion with incremental and full sync modes
- TFT prediction models with training, validation, and serving capabilities
- Comprehensive monitoring and statistics for all data processing components

### Known Limitations

- E2E tests are not integrated in CI (documented alternatives provided)
- Some heavy CSS (DataGrid) may log harmless parse warnings in jsdom

### Roadmap (nice-to-have)

- Multi-tenant support and RBAC expansion
- Advanced visualization dashboards
- Cloud-native deployment optimisations
- Enhanced LLM integration for conversational analytics
- Multi-building analytics and comparisons
- Mobile-friendly interface for sensor monitoring

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `docker-compose up --build`
5. Submit a pull request

## Additional Documentation

For detailed usage of specific components:

- **Sensor Simulator**: See `sensor_sim/README.md` and `sensor_sim/SENSOR_SIM_USAGE.md`
- **ETL Module**: See `ETL_MODULE_D_GUIDE.md`
- **Docker Pipeline**: See `DOCKER_PIPELINE_GUIDE.md`
- **TFT Prediction**: See `prediction_dev/README.md`
- **Tools**: See `tools/README.md`

## License

This project is developed as part of a capstone project at UNSW Sydney.
