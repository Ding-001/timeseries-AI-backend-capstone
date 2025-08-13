# Building Sensor Data Analysis with Conversational AI - Team Code Dance

[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=19724772&assignment_repo_type=AssignmentRepo)

> **A complete IoT data analytics platform** that transforms building sensor data into actionable insights through AI-powered analysis, real-time monitoring, and intelligent forecasting.

Built for building managers and facility operators to democratize access to advanced building analytics without requiring deep technical expertise.

---

## What This System Does

- **Upload & Analyze**: Simple CSV/Excel upload with intelligent data processing
- **AI-Powered Insights**: Multi-agent system with specialized agents for intent classification, SQL generation, and intelligent response synthesis  
- **Smart Forecasting**: 7-day ahead predictions using advanced time-series models
- **Real-Time Monitoring**: Live sensor data streaming and dashboard visualization
- **Multi-Building Support**: Scalable architecture for enterprise deployments

## Quick Start

### Prerequisites
- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)
- [Git](https://git-scm.com/)

### One-Command Setup
```bash
# Clone the repository
git clone [repository-url]
cd capstone-project-25t2-9900-f16a-bread2

# First time setup - build and start all services
docker-compose up --build -d

# For subsequent runs - just start existing services
docker-compose up -d

# Check integrated setup guide (optional)
cat sensor_sim/INTEGRATED_SETUP.md
```

**Note**: Please ensure Docker Desktop is running on your computer!

### Access Your System

#### **Core Application Services**
| Service | URL | Purpose |
|---------|-----|---------|
| **Frontend** | http://localhost:5173 | Main web interface (Development) |
| **Backend API** | http://localhost:8000 | REST API server |
| **API Documentation** | http://localhost:8000/docs | Interactive API explorer |
| **Database Admin** | http://localhost:8082 | Adminer database management |
| **Email Debug** | http://localhost:1080 | MailCatcher for development |

#### **Data & Analytics Services**  
| Service | URL | Purpose |
|---------|-----|---------|
| **Kafka UI** | http://localhost:8081 | Kafka management interface |
| **Qdrant** | http://localhost:6333 | Vector database |
| **Airflow** | http://localhost:8083 | Apache Airflow 2.7.3 (admin/admin) |
| **Superset** | http://localhost:8088 | Data visualization dashboard (admin/admin) |

#### **Big Data Services** (separate deployment)
| Service | URL | Purpose |
|---------|-----|---------|
| **Hadoop NameNode** | http://localhost:9870 | HDFS management |
| **Hive Server** | http://localhost:10002 | Hive Web UI |
| **Spark Master** | http://localhost:8080 | Spark cluster management |
| **YARN ResourceManager** | http://localhost:18088 | Resource management |
| **Spark Worker** | http://localhost:18081 | Worker node status |

**Default Account for Login**: `admin@example.com` / `secret`

---

## System Architecture

### **High-Level Data Flow**
```mermaid
graph TB
    subgraph "User Interface"
        A[Web UI - React]
        B[API Docs]
    end
    
    subgraph "Core Backend"
        C[FastAPI Backend]
        D[PostgreSQL DB]
        E[Vector DB - Qdrant]
    end
    
    subgraph "Data Ingestion"
        F[Sensor Simulator]
        G[Kafka Streams]
        H[ETL Pipeline]
    end
    
    subgraph "ML & AI"
        I[TFT Forecasting]
        J[Intent Classification Agent]
        J1[SQL Generation Agent]
        J2[RAG Retrieval Agent]  
        J3[Prediction Agent]
        J4[Answer Synthesis Agent]
        K[Model Predictions]
    end
    
    subgraph "Big Data & Orchestration"
        L[Hadoop HDFS]
        M[Apache Hive]
        N[Apache Spark]
        O[Airflow Workflows]
    end
    
    subgraph "Visualization"
        P[Superset Dashboards]
    end
    
    A --> C
    B --> C
    C --> D
    C --> E
    F --> G
    G --> H
    H --> D
    D --> I
    D --> J
    I --> K
    K --> D
    O --> I
    O --> H
    D --> L
    L --> M
    M --> N
    D --> P
    
    style A fill:#e1f5fe
    style C fill:#f3e5f5
    style D fill:#e8f5e8
    style I fill:#fff3e0
    style J fill:#fff3e0
```

### **Detailed Component Architecture**
```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend Layer                          │
├─────────────────────────────────────────────────────────────┤
│ React App (5173) │ Nginx Prod (3000) │ Test Runner         │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                    API Gateway Layer                        │
├─────────────────────────────────────────────────────────────┤
│        FastAPI Backend (8000) + JWT Authentication          │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                    Data Storage Layer                       │
├─────────────────────────────────────────────────────────────┤
│ PostgreSQL (5432) │ Qdrant Vector DB (6333) │ Redis Cache   │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                  Streaming & Processing                     │
├─────────────────────────────────────────────────────────────┤
│ Kafka (9092) │ Zookeeper (2181) │ ETL Pipeline │ Consumers  │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                    ML & AI Services                         │
├─────────────────────────────────────────────────────────────┤
│ TFT Forecasting │ LLM Chat API (8090) │ Model Management    │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                Orchestration & Monitoring                   │
├─────────────────────────────────────────────────────────────┤
│ Airflow (8083) │ Superset (8088) │ Big Data Stack (9870+)   │
└─────────────────────────────────────────────────────────────┘
```

---

## Technology Stack

### **Frontend & UI**
- **React 18** with Vite, Tailwind CSS, React Router
- **Testing**: Vitest + React Testing Library with coverage thresholds

### **Backend & APIs**  
- **FastAPI** with SQLAlchemy, Alembic, Uvicorn, Pydantic validation
- **Database**: PostgreSQL 17 with comprehensive migrations
- **Authentication**: JWT-based with role management

### **Data Infrastructure**
- **Streaming**: Apache Kafka (7.4.x) with Zookeeper
- **Big Data**: Hadoop HDFS + Apache Hive + Spark (219K+ records archived)
- **Vector Database**: Qdrant for semantic search and RAG capabilities
- **Orchestration**: Apache Airflow 2.7.3 with 7+ production DAGs

### **Machine Learning & AI**
- **Time-Series Forecasting**: TFT (Temporal Fusion Transformer) with PyTorch Lightning
  - 14-day input window → 7-day forecasts, 429K parameters, 14.07% MAPE accuracy
- **Multi-Agent Conversational System**: Intelligent query processing pipeline with specialized agents
  - Intent Classification Agent (SQL, prediction, visualization, chat routing)
  - SQL Generation Agent (database query synthesis from natural language)
  - RAG Retrieval Agent (vector-based context enhancement)
  - Prediction Agent (ML-powered forecasting integration)
  - Answer Synthesis Agent (comprehensive response generation)
- **Custom LLM Integration**: IAQ-specialized GPT-Neo 1.3B with QLoRA fine-tuning
  - 1,641 Q&A training pairs, OpenAI-compatible API, 100% test pass rate
- **Supporting**: scikit-learn, Vector search with Qdrant

### **Visualization & BI**
- **Apache Superset 3.1.0** with IAQ dashboards (43K+ records, 9 rooms monitored)
- **Redis cache** for performance optimization

### **DevOps & Deployment**
- **Docker + Docker Compose** with multi-environment profiles
- **Development Tools**: Adminer, MailCatcher, Kafka UI
- **Code Quality**: ESLint (frontend), Ruff & Pytest (backend)

---

## Core Features & Capabilities

### **Current Implementation**
- **User Authentication** - JWT-based login/registration with role management
- **File Upload System** - CSV/Excel support with intelligent validation
- **Data Processing** - Multi-process parallel processing with floor/room splitting
- **RESTful API** - FastAPI backend with comprehensive endpoints
- **Modern UI** - React frontend with responsive design and dark/light modes
- **Database Management** - PostgreSQL with migrations and admin interface
- **Containerised Deployment** - Docker setup with development/production profiles
- **Real-time Data Streaming** - Kafka message queue for sensor data streaming
- **Machine Learning** - TFT with 7-day forecasting, 429K parameters, 14.07% MAPE accuracy, 33 passing tests
- **Vector Database** - Qdrant for semantic search and RAG capabilities
- **Data Pipeline** - Automated ETL processes with cron scheduling

### **Final Deliverables Summary**
- Production-ready Docker setup (dev, prod, and optional Airflow profile)
- Robust testing for frontend with coverage gates and documented strategy
- End-to-end data flow: ingestion → storage → processing → forecasting → query interface
- Clear operational docs and defaults for quick start

### **Future Enhancements** (Optional)
- Enhanced LLM integration for conversational analytics (custom IAQ model with 0.9s response time already implemented)
- Additional time-series models and ensemble strategies
- Real-time dashboard widgets fed by Kafka streams
- Multi-building analytics and comparisons
- Mobile-friendly interface

---

## Deployment Options

### **Production Environment**
```bash
# Start optimised production build with Nginx
docker-compose --profile prod up --build -d
```
- **Frontend (Prod)**: http://localhost:3000

### **Managing Services**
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

---

## Testing & Quality Assurance

### **Comprehensive Test Coverage**
- **Tests**: 63+ test files covering frontend, backend, and ML components (TFT: 33 tests with coverage)
- **Frontend**: Vitest + React Testing Library with coverage thresholds
- **Backend**: FastAPI endpoints, authentication, and business logic tests
- **ML Models**: TFT forecasting, prediction services, and LLM integration tests (IAQ-specialized GPT-Neo 1.3B with QLoRA fine-tuning)
- **Integration**: Kafka messaging, database operations, ETL pipeline tests
- **Deployment**: Docker Compose setup for dev/prod environments

### **Frontend Testing** (Vitest + React Testing Library)
The frontend testing uses Vitest + React Testing Library and is configured under `frontend`.

#### Run frontend tests via Docker
- **Option A**: dedicated compose service (long-term)
  ```bash
  docker-compose --profile test run --rm frontend-test
  ```
  This runs `npm ci && npm run test:run` in a clean Node container. Coverage is exported to `frontend/coverage`.

- **Option B**: inside the running frontend container (dev mode)
  ```bash
  docker-compose exec frontend npm run test:run
  ```
  Note: `frontend-prod` is Nginx-only and cannot run tests.

#### Coverage and scope
- **Unit/integration tests cover**:
  - `src/api.js`: token handling, login/register, connectivity checks
  - `src/ProtectedRoute.jsx`: guard redirect and allow
  - `src/UserContext.jsx`: theme/sidebar toggles, login/logout flow
  - `src/components/DataPreviewTable.jsx`: empty/processing/table rendering
  - `src/Login.jsx`: validation and successful login flow

- **Coverage report**: Generated by v8 to `frontend/coverage` (lcov + html)
- **Threshold gates**: lines/statements/functions >= 50%, branches >= 40%

---

## Configuration

### **Environment Configuration**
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

# OpenAI API (optional)
OPENAI_API_KEY=your-api-key-here
```

---

## System Requirements

### **Recommended Setup**
- **CPU**: 8+ cores (4 minimum)
- **RAM**: 32GB (16GB minimum for development)
- **Storage**: 100GB free space
- **OS**: Ubuntu 20.04+, macOS 11+, Windows 10+ with WSL2

### **For ML Training**
- **GPU**: NVIDIA RTX 3060+ with 8GB+ VRAM (optional but recommended)
- **CUDA**: 11.8+ for accelerated training

### **Network Requirements**
- **Ports**: 3000, 5173, 6333, 8000-8088, 9092, 9870, 10002, 18081, 18088 available
- **Internet**: Required for Docker images and model downloads

### **Docker Resources**
- **Docker**: 19.03+ with BuildKit enabled
- **Docker Compose**: 1.29+
- **Memory**: Allocate 8GB+ to Docker Desktop
- **Disk**: 50GB+ for all containers and data

---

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
├── airflow/                     # Airflow DAGs and configs
│   ├── dags/
│   ├── scripts/
│   └── docker-compose.yml
├── ETL/                         # ETL pipeline (extract/transform/load, utils)
├── big_data/                    # Hadoop ecosystem: HDFS, Hive, Spark - 219K+ rows archived
├── data/                        # Datasets and ML artifacts
│   ├── data_preprocessing/
│   ├── prediction/
│   └── TFT_data/
├── tft_forecast/                # TFT system: 7-day forecasting, model management, 33 tests
├── prediction_dev/              # Dev models, serving assets, and Docker
├── LLM/                         # IAQ-specialized GPT-Neo 1.3B: QLoRA fine-tuning, OpenAI API
├── superset/                    # Superset docker and configs
├── sensor_sim/                  # Sensor simulator
│   ├── config.yaml
│   └── data_loader.py
├── tools/                       # Utility scripts (Kafka, etc.)
├── docker-compose.yml           # Main orchestration (profiles: prod, test, airflow, etl)
└── README.md
```

---

## API Endpoints

### **Authentication**
- `POST /api/v1/login/access-token` - User login
- `POST /api/v1/signup` - User registration

### **Data Management**
- `POST /api/v1/data/upload/sensor-data` - Upload CSV/Excel files
- `GET /api/v1/data/` - Retrieve processed data
- `POST /api/v1/questions/ask` - Ask questions about data
- `GET /api/v1/questions/history` - Get question history

### **User Management**
- `GET /api/v1/users/me` - Current user info
- `PUT /api/v1/users/me` - Update profile

**Full API documentation available at**: http://localhost:8000/docs

---

## Common Commands

### **Development**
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
docker-compose ps --format "table {{.Service}}\\t{{.Status}}"
```

### **Database Operations**
```bash
# Backup database
docker-compose exec db pg_dump -U postgres app > backup.sql

# Restore database
docker-compose exec -T db psql -U postgres app < backup.sql
```

### **Cleanup**
```bash
# Stop and remove containers
docker-compose down

# Remove volumes (deletes data)
docker-compose down -v

# Clean up images and system
docker system prune -a
```

---

## Performance Highlights

### **ML Performance**
- **TFT Forecasting**: 14.07% MAPE across 4 IAQ metrics
- **LLM Response**: 0.9s average response time (target <3s)
- **Model Training**: ~30 minutes for 90 days of data
- **Prediction Generation**: ~2 minutes for 7-day horizon

### **System Performance**  
- **Data Scale**: 219K+ archived records with distributed processing
- **Concurrent Users**: Tested with 50+ simultaneous connections
- **API Response**: <2s for most endpoints
- **Frontend Load**: <3s initial page load

### **Test Coverage**
- **Overall**: 63+ test files across all components
- **TFT System**: 33/33 tests passing with full coverage
- **LLM Integration**: 100% test pass rate
- **Frontend**: Coverage thresholds enforced (50%+ lines, 40%+ branches)

---

## Team & Project Information

### **Team**: 25T2-COMP9900-F16A-Bread (Code Dance)
- **Jingfei Chen (z5521668)** - Team Leader, AI Developer
- **Haotian Deng (z5449610)** - Project Owner, Backend Developer
- **Shengyi Ding (z5453739)** - Backend Developer
- **Zizhen Liu (z5237506)** - Frontend Developer
- **Ciayi Chang (z5467129)** - Frontend Developer
- **Yuchen Bian (z5468765)** - AI Developer

### **Client & Supervisors**
- **Client**: Alicia Dudek (CEO, DataCruiser)
- **Supervisors**: Flora Salim (CTO, UNSW Professor), Hao Xue (Chief Engineer, UNSW Lecturer)

---

## Troubleshooting

### **Port Conflicts**
Modify port mappings in `docker-compose.yml`:
```yaml
ports:
  - "3001:80"  # Change to available port
```

### **Database Issues**
1. Check service health: `docker-compose ps`
2. View logs: `docker-compose logs db backend`
3. Verify environment variables

### **API Connection Issues**
1. Ensure backend is running: `docker-compose logs backend`
2. Check `VITE_API_URL` configuration  
3. Verify CORS settings

---

## Project Status

### **Completed**
- Full-stack architecture with React frontend and FastAPI backend
- Authentication (JWT), role-aware routes
- CSV/Excel upload with client-side validation and preview
- Data processing and ETL (batch + streaming via Kafka)
- Docker compose for dev/prod; optional Airflow integration
- PostgreSQL schema with migrations; Adminer for DB access
- ML (TFT) pipeline and prediction endpoints
- Vector search with Qdrant
- Frontend automated tests with coverage thresholds and Docker runnable

### **Known Limitations**
- E2E tests are not integrated in CI (documented alternatives provided)
- Some heavy CSS (DataGrid) may log harmless parse warnings in jsdom

### **Roadmap** (nice-to-have)
- Multi-tenant support and RBAC expansion
- Advanced visualization dashboards
- Cloud-native deployment optimisations

---

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `docker-compose up --build`
5. Submit a pull request

---

## License

This project is developed as part of a capstone project at UNSW Sydney.

---

*Built by Team Code Dance | Last updated: August 2025 | Status: Production Ready*