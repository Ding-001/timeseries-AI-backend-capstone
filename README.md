# Code Dance - Building Sensor Data Analysis with Conversational AI

[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=19724772&assignment_repo_type=AssignmentRepo)

A web application that democratises building sensor data analytics through conversational AI, allowing Building Managers to upload sensor data (CO2, temperature, humidity) and ask natural language questions to receive accurate, data-driven insights and forecasting results.

## Project Overview

This project develops a responsive web application that allows Building Managers to upload building sensor data (CO2, temperature, humidity, etc.) and quickly obtain business forecasting and analysis results through natural language queries. The system integrates Data Cruiser's forecasting API and LLM model interfaces, providing intuitive data trend charts and textual explanations. The backend provides comprehensive data preprocessing capabilities including intelligent data splitting by floors and rooms, multi-process parallel processing, and format conversion (Excel → CSV → Parquet).

### Client
- **Alicia Dudek** (CEO, DataCruiser)
- **Co-Supervisors**: Flora Salim (CTO, UNSW Professor), Hao Xue (Chief Engineer, UNSW Lecturer)

### Team Members
- **Jingfei Chen** (z5521668) - Team Leader, AI Developer
- **Haotian Deng** (z5449610) - Project Owner, Backend Developer
- **Shengyi Ding** (z5453739) - Backend Developer
- **Zizhen Liu** (z5237506) - Frontend Developer
- **Ciayi Chang** (z5467129) - Frontend Developer
- **Yuchen Bian** (z5468765) - AI Developer

## Features

### ✅ Current Implementation

#### Frontend Features
- **User Authentication System** - Login and registration functionality
- **Data Upload Interface** - Support for CSV/Excel file uploads with time-series data
- **Conversational Query Interface** - Natural language question input with animated UI
- **Results Display** - Interactive results presentation with follow-up questioning
- **User Settings Management** - Personalised user preferences
- **Responsive Design** - Modern UI with dark/light mode support
- **Real-time Animations** - Smooth transitions and loading states

#### Backend Features
- **Building Sensor Data Processing** - Specialised system for CO2, temperature, humidity sensor data
- **RESTful API System** - FastAPI-based backend with comprehensive endpoints
- **User Authentication & Authorisation** - JWT-based security with user management
- **Advanced Data Upload & Processing** - Support for CSV/Excel files with intelligent validation
- **Smart Data Preprocessing** - Multi-process parallel processing with intelligent splitting by floors/rooms
- **Data Format Conversion** - Complete pipeline: Excel → CSV → Parquet
- **Database Management** - PostgreSQL with SQLAlchemy ORM and Alembic migrations
- **Containerised Deployment** - Docker and Docker Compose with Traefik proxy
- **API Documentation** - Automatic OpenAPI/Swagger documentation with health checks

### 🚧 Planned Features
- LLM integration for natural language processing
- Advanced forecasting algorithms and statistical analysis
- Real-time data streaming capabilities
- API data enrichment (weather, calendar events)
- Production deployment optimisation

## Tech Stack

### Frontend
- **React** + **Vite** - Modern development setup
- **Tailwind CSS** - Utility-first CSS framework
- **React Router** - Client-side routing
- **Papa Parse** - CSV file parsing
- **React Context** - State management

### Backend
- **FastAPI** - Modern, fast Python web framework
- **SQLAlchemy** + **SQLModel** - Python ORM and data validation
- **PostgreSQL** - Primary database
- **Pydantic** - Data validation and serialisation
- **Pandas** + **OpenPyXL** - Data processing and Excel handling
- **JWT** - Authentication and authorisation
- **Alembic** - Database migrations
- **Docker** + **Docker Compose** - Containerisation and orchestration

### DevOps & Tools
- **Traefik** - Reverse proxy and load balancer
- **Adminer** - Database administration interface
- **Pytest** - Testing framework
- **Ruff** + **MyPy** - Code linting and type checking

## Getting Started

> 📖 **For detailed backend documentation and API reference, see [Backend README](./Backend/README.md)**

### Prerequisites
- **Node.js** (v14 or higher)
- **Python** (3.10+)
- **Docker** & **Docker Compose**
- **PostgreSQL** (17+) - if running locally

### Quick Start with Docker (Recommended)

