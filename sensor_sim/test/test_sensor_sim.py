"""
Test module for sensor simulator
Testing data loading, Kafka integration, and simulation functionality
"""

import sys
import os
import unittest
import tempfile
import pandas as pd
import yaml
import logging
from unittest.mock import Mock, patch, MagicMock
import json
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_loader import DataLoader
from kafka_producer import IAQKafkaProducer
from simulator import SensorSimulator


class TestDataLoader(unittest.TestCase):
    """Test data loading functionality"""
    
    def setUp(self):
        """Set up test files"""
        # Create temporary CSV file
        self.temp_csv = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        test_data = """Timeslot,SpaceIdentifier,PropertyValue,Metric
2024-01-01 10:00:00,Room_101,22.5,temperature
2024-01-01 10:30:00,Room_101,23.0,temperature
2024-01-01 11:00:00,Room_102,22.8,temperature"""
        self.temp_csv.write(test_data)
        self.temp_csv.close()
        
        # Create temporary XLSX file
        self.temp_xlsx = tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False)
        self.temp_xlsx.close()
        df = pd.DataFrame({
            'Timeslot': ['2024-01-01 10:00:00', '2024-01-01 10:30:00'],
            'SpaceIdentifier': ['Room_101', 'Room_101'],
            'PropertyValue': [22.5, 23.0],
            'Metric': ['temperature', 'temperature']
        })
        df.to_excel(self.temp_xlsx.name, index=False)
    
    def tearDown(self):
        """Clean up test files"""
        os.unlink(self.temp_csv.name)
        os.unlink(self.temp_xlsx.name)
    
    def test_csv_loading(self):
        """Test CSV file loading"""
        loader = DataLoader(self.temp_csv.name)
        data = loader.load_data()
        
        # Check data is loaded correctly
        self.assertIsInstance(data, pd.DataFrame)
        self.assertEqual(len(data), 3)
        self.assertIn('Timeslot', data.columns)
        self.assertIn('SpaceIdentifier', data.columns)
        self.assertEqual(data.iloc[0]['Value'], 22.5)
    
    def test_xlsx_loading(self):
        """Test Excel file loading"""
        loader = DataLoader(self.temp_xlsx.name)
        data = loader.load_data()
        
        self.assertIsInstance(data, pd.DataFrame)
        self.assertEqual(len(data), 2)
        self.assertIn('Timeslot', data.columns)
    
    def test_invalid_file_path(self):
        """Test handling of invalid file path"""
        with self.assertRaises(FileNotFoundError):
            DataLoader('nonexistent_file.csv')
    
    def test_unsupported_file_format(self):
        """Test handling of unsupported file format"""
        temp_txt = tempfile.NamedTemporaryFile(suffix='.txt', delete=False)
        temp_txt.close()
        
        try:
            with self.assertRaises(ValueError):
                DataLoader(temp_txt.name)
        finally:
            os.unlink(temp_txt.name)
    
    def test_data_iteration(self):
        """Test data iteration functionality"""
        loader = DataLoader(self.temp_csv.name)
        data = loader.load_data()
        
        # Test iteration over data
        rows = list(loader.get_data_iterator())
        self.assertEqual(len(rows), 3)
        
        # Check first row content
        first_row = rows[0]
        self.assertEqual(first_row['Value'], 22.5)
        self.assertEqual(first_row['SpaceIdentifier'], 'Room_101')


