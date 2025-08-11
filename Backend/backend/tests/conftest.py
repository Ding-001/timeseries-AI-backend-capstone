"""
Test configuration and fixtures for the backend test suite.
"""

import pytest
import os
from unittest.mock import Mock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import User


@pytest.fixture
def mock_user():
    """Create a mock user for testing"""
    user = Mock(spec=User)
    user.id = 1
    user.email = "test@example.com"
    user.full_name = "Test User"
    user.is_active = True
    return user


@pytest.fixture
def mock_db_session():
    """Create a mock database session"""
    session = Mock()
    return session


@pytest.fixture
def sample_iaq_data():
    """Sample IAQ data for testing"""
    return [
        {
            "id": 1,
            "timeslot": "2025-01-15T10:00:00Z",
            "space_identifier": "K-C27-101", 
            "metric": "CO2",
            "value": 450.5
        },
        {
            "id": 2,
            "timeslot": "2025-01-15T10:00:00Z",
            "space_identifier": "K-C27-101",
            "metric": "Temp1", 
            "value": 22.3
        },
        {
            "id": 3,
            "timeslot": "2025-01-15T10:00:00Z",
            "space_identifier": "K-C27-101",
            "metric": "Humidity",
            "value": 45.2
        }
    ]


@pytest.fixture
def sample_conversation_history():
    """Sample conversation history for testing"""
    history = []
    for i in range(3):
        msg = Mock()
        msg.question = f"Test question {i+1}"
        msg.answer = f"Test answer {i+1}" 
        msg.created_at.isoformat.return_value = f"2025-01-15T10:{i}0:00"
        history.append(msg)
    return history


@pytest.fixture(autouse=True)
def setup_test_environment():
    """Set up test environment variables"""
    test_env_vars = {
        "OPENAI_API_KEY": "test-openai-key",
        "POSTGRES_SERVER": "localhost",
        "POSTGRES_PORT": "5432",
        "POSTGRES_USER": "test_user", 
        "POSTGRES_PASSWORD": "test_password",
        "POSTGRES_DB": "test_database"
    }
    
    # Store original values
    original_values = {}
    for key, value in test_env_vars.items():
        original_values[key] = os.environ.get(key)
        os.environ[key] = value
    
    yield
    
    # Restore original values
    for key, original_value in original_values.items():
        if original_value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = original_value


@pytest.fixture
def openai_response_mock():
    """Factory fixture for creating OpenAI response mocks"""
    def _create_response(content, model="gpt-4o"):
        response = Mock()
        response.choices = [Mock()]
        response.choices[0].message.content = content
        response.model = model
        return response
    return _create_response


@pytest.fixture
def sql_execution_mock():
    """Factory fixture for creating SQL execution mocks"""
    def _create_execution_result(data):
        return data if data is not None else []
    return _create_execution_result


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "unit: mark test as unit test" 
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )