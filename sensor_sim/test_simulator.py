#!/usr/bin/env python3
"""
sensor simulator test script
"""

import os
import sys
import time
import logging
from pathlib import Path

# add module path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sensor_sim.data_loader import DataLoader
from sensor_sim.kafka_producer import IAQKafkaProducer
from sensor_sim.simulator import SensorSimulator


def test_data_loader():
    """test data loader"""
    print("Testing DataLoader...")
    
    # use project data file
    data_path = "./data/data_preprocessing/data_set/ C27_2025_IAQ_data_long.xlsx"
    
    if not Path(data_path).exists():
        print(f"Data file not found: {data_path}")
        return False
    
    try:
        loader = DataLoader(data_path)
        df = loader.load_data()
        
        print(f"✓ Loaded {len(df)} rows")
        print(f"✓ Columns: {list(df.columns)}")
        
        # show sample data
        sample = loader.get_sample_data(3)
        print("✓ Sample data:")
        print(sample)
        
        # Show time range
        time_range = loader.get_time_range()
        print(f"✓ Time range: {time_range}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def test_kafka_producer():
    """Test Kafka producer (simulation mode)"""
    print("\nTesting KafkaProducer...")
    
    # Note: This test requires an actual Kafka server
    # If no Kafka server is available, this test will fail
    try:
        producer = IAQKafkaProducer(
            bootstrap_servers="localhost:9092",
            topic="test_topic"
        )
        
        # Test data
        test_data = {
            'Timeslot': '2025-01-01T12:00:00',
            'SpaceIdentifier': 'Room_001',
            'Metric': 'CO2',
            'Value': 450.5
        }
        
        # Send test data
        success = producer.send_data(test_data, 'Room_001')
        
        if success:
            print("✓ Test message sent successfully")
            producer.flush()
            stats = producer.get_stats()
            print(f"✓ Stats: {stats}")
        else:
            print("✗ Failed to send test message")
        
        producer.close()
        return success
        
    except Exception as e:
        print(f"✗ Kafka connection error (expected if no Kafka server): {e}")
        return False


def test_config_loading():
    """Test configuration loading"""
    print("\nTesting configuration loading...")
    
    import yaml
    
    config_path = "./sensor_sim/config.yaml"
    
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            config = yaml.safe_load(file)
        
        print("✓ Configuration loaded successfully")
        print(f"✓ Kafka servers: {config['kafka']['bootstrap_servers']}")
        print(f"✓ Topic: {config['kafka']['topic']}")
        print(f"✓ Data path: {config['simulation']['data_path']}")
        print(f"✓ Acceleration factor: {config['simulation']['acceleration_factor']}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error loading config: {e}")
        return False


def test_dry_run():
    """Test dry run mode"""
    print("\nTesting dry run simulation...")
    
    try:
        # Create temporary configuration
        config = {
            'kafka': {
                'bootstrap_servers': 'localhost:9092',
                'topic': 'test_topic'
            },
            'simulation': {
                'data_path': './data/data_preprocessing/data_set/ C27_2025_IAQ_data_long.xlsx',
                'acceleration_factor': 100,  # High speed run
                'loop_forever': False,
                'batch_size': 1
            },
            'logging': {
                'level': 'INFO',
                'stats_interval': 2
            }
        }
        
        # Check data file
        if not Path(config['simulation']['data_path']).exists():
            print(f"✗ Data file not found: {config['simulation']['data_path']}")
            return False
        
        print("✓ Configuration created")
        print("✓ This would create a simulator instance")
        print("✓ Note: Full simulation test requires Kafka server")
        
        return True
        
    except Exception as e:
        print(f"✗ Error in dry run test: {e}")
        return False


def main():
    """Main test function"""
    print("="*60)
    print("IAQ Sensor Simulator Test Suite")
    print("="*60)
    
    tests = [
        ("Config Loading", test_config_loading),
        ("Data Loader", test_data_loader),
        ("Kafka Producer", test_kafka_producer),
        ("Dry Run", test_dry_run)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n[{test_name}]")
        try:
            if test_func():
                passed += 1
                print(f"✓ {test_name} PASSED")
            else:
                print(f"✗ {test_name} FAILED")
        except Exception as e:
            print(f"✗ {test_name} ERROR: {e}")
    
    print("\n" + "="*60)
    print(f"Test Results: {passed}/{total} passed")
    print("="*60)
    
    if passed == total:
        print("✓ All tests passed!")
        return 0
    else:
        print("✗ Some tests failed")
        return 1


if __name__ == '__main__':
    sys.exit(main())