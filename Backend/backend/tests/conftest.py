"""
test configuration and fixtures
"""

import pytest
import os
from unittest.mock import Mock
from app.models import User


@pytest.fixture
def mock_user():
    """create a mock user for testing"""
    user = Mock(spec=User)
    user.id = 1
    user.email = "test@example.com"
    user.full_name = "Test User"
    user.is_active = True
    return user


@pytest.fixture
def mock_db_session():
    """create a mock database session"""
    session = Mock()
    return session


@pytest.fixture
def sample_iaq_data():
    """sample IAQ data for testing"""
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
    """sample conversation history for testing"""
    history = []
    for i in range(3):
        msg = Mock()
        msg.question = f"Test question {i+1}"
        msg.answer = f"Test answer {i+1}"
        msg.created_at.isoformat.return_value = f"2025-01-15T10:{i}0:00"
        history.append(msg)
    return history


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