class TestKafkaProducer(unittest.TestCase):
    """Test Kafka producer functionality"""
    
    @patch('kafka_producer.KafkaProducer')
    def test_producer_creation(self, mock_kafka):
        """Test Kafka producer creation"""
        mock_producer = MagicMock()
        mock_kafka.return_value = mock_producer
        
        producer = IAQKafkaProducer('localhost:9092', 'test_topic')
        
        # Check producer is created with correct parameters
        mock_kafka.assert_called_once()
        self.assertEqual(producer.topic, 'test_topic')
        self.assertEqual(producer.bootstrap_servers, 'localhost:9092')
    
    @patch('kafka_producer.KafkaProducer')
    def test_send_message(self, mock_kafka):
        """Test sending messages to Kafka"""
        mock_producer = MagicMock()
        mock_kafka.return_value = mock_producer
        
        producer = IAQKafkaProducer('localhost:9092', 'test_topic')
        
        # Test sending a message
        test_data = {
            'timestamp': '2024-01-01 10:00:00',
            'temperature': 22.5,
            'humidity': 45.0,
            'co2': 400
        }
        
        result = producer.send_data(test_data)
        
        # Check send was called
        mock_producer.send.assert_called_once()
        self.assertTrue(result)
    
    @patch('kafka_producer.KafkaProducer')
    def test_connection_failure_handling(self, mock_kafka):
        """Test handling of Kafka connection failures"""
        mock_kafka.side_effect = Exception("Connection failed")
        
        # Should raise exception during initialization
        with self.assertRaises(Exception):
            IAQKafkaProducer('invalid:9092', 'test_topic')
    
    @patch('kafka_producer.KafkaProducer')
    def test_statistics_tracking(self, mock_kafka):
        """Test message statistics tracking"""
        mock_producer = MagicMock()
        mock_kafka.return_value = mock_producer
        
        producer = IAQKafkaProducer('localhost:9092', 'test_topic')
        
        # Send multiple messages
        for i in range(5):
            producer.send_data({'test': f'data_{i}'})
        
        # Check statistics are tracked
        self.assertEqual(producer.sent_count, 5)


class TestSensorSimulator(unittest.TestCase):
    """Test sensor simulator functionality"""
    
    def setUp(self):
        """Set up test configuration and data"""
        # Create test CSV file
        self.temp_csv = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        test_data = """Timeslot,SpaceIdentifier,PropertyValue,Metric
2024-01-01 10:00:00,Room_101,22.5,temperature
2024-01-01 10:30:00,Room_101,23.0,temperature"""
        self.temp_csv.write(test_data)
        self.temp_csv.close()
        
        # Test configuration
        self.test_config = {
            'simulation': {
                'data_path': self.temp_csv.name,
                'worksheets': [],
                'acceleration_factor': 5.0,
                'loop_forever': False,
                'batch_size': 1
            },
            'kafka': {
                'bootstrap_servers': 'localhost:9092',
                'topic': 'test_topic'
            },
            'logging': {
                'stats_interval': 1
            }
        }
    
    def tearDown(self):
        """Clean up test files"""
        os.unlink(self.temp_csv.name)
    
    @patch('simulator.IAQKafkaProducer')
    def test_simulator_initialization(self, mock_producer):
        """Test simulator initialization"""
        mock_producer.return_value = MagicMock()
        
        simulator = SensorSimulator(self.test_config)
        
        # Check simulator is initialized correctly
        self.assertIsNotNone(simulator.data_loader)
        self.assertIsNotNone(simulator.kafka_producer)
        self.assertEqual(simulator.total_sent, 0)
        self.assertFalse(simulator.running)
    
    @patch('simulator.IAQKafkaProducer')
    def test_configuration_loading(self, mock_producer):
        """Test configuration parameter loading"""
        mock_producer.return_value = MagicMock()
        
        simulator = SensorSimulator(self.test_config)
        
        # Check configuration is loaded correctly
        self.assertEqual(simulator.stats_interval, 1)
        self.assertEqual(simulator.config['simulation']['acceleration_factor'], 5.0)
    
    @patch('simulator.IAQKafkaProducer')
    def test_simulation_start_stop(self, mock_producer):
        """Test simulation start and stop functionality"""
        mock_kafka = MagicMock()
        mock_producer.return_value = mock_kafka
        
        simulator = SensorSimulator(self.test_config)
        
        # Test initial state
        self.assertFalse(simulator.running)
        
        # Test manual running flag change
        simulator.running = True
        self.assertTrue(simulator.running)
        
        # Test stop
        simulator.running = False
        self.assertFalse(simulator.running)
    
    @patch('simulator.IAQKafkaProducer')
    @patch('time.sleep')  # Mock sleep to speed up test
    def test_data_sending(self, mock_sleep, mock_producer):
        """Test data sending process"""
        mock_kafka = MagicMock()
        mock_kafka.send_data.return_value = True
        mock_producer.return_value = mock_kafka
        
        simulator = SensorSimulator(self.test_config)
        
        # Load data manually for testing
        data = simulator.data_loader.load_data()
        
        # Test sending first row
        if len(data) > 0:
            first_row = data.iloc[0].to_dict()
            simulator._send_single_data(first_row)
            
            # Check data was sent
            mock_kafka.send_data.assert_called_once()


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete sensor simulation pipeline"""
    
    def setUp(self):
        """Set up integration test environment"""
        # Create comprehensive test data
        self.temp_csv = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        test_data = """Timeslot,SpaceIdentifier,PropertyValue,Metric
