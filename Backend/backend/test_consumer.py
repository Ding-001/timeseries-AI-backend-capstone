#!/usr/bin/env python3
"""
Test script for IAQ Consumer

This script tests the consumer functionality with sample data.
"""

import os
import sys
import logging
from datetime import datetime, timezone
import json

# Add app directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.kafka_consumer import IAQConsumerManager


def setup_logging():
    """Setup logging for testing"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def test_message_parsing():
    """Test message parsing functionality"""
    logger = logging.getLogger(__name__)
    logger.info("Testing message parsing...")
    
    consumer = IAQConsumerManager()
    
    # Test messages in different formats
    test_messages = [
        {
            "timestamp": "2025-01-15T10:30:00Z",
            "space_identifier": "C27-01-001",
            "metric": "CO2", 
            "value": 450.5,
            "building": "C27",
            "level": "01"
        },
        {
            "Timeslot": "2025-01-15T10:31:00",
            "SpaceIdentifier": "C27-01-002",
            "Metric": "Humidity",
            "PropertyValue": 65.2,
            "Building": "C27",
            "Level": "01"
        }
    ]
    
    for i, message in enumerate(test_messages):
        logger.info(f"Testing message {i+1}: {message}")
        fact = consumer.parse_message(message)
        if fact:
            logger.info(f"Parsed successfully: {fact}")
        else:
            logger.error(f"Failed to parse message {i+1}")
    
    logger.info("Message parsing test completed")


def test_consumer_health():
    """Test consumer health check"""
    logger = logging.getLogger(__name__)
    logger.info("Testing consumer health check...")
    
    consumer = IAQConsumerManager(
        bootstrap_servers="localhost:9092",
        topic="iaq_stream",
        group_id="test_consumer"
    )
    
    health = consumer.health_check()
    logger.info(f"Health check result: {health}")
    
    logger.info("Health check test completed")


def main():
    """Main test function"""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("Starting IAQ Consumer tests...")
    
    try:
        test_message_parsing()
        test_consumer_health()
        logger.info("All tests completed successfully")
    except Exception as e:
        logger.error(f"Test failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()