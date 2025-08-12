#!/usr/bin/env python3
"""
Script to start TFT Kafka consumer
"""

import os
import sys
import logging
import signal
import time
from kafka_consumer import TFTPredictionConsumer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('kafka_consumer.log')
    ]
)
logger = logging.getLogger(__name__)

def signal_handler(signum, frame):
    """Signal handler"""
    logger.info(f"Received signal {signum}, preparing to stop consumer...")
    sys.exit(0)

def main():
    """Main function"""
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("Starting TFT Kafka consumer service...")
    
    # Kafka configuration - using environment variables
    kafka_servers_env = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:29092')
    kafka_servers = kafka_servers_env.split(',') if ',' in kafka_servers_env else [kafka_servers_env]
    
    # Create consumer
    consumer = TFTPredictionConsumer(
        kafka_servers=kafka_servers,
        topic=os.getenv('KAFKA_TOPIC', 'tft_prediction_requests')
    )
    
    # Start consumer (with retry mechanism)
    max_retries = 5
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            logger.info(f"Attempting to start consumer (attempt {retry_count + 1})...")
            consumer.start_consuming()
            break
        except Exception as e:
            retry_count += 1
            logger.error(f"Failed to start consumer: {str(e)}")
            
            if retry_count < max_retries:
                wait_time = min(60, 2 ** retry_count)  # Exponential backoff, max 60 seconds
                logger.info(f"Waiting {wait_time} seconds before retry...")
                time.sleep(wait_time)
            else:
                logger.error("Reached maximum retry attempts, exiting program")
                sys.exit(1)

if __name__ == "__main__":
    main()