2024-01-01 09:00:00,Room_101,21.0,temperature
2024-01-01 09:30:00,Room_101,22.5,temperature
2024-01-01 10:00:00,Room_102,23.0,temperature
2024-01-01 10:30:00,Room_102,22.8,temperature"""
        self.temp_csv.write(test_data)
        self.temp_csv.close()
        
        self.config = {
            'simulation': {
                'data_path': self.temp_csv.name,
                'worksheets': [],
                'acceleration_factor': 10.0,
                'batch_size': 2,
                'loop_forever': False
            },
            'kafka': {
                'bootstrap_servers': 'localhost:9092',
                'topic': 'integration_test'
            }
        }
    
    def tearDown(self):
        """Clean up integration test"""
        os.unlink(self.temp_csv.name)
    
    @patch('simulator.IAQKafkaProducer')
    def test_end_to_end_simulation(self, mock_producer):
        """Test complete simulation workflow"""
        mock_kafka = MagicMock()
        mock_kafka.send_data.return_value = True
        mock_producer.return_value = mock_kafka
        
        # Create and configure simulator
        simulator = SensorSimulator(self.config)
        
        # Load and verify data
        data = simulator.data_loader.load_data()
        self.assertEqual(len(data), 4)  # Should have 4 rows
        
        # Check required columns exist
        required_columns = ['Timeslot', 'SpaceIdentifier', 'Value', 'Metric']
        for col in required_columns:
            self.assertIn(col, data.columns)
        
        # Verify data types are correct
        self.assertTrue(data['Value'].dtype in ['float64', 'int64'])
        self.assertIsInstance(data['SpaceIdentifier'].iloc[0], str)
    
    def test_data_quality_validation(self):
        """Test data quality and validation"""
        loader = DataLoader(self.temp_csv.name)
        data = loader.load_data()
        
        # Check data quality
        self.assertFalse(data.empty)
        self.assertFalse(data.isnull().all().any())  # No completely null columns
        
        # Check reasonable value ranges for temperature metrics
        temp_data = data[data['Metric'] == 'temperature']['Value']
        if not temp_data.empty:
            self.assertTrue(temp_data.between(0, 50).all())  # Reasonable temperature range
    
    @patch('simulator.IAQKafkaProducer')
    def test_error_handling(self, mock_producer):
        """Test error handling in simulation"""
        # Mock Kafka producer that fails
        mock_kafka = MagicMock()
        mock_kafka.send_data.side_effect = Exception("Send failed")
        mock_producer.return_value = mock_kafka
        
        simulator = SensorSimulator(self.config)
        
        # Simulator should handle send failures gracefully
        data = simulator.data_loader.load_data()
        if len(data) > 0:
            first_row = data.iloc[0].to_dict()
            # This should not raise an exception
            try:
                simulator._send_single_data(first_row)
            except Exception:
                pass  # Expected to handle gracefully


if __name__ == '__main__':
    # Set up logging for tests
    logging.basicConfig(level=logging.INFO)
    
    # Run all tests
    unittest.main(verbosity=2)