1. **Clone the repository:**
   ```bash
   git clone [repository-url]
   cd capstone-project-25t2-9900-f16a-bread2
   ```

2. **Setup Backend Environment:**
   ```bash
   cd Backend
   cp .env.example .env
   # Edit .env file with your database credentials and configurations
   ```

3. **Start all services with Docker Compose:**
   ```bash
   docker-compose up -d
   ```

4. **Start Frontend Development Server:**
   ```bash
   cd ../Frontend
   npm install
   npm run dev
   ```

5. **Access the application:**
   - Frontend: `http://localhost:5173`
   - Backend API: `http://localhost:8000`
   - API Documentation: `http://localhost:8000/docs`
   - Database Admin: `http://localhost:8080` (Adminer)

### Manual Installation

#### Frontend Setup
1. **Navigate to frontend folder:**
   ```bash
   cd Frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Start development server:**
   ```bash
   npm run dev
   ```

#### Backend Setup
1. **Navigate to backend folder:**
   ```bash
   cd Backend/backend
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -e .
   ```

3. **Setup PostgreSQL database:**
   ```bash
   # Start PostgreSQL (if using Docker)
   docker-compose up -d db
   ```

4. **Run database migrations:**
   ```bash
   alembic upgrade head
   ```

5. **Start backend server:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## Project Structure

```
capstone-project-25t2-9900-f16a-bread2/
├── Frontend/                    # React frontend application
│   ├── src/
│   │   ├── App.jsx             # Main application component
│   │   ├── Login.jsx           # Authentication interface
│   │   ├── UploadData.jsx      # Data upload functionality
│   │   ├── AskQuestion.jsx     # Conversational query interface
│   │   ├── Result.jsx          # Results display and visualisation
│   │   ├── UserSetting.jsx     # User preferences management
│   │   ├── Sidebar.jsx         # Navigation sidebar
│   │   ├── UserContext.jsx     # Global state management
│   │   └── assets/             # Static assets
│   ├── package.json            # Frontend dependencies
│   └── vite.config.js          # Vite configuration
├── Backend/                     # FastAPI backend system
│   ├── backend/
│   │   ├── app/
│   │   │   ├── api/
│   │   │   │   ├── routes/
│   │   │   │   │   ├── data_upload.py    # Data upload endpoints
│   │   │   │   │   ├── login.py          # Authentication endpoints
│   │   │   │   │   ├── users.py          # User management endpoints
│   │   │   │   │   └── utils.py          # Utility endpoints
│   │   │   │   └── main.py               # API router configuration
│   │   │   ├── core/
│   │   │   │   ├── config.py             # Application configuration
│   │   │   │   ├── security.py           # Security and JWT handling
│   │   │   │   └── db.py                 # Database configuration
│   │   │   ├── models.py                 # SQLAlchemy database models
│   │   │   ├── crud.py                   # Database CRUD operations
│   │   │   └── utils.py                  # General utilities
│   │   ├── preprocess/                   # Data preprocessing module
│   │   │   ├── main.py                   # Main processing pipeline
│   │   │   ├── clean.py                  # Data cleaning functions
│   │   │   ├── split.py                  # Data splitting utilities
│   │   │   └── timeslot.py               # Time processing functions
│   │   ├── alembic/                      # Database migrations
│   │   ├── pyproject.toml                # Python dependencies
│   │   └── Dockerfile                    # Docker configuration
│   ├── docker-compose.yml                # Multi-service Docker setup
│   └── README.md                         # Backend documentation
└── README.md                            # Project documentation
```

## Core Functionality

### 1. Building Sensor Data Ingestion & Processing
- **File Upload**: Support for CSV and Excel building sensor datasets (CO2, temperature, humidity)
- **Data Validation**: Automatic validation and type checking of sensor data with quality assessment
- **Intelligent Preprocessing**: Multi-process parallel data processing with smart splitting by floors/rooms
- **Format Conversion**: Complete data pipeline from Excel → CSV → Parquet formats
- **Data Storage**: Structured storage in PostgreSQL with proper indexing and relationships

### 2. User Management & Security
- **Authentication**: JWT-based login and registration system
- **Authorisation**: Role-based access control for data and features
- **Password Management**: Secure password hashing and reset functionality
- **Session Management**: Token-based session handling

### 3. API & Database Architecture
- **RESTful APIs**: Comprehensive endpoints for all application features
- **Database Design**: Normalised schema with proper relationships and constraints
- **Migration System**: Version-controlled database schema management
- **Health Monitoring**: Built-in health checks and monitoring endpoints

### 4. Natural Language Querying (Planned)
- Ask questions about building sensor trends, patterns, and future projections
- Examples:
  - "What are the CO2 levels trends on Floor 3 over the past 3 months?"
  - "Will Room 101's temperature exceed 25°C threshold next week?"
  - "Show me seasonal humidity patterns in the East Wing"
  - "Compare air quality between different floors"

### 5. Intelligent Responses (Planned)
- Clear, plain-English responses using LLM outputs
- Statistical confidence intervals
- Visual data representations and charts

## API Endpoints

### Authentication
- `POST /api/v1/login/access-token` - User login
- `POST /api/v1/signup` - User registration
- `POST /api/v1/password-recovery/{email}` - Password recovery

### Data Management
- `POST /api/v1/data/upload/sensor-data` - Upload building sensor data files (CSV/Excel)
- `GET /api/v1/data/` - Retrieve processed sensor data
- `GET /api/v1/utils/health-check/` - System health monitoring

### User Management
- `GET /api/v1/users/me` - Get current user information
- `PUT /api/v1/users/me` - Update user profile



## Development Status

### ✅ Completed
- Full-stack application architecture for building sensor data analysis
- Frontend UI/UX implementation with responsive design
- Backend API development with FastAPI specialised for sensor data
- User authentication and authorisation system with JWT
- Database design and implementation with PostgreSQL
- Advanced data preprocessing pipeline with intelligent floor/room splitting
- Multi-process parallel data processing (Excel → CSV → Parquet)
- Docker containerisation with Traefik proxy and Adminer database interface
- Comprehensive API documentation and testing framework
- Health monitoring and data validation systems

### 🚧 In Progress
- LLM integration for natural language processing of building sensor queries
- Advanced time-series analysis algorithms for sensor data forecasting
- Frontend-backend integration optimisation
- Production deployment configuration and scaling

### 📋 Planned
- Real-time sensor data streaming capabilities
- Advanced building performance forecasting models
- API data enrichment (weather data integration, maintenance schedules)
- Building-specific analytics (energy efficiency, air quality optimisation)
- Comprehensive user testing with building managers
- Performance optimisation and multi-building scaling

## Development Commands

### Backend Development
```bash
# Start development environment
cd Backend
docker-compose up -d

