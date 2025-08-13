# Backend API - Building Sensor Data Analysis System

## Overview

A FastAPI-based backend system for building sensor data analysis, providing user authentication, data upload, preprocessing, and real-time IAQ prediction with anomaly detection.

## Tech Stack

- **FastAPI** - Modern, fast Python web framework
- **SQLAlchemy/SQLModel** - Python ORM for database operations
- **PostgreSQL** - Primary database
- **Pydantic** - Data validation and serialization
- **Pandas** - Data processing and analysis
- **Docker** - Containerization
- **JWT** - User authentication
- **Kafka** - Real-time data streaming

## Core Features

### User Authentication System
- User registration and login
- JWT Token authentication
- Password reset functionality
- User permission management

### Data Upload and Processing
- Support for CSV and Excel file uploads
- Sensor data validation and preprocessing
- Data cleaning and outlier handling
- Time series data formatting

### Data Preprocessing Module
- Multi-process parallel data processing
- Intelligent data splitting (by floor, room)
- Timezone handling and formatting
- Data quality checking and cleaning

### Multi-Agent Conversational AI System
- Intelligent query processing pipeline with specialized agents for natural language understanding
- Intent Classification Agent: Routes queries to appropriate processing paths (SQL, prediction, visualization, chat)
- SQL Generation Agent: Converts natural language questions into optimized PostgreSQL queries
- RAG Retrieval Agent: Enhances context using vector-based semantic search with Qdrant
- Prediction Agent: Integrates ML forecasting capabilities with conversational interface
- Answer Synthesis Agent: Generates comprehensive responses combining data analysis and domain knowledge

### TFT Prediction and Anomaly Detection
- TFT (Temporal Fusion Transformer) based indoor air quality prediction
- Real-time anomaly detection and analysis
- Multi-dimensional parameter monitoring (CO2, temperature, humidity, occupancy)
- Intelligent threshold detection and peer comparison analysis

### Date Information Services
- Weather data retrieval and historical queries
- Holiday information queries (public holidays, school holidays)
- Academic calendar management (teaching cycles, semester information)
- Comprehensive date information one-stop query

## Project Structure

```
backend/
├── app/                          # Main application code
│   ├── api/
│   │   ├── routes/              # API endpoints
│   │   │   ├── data_upload.py   # Data upload API
│   │   │   ├── login.py         # User authentication API
│   │   │   ├── users.py         # User management API
│   │   │   ├── question.py      # Multi-agent conversational AI endpoint
│   │   │   ├── realtime_forecast.py # TFT prediction and anomaly detection API
│   │   │   ├── date_info.py     # Date information services API
│   │   │   └── ...
│   │   └── main.py              # API routing configuration
│   ├── chat_core/               # Multi-agent AI system modules
│   │   ├── classify_intent.py   # Intent classification agent
│   │   ├── generate_sql.py      # SQL generation agent
│   │   ├── rag_retrieve.py      # RAG retrieval agent
│   │   ├── predict_with_data.py # Prediction integration agent
│   │   ├── get_final_answer.py  # Answer synthesis agent
│   │   └── ...                  # Supporting utilities
│   ├── core/
│   │   ├── config.py            # Configuration management
│   │   ├── security.py          # Security related
│   │   └── db.py                # Database configuration
│   ├── models.py                # Data models
│   ├── crud.py                  # Database operations
│   ├── kafka_consumer.py        # Kafka consumer for real-time data
│   └── etl_wide.py              # ETL for wide table maintenance
├── preprocess/                   # Data preprocessing module
│   ├── main.py                  # Main processing workflow
│   ├── main_optimized.py        # Optimized preprocessing (recommended)
│   ├── clean.py                 # Data cleaning
│   ├── split.py                 # Data splitting
│   └── timeslot.py              # Time processing
├── model/                        # ML model integration
│   └── chatbot_latest.py        # OpenAI chatbot integration
├── Dockerfile                    # Docker image configuration
├── pyproject.toml               # Python dependency configuration
└── alembic.ini                  # Database migration configuration
```

## Quick Start

### Prerequisites
- Python 3.10+
- PostgreSQL 17+
- Docker & Docker Compose

