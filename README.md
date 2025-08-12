# Building Sensor Data Analysis with Conversational AI - Created by Team Code Dance

[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=19724772&assignment_repo_type=AssignmentRepo)

A modern web application that democratises building sensor data analytics through conversational AI, enabling building managers to upload sensor data (CO2, temperature, humidity) and receive data-driven insights through natural language queries. The system includes real-time data streaming, machine learning predictions, and intelligent data processing pipelines.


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

# For subsequent runs - just start existing services (for already build)
docker-compose up -d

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

# Start with ETL profile (includes ETL service)
docker-compose --profile etl up -d

# Restart a specific service
docker-compose restart [service-name]
```

### Default Account for Login
- **Account**: admin@example.com
- **Password**: secret
- Write in /docker-compose.yml/environment:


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

### ✅ Current Implementation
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

### 🚧 Planned Features
- Enhanced LLM integration for conversational analytics
- Advanced time-series forecasting algorithms
- Real-time dashboard with live sensor data
- Multi-building support and comparative analytics
- Mobile application development

## Tech Stack

**Frontend**: React, Vite, Tailwind CSS, React Router  
**Backend**: FastAPI, SQLAlchemy, PostgreSQL, Pandas, PyTorch Lightning  
**Streaming**: Apache Kafka, Zookeeper  
**Machine Learning**: TFT (Temporal Fusion Transformer), scikit-learn  
**Vector Database**: Qdrant  
**DevOps**: Docker, Docker Compose, Nginx  
**Tools**: Adminer, MailCatcher, Pytest, Ruff, Kafka UI

## Project Structure

```
capstone-project-25t2-9900-f16a-bread2/
├── frontend/                    # React application
│   ├── src/
│   │   ├── App.jsx             # Main component
│   │   ├── Login.jsx           # Authentication
│   │   ├── UploadData.jsx      # File upload
│   │   ├── AskQuestion.jsx     # Query interface
│   │   ├── Result.jsx          # Results display
│   │   └── components/         # Reusable components
│   └── package.json
├── Backend/                     # FastAPI backend
│   ├── backend/
│   │   ├── app/
│   │   │   ├── api/routes/     # API endpoints
│   │   │   ├── core/           # Configuration
│   │   │   ├── models.py       # Database models
│   │   │   └── vectorstore/    # RAG and SQL generation
│   │   ├── preprocess/         # Data processing
│   │   ├── kafka_consumer.py   # Kafka data consumer
│   │   └── etl_wide.py         # ETL for wide table
│   └── docker-compose.yml
├── sensor_sim/                  # Sensor data simulator
│   ├── simulator.py            # Main simulation logic
│   ├── kafka_producer.py       # Kafka message producer
│   └── config.yaml             # Configuration
├── data/                        # Data and ML models
│   ├── data_preprocessing/     # Data preparation scripts
│   ├── prediction/             # ML prediction pipeline
│   │   ├── train/              # Training scripts
│   │   ├── serve/              # Model serving
│   │   └── evaluation/         # Model evaluation
│   └── MODEL_PERFORMANCE_ANALYSIS.md
└── docker-compose.yml          # Main orchestration
```

## Docker Services

### Core Services
- **Frontend**: React application
  - Development: Vite dev server with hot reload (port 5173)
  - Production: Nginx with gzip compression and caching (port 3000)
  - Testing: Vitest + React Testing Library via `frontend-test` service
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

### Development Tools
- **MailCatcher**: Email debugging during development (port 1080)

## Frontend Testing (Vitest + React Testing Library)

本项目前端测试采用 Vitest + React Testing Library，已在 `frontend` 完成配置（`vite.config.js`、`src/test/setupTests.js`、测试脚本）。

### 通过 Docker 运行测试（推荐）

- 方式一：使用 compose 专用测试服务（长期推荐）

  在 `docker-compose.yml` 中我们新增了 `frontend-test` 服务（Profile: `test`）。执行：
  ```bash
  # 仅运行前端测试服务
  docker-compose --profile test run --rm frontend-test
  ```
  该命令会在干净的 Node 容器中执行 `npm ci && npm run test:run`，并在结束后退出，覆盖率报告输出在 `frontend/coverage`。

- 方式二：在前端 Node 容器内执行

  如果你已启动 `frontend`（开发模式）的 Node 容器，可以直接：
  ```bash
  docker-compose exec frontend npm run test:run
  ```
  注意：生产镜像（Nginx）中没有 Node 环境，不能在 `frontend-prod` 中运行测试。

- 方式三：临时容器（无依赖 compose）

  ```bash
  docker run --rm -v "${PWD}/frontend:/app" -w /app node:18-alpine sh -lc "npm ci && npm run test:run"
  ```

### 直接在本机运行（非 Docker）

```bash
cd frontend
npm install
npm run test:run
```

### 测试范围与策略

- 单元与集成测试覆盖：
  - `src/api.js`：token 管理、登录/注册、连接检测、提问 API 的正反例，均采用 `fetch` mock。
  - `src/ProtectedRoute.jsx`：未认证重定向、已认证放行。
  - `src/UserContext.jsx`：主题切换、登录/登出状态流。
  - `src/components/DataPreviewTable.jsx`：空态、处理态、表格渲染与计数展示。
  - `src/Login.jsx`：基础表单校验与成功登录流程（mock 后端）。

- 端到端（E2E）说明：
  - 目前未纳入 CI；若将来接入 E2E（如 Playwright/Cypress），会依赖真实后端。若因外部依赖不稳定导致失败，将在 README 说明原因与替代方案。

- 覆盖率报告：
  - 通过 v8 生成，默认输出在 `frontend/coverage`（包含 `lcov` 与 `html`）。
  - 当前阈值（gate）：`lines/statements/functions >= 50%`，`branches >= 40%`（见 `vite.config.js`）。
  - 当前一次测试示例（可能随提交变化）：
    - 总体：Lines ~14.15%，Branches ~70.18%，Functions ~52.74%，Statements ~14.15%
    - 关键模块：
      - `api.js` Lines ~59.73%
      - `ProtectedRoute.jsx` Lines 100%
      - `UserContext.jsx` Lines ~84.05%
      - `DataPreviewTable.jsx` Lines ~83.9%
      - `Login.jsx` Lines ~46.21%
  - 可在 `frontend/coverage/index.html` 打开 HTML 覆盖率报告并截图纳入安装/测试 PDF。

### E2E（可选）
- 若后续引入 E2E（建议 Playwright/Cypress），可提供：
  - Docker 化运行脚本（临时 node 镜像安装 + 执行）
  - 与后端联动的端到端用例（鉴权、上传、预测、历史）
- 如暂不做 E2E，请在提交 PDF/README 说明原因（CI 资源或时间限制）与替代验证方式（端到端手测步骤、后端 mock）。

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
  - "3001:80"  # Change to available port
```

### Database Issues
1. Check service health: `docker-compose ps`
2. View logs: `docker-compose logs db backend`
3. Verify environment variables

### API Connection Issues
1. Ensure backend is running: `docker-compose logs backend`
2. Check `VITE_API_URL` configuration
3. Verify CORS settings

## Development Status

### ✅ Completed
- Full-stack architecture with React frontend and FastAPI backend
- User authentication with JWT security
- File upload system with CSV/Excel support
- Advanced data preprocessing with parallel processing
- Docker containerisation with development/production environments
- Database design with PostgreSQL and migrations
- API documentation and testing framework
- Real-time data streaming with Kafka
- Machine Learning model (TFT) for IAQ predictions
- Vector database integration with Qdrant
- Natural language to SQL conversion
- Automated ETL pipeline

### 🚧 In Progress
- Enhanced LLM integration for conversational analytics
- Frontend UI/UX improvements
- Performance optimization for large datasets

### 📋 Planned
- Multi-tenant support
- Advanced visualization dashboard
- Mobile application
- Cloud deployment optimization

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `docker-compose up --build`
5. Submit a pull request

## License

This project is developed as part of a capstone project at UNSW Sydney.
