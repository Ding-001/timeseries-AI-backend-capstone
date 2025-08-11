# Backend Tests

## Start

```bash
cd Backend
./test.sh
```

## Test Coverage

### Core Modules (86 Tests)

| Module                | File                        | Status              |
| --------------------- | --------------------------- | ------------------- |
| Intent Classification | `test_classify_intent.py`   | Fully mocked        |
| SQL Generation        | `test_generate_sql.py`      | Fully mocked        |
| SQL Execution         | `test_execute_sql.py`       | Fully mocked        |
| Data Prediction       | `test_predict_with_data.py` | Fully mocked        |
| Question API          | `test_question_api.py`      | Fully mocked        |
| Forecast API          | `test_realtime_forecast.py` | Route testing       |
| General API           | `test_api.py`               | Endpoint validation |

## Mock Strategy

- **OpenAI API**: 100% mocked, zero API consumption
- **Database**: AsyncMock, no real connections
- **Authentication**: FastAPI dependency override
- **External services**: Completely isolated

## Test Results

```
86 passed, 6 warnings
- 0 failed
- 0 skipped
- 100% mocked
```

Warnings are from third-party libraries and can be safely ignored.

## Running Specific Tests

```bash
# Single test file
docker exec capstone-project-25t2-9900-f16a-bread2-backend-1 python -m pytest tests/test_classify_intent.py -v

# With detailed output
docker exec capstone-project-25t2-9900-f16a-bread2-backend-1 python -m pytest tests/ --tb=long

# Coverage report
docker exec capstone-project-25t2-9900-f16a-bread2-backend-1 python -m pytest tests/ --cov=app
```

## Requirements

- Docker Compose running (`docker compose up -d`)
- Backend container healthy
- No real API keys or database connections needed