# Run tests
cd backend
pytest

# Create database migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Lint and format code
ruff check .
mypy .
```

### Frontend Development
```bash
# Start development server
cd Frontend
npm run dev

# Build for production
npm run build

# Run tests
npm test
```

## Collaboration

This project is developed in collaboration with:
- **DataCruiser engineers** - Technical guidance and domain expertise
- **Real SME stakeholders** - Validation and feedback
- **UNSW supervisors** - Academic oversight and support

## Expected Deliverables

- ✅ User Experience storyboards and documentation
- ✅ Technical design diagrams
- ✅ Full-stack functional web app prototype (UI + backend)
- 🚧 LLM integration with forecasting outputs
- 🚧 Technical documentation
- 📋 Deployment and user instructions
- 📋 Final presentation/demo with SME feedback

## Contributing (Git Workflow)

### Initial Setup
1. Clone the project (`git clone git@…/<your-org>/<project>.git`)
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Add changed files (`git add <file>` or `git add .` for all files)
4. Commit your changes (`git commit -m 'Add some feature...'`)
5. Push to the branch (`git push origin feature/your-feature`)
6. Open a Pull Request

### After Main Branch Updates
1. Switch to main and pull latest (`git checkout main` && `git pull origin main`)
2. Switch back to your branch (`git checkout feature/your-feature`)
3. Merge updates from main (`git merge main`)
4. Resolve any conflicts and commit
5. Push to your branch (`git push origin feature/your-feature`)
6. Open a Pull Request

## License

This project is developed as part of COMP9900 capstone project in collaboration with DataCruiser.

---

**Note**: This is an active development project with continuous updates and improvements.
