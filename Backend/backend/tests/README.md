# Backend Tests

This directory contains comprehensive test suites for the backend application, covering API endpoints, business logic, data models, and integrations.

## Test Structure

### Core Functionality Tests

- `test_api.py` - Basic API endpoint availability and authentication
- `test_crud.py` - Database CRUD operations for all models
- `test_models.py` - Data model validation and constraints

### Business Logic Tests

- `test_classify_intent.py` - Intent classification for user questions
- `test_generate_sql.py` - SQL query generation from natural language
- `test_execute_sql.py` - SQL execution and result formatting
- `test_predict_with_data.py` - Prediction functionality with historical data
- `test_rag_retrieve.py` - RAG (Retrieval-Augmented Generation) system

### API Integration Tests

- `test_question_api.py` - Question processing and response generation
- `test_users.py` - User management and authentication endpoints
- `test_login.py` - Authentication flow and security
- `test_history.py` - Chat history management
- `test_data_upload.py` - File upload and data processing
- `test_realtime_forecast.py` - Real-time forecasting endpoints

## Running Tests

### Prerequisites

1. Ensure Docker is running on your system
2. Navigate to the Backend directory:

```bash
cd Backend
```

### Full Test Suite

```bash
./test.sh
```

This script will:

- Start the backend service using Docker Compose
- Run the complete test suite in the containerized environment
- Display test results and coverage information

### Individual Test Files

To run specific test files, use Docker Compose exec:

```bash
# Run specific test file
docker-compose exec backend pytest tests/test_models.py -v
docker-compose exec backend pytest tests/test_crud.py -v
```

### Test Categories

```bash
# Run only API tests
docker-compose exec backend pytest tests/test_*api*.py -v

# Run only model tests
docker-compose exec backend pytest tests/test_models.py tests/test_crud.py -v

# Run with coverage
docker-compose exec backend pytest --cov=app tests/
```

## Test Configuration

- Tests use mock objects to isolate units under test
- Database operations are mocked to avoid side effects
- External API calls (OpenAI, Qdrant) are mocked in test environment
- Authentication is mocked for protected endpoint testing

## Test Environment

The test environment automatically:

- Uses mock configurations for external services
- Bypasses real database connections
- Provides fake authentication tokens
- Isolates test runs from production data

## Coverage Areas

### Data Layer

- Model validation and constraints
- CRUD operations with proper error handling
- Database relationship integrity

### Business Logic

- Intent classification accuracy
- SQL generation from natural language queries
- Prediction algorithms with historical data
- RAG system retrieval and context building

### API Layer

- Endpoint availability and HTTP status codes
- Request/response validation
- Authentication and authorization
- Error handling and edge cases

### Integration

- End-to-end question processing workflow
- File upload and data transformation
- Real-time prediction pipeline
- Chat history persistence

## Test Best Practices

1. Each test is independent and can run in isolation
2. Mock external dependencies to ensure reliable results
3. Test both success and failure scenarios
4. Validate input/output data types and constraints
5. Cover edge cases and error conditions

## Troubleshooting

### Common Issues

- Docker not running: Ensure Docker Desktop is started
- Container not found: Run `docker-compose up -d` in Backend directory first
- Import errors: Check that all required modules are installed in container
- Authentication failures: Verify mock configurations are correct
- Database errors: Ensure test database is properly configured
- Timeout issues: Check external service mocks are working
- Permission errors: Ensure proper file permissions for Docker volumes

### Debug Mode

```bash
docker-compose exec backend pytest tests/test_file.py::test_function -v -s
```

### Failed Test Analysis

```bash
docker-compose exec backend pytest --tb=long tests/
```
