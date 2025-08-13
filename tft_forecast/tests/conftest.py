"""
pytest configuration file
Setup test environment and shared fixtures
"""

import sys
import os
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Add project root directory to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Set environment variable to test mode
os.environ['TESTING'] = 'true'

@pytest.fixture
def sample_data():
    """Create sample data for testing"""
    np.random.seed(42)
    
    # Create 30 days of test data
    start_date = datetime(2025, 1, 1)
    dates = pd.date_range(start=start_date, periods=1440, freq='30min')  # 30 days of data
    
    data = pd.DataFrame({
        'timeslot': dates,
        'space_identifier': np.random.choice(['Room1', 'Room2', 'Room3'], size=len(dates)),
        'co2': np.random.normal(600, 100, size=len(dates)),
        'temperature': np.random.normal(22, 2, size=len(dates)),
        'humidity': np.random.normal(50, 10, size=len(dates)),
        'occupancy': np.random.uniform(0, 10, size=len(dates)),
        'hour': dates.hour,
        'minute': dates.minute,
        'day_of_week': dates.dayofweek,
        'is_weekend': (dates.dayofweek >= 5).astype(int),
        'outdoor_temperature': np.random.normal(20, 5, size=len(dates)),
        'outdoor_humidity': np.random.normal(60, 15, size=len(dates)),
        'level': np.random.choice([1, 2, 3], size=len(dates)),
        'building_identifier': 'Building1',
        'time_idx': np.arange(len(dates))
    })
    
    return data

@pytest.fixture
def mock_db_config():
    """Mock database configuration"""
    return {
        'host': 'localhost',
        'port': 5432,
        'database': 'test_db',
        'user': 'test_user',
        'password': 'test_password',
        'table_name': 'test_iaq_wide_v2',
        'prediction_table': 'test_predictions'
    }

@pytest.fixture
def sample_predictions():
    """Create sample prediction data"""
    np.random.seed(42)
    
    start_date = datetime.now()
    dates = pd.date_range(start=start_date, periods=720, freq='H')  # 30 days prediction
    
    predictions = pd.DataFrame({
        'timestamp': dates,
        'room_id': np.repeat(['Room1', 'Room2', 'Room3'], 240),
        'co2': np.random.normal(600, 50, size=len(dates)),
        'temperature': np.random.normal(22, 1, size=len(dates)),
        'humidity': np.random.normal(50, 5, size=len(dates)),
        'occupancy': np.random.uniform(0, 5, size=len(dates))
    })
    
    return predictions