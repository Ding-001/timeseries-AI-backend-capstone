"""
Test configuration and fixtures for big data tests
"""
import pytest
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


@pytest.fixture(scope="session")
def test_data_dir():
    """Fixture providing test data directory path"""
    return os.path.join(os.path.dirname(__file__), "test_data")


@pytest.fixture(scope="session") 
def sample_csv_data():
    """Fixture providing sample CSV data for testing"""
    return "timeslot,space_identifier,metric,value\n2024-01-01 00:00:00,room1,CO2,400\n2024-01-01 00:15:00,room1,CO2,420\n"


@pytest.fixture
def mock_docker_environment(monkeypatch):
    """Mock Docker environment variables"""
    monkeypatch.setenv("HADOOP_CONF_DIR", "/tmp/hadoop")
    monkeypatch.setenv("HIVE_HOME", "/tmp/hive")
    return True


@pytest.fixture
def temp_test_file(tmp_path, sample_csv_data):
    """Create temporary test file with sample data"""
    test_file = tmp_path / "test_data.csv"
    test_file.write_text(sample_csv_data)
    return str(test_file)