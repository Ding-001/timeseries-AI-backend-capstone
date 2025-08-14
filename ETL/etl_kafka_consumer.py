#!/usr/bin/env python3
"""
ETL Kafka consumer - listen to ETL trigger messages and execute transformation
"""
import json
import logging
import sys
import os
from datetime import datetime
from kafka import KafkaConsumer
from kafka.errors import KafkaError

# Add ETL module to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from transform.fact_to_wide import FactToWideTransformer

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def process_etl_message(message):
    """Process ETL trigger message"""
    try:
        # Parse message
        data = json.loads(message.value.decode('utf-8'))
        logger.info(f"Received ETL trigger: {data}")
        
        # Check task type
        if data.get('task') != 'transform_fact_to_wide':
            logger.warning(f"Unknown task type: {data.get('task')}")
            return
        
        # Get time range
        start_time = datetime.fromisoformat(data['start_time'])
        end_time = datetime.fromisoformat(data['end_time'])
        
        logger.info(f"Starting ETL transformation: {start_time} to {end_time}")
        
        # Execute transformation
        transformer = FactToWideTransformer()
        result = transformer.transform_batch(start_time, end_time)
        
        logger.info(f"ETL transformation completed: {result}")
        
        # Trigger TFT prediction if transformation was successful
        if result.get("processed_records", 0) > 0:
            from transform.fact_to_wide import trigger_tft_prediction
            trigger_tft_prediction(start_time, end_time)
        
    except Exception as e:
        logger.error(f"Error processing ETL message: {e}")
        import traceback
        logger.error(traceback.format_exc())

def main():
    """Main consumer loop"""
    logger.info("Starting ETL Kafka consumer...")
    
    # Create Kafka consumer
    consumer = KafkaConsumer(
        'etl_triggers',
        bootstrap_servers=['kafka:29092'],
        auto_offset_reset='latest',
        enable_auto_commit=True,
        group_id='etl_consumer_group',
        value_deserializer=lambda m: m
    )
    
    logger.info("Connected to Kafka, listening for ETL triggers on topic 'etl_triggers'...")
    
    try:
        # Consume messages
        for message in consumer:
            logger.info(f"Received message from partition {message.partition} at offset {message.offset}")
            process_etl_message(message)
            
    except KeyboardInterrupt:
        logger.info("Shutting down ETL consumer...")
    except Exception as e:
        logger.error(f"Consumer error: {e}")
    finally:
        consumer.close()
        logger.info("ETL consumer closed")

if __name__ == "__main__":
    main()