### Using Docker (Recommended)

1. **Clone project**
```bash
git clone <repository-url>
cd <project-directory>
```

2. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env file to set database password etc.
```

3. **Start services**
```bash
docker-compose up -d
```

4. **Access API documentation**
```
http://localhost:8000/docs
```

### Local Development

1. **Install dependencies**
```bash
cd backend
pip install -e .
```

2. **Start database**
```bash
docker-compose up -d db
```

3. **Run backend service**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Key API Endpoints

### Authentication
- `POST /api/v1/login/access-token` - User login
- `POST /api/v1/signup` - User registration
- `POST /api/v1/password-recovery/{email}` - Password reset

### Data Upload
- `POST /api/v1/data/upload/sensor-data` - Upload sensor data files

### Conversational AI
- `POST /api/v1/questions/ask` - Multi-agent natural language query processing
- `GET /api/v1/questions/history` - Retrieve conversation history

### Real-time Prediction and Anomaly Detection
- `GET /api/v1/realtime-forecast/hourly` - Get IAQ prediction data
- `GET /api/v1/realtime-forecast/anomalies/summary` - Get anomaly summary

### Date Information Services
- `GET /api/v1/date-info/weather` - Get weather data for specific date
- `GET /api/v1/date-info/holiday` - Get holiday information
- `GET /api/v1/date-info/academic` - Get academic calendar information
- `GET /api/v1/date-info/comprehensive` - Get comprehensive date information

### User Management
- `GET /api/v1/users/me` - Get current user information
- `PUT /api/v1/users/me` - Update user information

## TFT Real-time Prediction System

### Overview
Integrated TFT (Temporal Fusion Transformer) based indoor air quality prediction model providing real-time forecasting and intelligent anomaly detection.

### Key Features
- **Multi-parameter monitoring**: CO2, temperature, humidity, occupancy
- **Real-time prediction**: 1-24 hours ahead forecasting
- **Anomaly detection**: Threshold-based and peer deviation analysis
- **Floor-wise organization**: Data organized by building floors and rooms

### Anomaly Detection Types
1. **Threshold detection**: High/low value alerts based on parameter ranges
2. **Peer deviation**: Statistical comparison with other rooms in same timeframe
3. **Severity classification**: Mild, moderate, severe based on deviation level

### API Usage Example
```bash
# Get 1-hour ahead prediction
GET /api/v1/realtime-forecast/hourly?hours_ahead=1

# Get anomaly summary
GET /api/v1/realtime-forecast/anomalies/summary?hours_ahead=6
```

## Data Preprocessing

### Using Preprocessing Module
```python
from preprocess.main_optimized import preprocess_excel_optimized

# Process Excel file
df = preprocess_excel_optimized("path/to/your/data.xlsx")
```

### Preprocessing Features
- **Parallel processing**: Multi-process acceleration for Excel conversion
- **Data cleaning**: Automatic handling of outliers and missing data
- **Smart splitting**: Automatic data splitting by floor and room
- **Format conversion**: Excel → CSV → Processed DataFrame

## Configuration

### Environment Variables
```bash
# Database configuration
POSTGRES_SERVER=localhost
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=app

# Security configuration
SECRET_KEY=your_secret_key
ACCESS_TOKEN_EXPIRE_MINUTES=11520

# Kafka configuration
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=iaq_stream
KAFKA_GROUP_ID=iaq_consumer
```

## Development

### Adding New API Endpoints
1. Create new route file in `app/api/routes/`
2. Register route in `app/api/main.py`
3. Add corresponding data models and CRUD operations

### Database Migrations
```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head
```

### Running Tests
```bash
pytest
```

## Deployment

### Production Deployment
1. Modify production configuration in `.env` file
2. Use `docker-compose.prod.yml` to start services
3. Configure reverse proxy (Nginx or Traefik)

### Health Check
```bash
curl http://localhost:8000/api/v1/utils/health-check/
```

## Contributing

1. Fork the project
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Create Pull Request

## License

This project is licensed under the MIT License.

---

**Note**: This is an active development project. APIs may change.
