# Building Sensor Data Analysis with Conversational AI - Create by Team Code Dance

[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=19724772&assignment_repo_type=AssignmentRepo)

A modern web application that democratises building sensor data analytics through conversational AI, enabling building managers to upload sensor data (CO2, temperature, humidity) and receive data-driven insights through natural language queries.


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

### 🚧 Planned Features
- LLM integration for natural language querying
- Advanced forecasting algorithms
- Real-time data streaming
- Enhanced visualisation and analytics

## Tech Stack

**Frontend**: React, Vite, Tailwind CSS, React Router  
**Backend**: FastAPI, SQLAlchemy, PostgreSQL, Pandas  
**DevOps**: Docker, Docker Compose, Nginx, Traefik  
**Tools**: Adminer, MailCatcher, Pytest, Ruff

## Project Structure

```
capstone-project-25t2-9900-f16a-bread2/
├── Frontend/                    # React application
│   ├── src/
│   │   ├── App.jsx             # Main component
│   │   ├── Login.jsx           # Authentication
│   │   ├── UploadData.jsx      # File upload
│   │   ├── AskQuestion.jsx     # Query interface
│   │   ├── Result.jsx          # Results display
│   │   └── ...
│   └── package.json
├── Backend/                     # FastAPI backend
│   ├── backend/
│   │   ├── app/
│   │   │   ├── api/routes/     # API endpoints
│   │   │   ├── core/           # Configuration
│   │   │   ├── models.py       # Database models
│   │   │   └── ...
│   │   ├── preprocess/         # Data processing
│   │   └── pyproject.toml
│   └── docker-compose.yml
└── docker-compose.yml          # Main orchestration
```

## Docker Services

### Frontend
- **Development**: Vite dev server with hot reload (port 5173)
- **Production**: Nginx with gzip compression and caching (port 3000)

### Backend
- **FastAPI** application with automatic API documentation
- **Health checks** at `/api/v1/utils/health-check/`
- **File upload** and processing endpoints

### Database
- **PostgreSQL 17** with persistent data volumes
- **Adminer** web interface for database management

### Development Tools
- **MailCatcher** for email debugging during development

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

### 🚧 In Progress
- LLM integration for natural language processing
- Advanced time-series analysis algorithms
- Frontend-backend integration optimisation

### 📋 Planned
- Real-time sensor data streaming
- Building performance forecasting models
- Production deployment optimisation
- Comprehensive analytics dashboard

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `docker-compose up --build`
5. Submit a pull request

## License

This project is developed as part of a capstone project at UNSW Sydney.
