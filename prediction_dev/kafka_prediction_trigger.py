#!/usr/bin/env python3
"""
Kafka Consumer - Listen for wide table completion messages and trigger TFT predictions
"""

import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime
from typing import Dict, Any

from kafka import KafkaConsumer
from kafka.errors import KafkaError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PredictionTriggerConsumer:
    """Prediction trigger consumer"""
    
    def __init__(self, 
                 kafka_servers: str = 'localhost:9092',
                 topic: str = 'tft_prediction_requests',
                 group_id: str = 'prediction_dev_consumer'):
        """
        Initialize Kafka consumer
        
        Args:
            kafka_servers: Kafka server address
            topic: Topic to listen to
            group_id: Consumer group ID
        """
        self.kafka_servers = kafka_servers
        self.topic = topic
        self.group_id = group_id
        self.consumer = None
        
        # Prediction script path
        self.prediction_script = "/app/main.py"
        self.working_dir = "/app"
        
        logger.info(f"Initialize prediction trigger consumer")
        logger.info(f"Kafka servers: {kafka_servers}")
        logger.info(f"Listening topic: {topic}")
        logger.info(f"Consumer group: {group_id}")
    
    def connect(self) -> bool:
        """Connect to Kafka"""
        try:
            logger.info("Connecting to Kafka...")
            
            self.consumer = KafkaConsumer(
                self.topic,
                bootstrap_servers=self.kafka_servers,
                group_id=self.group_id,
                value_deserializer=lambda x: json.loads(x.decode('utf-8')) if x else None,
                auto_offset_reset='latest',  # Start consuming from latest messages
                enable_auto_commit=True,
                auto_commit_interval_ms=1000,
                consumer_timeout_ms=-1  # No timeout, keep listening indefinitely
            )
            
            # Test connection
            partitions = self.consumer.partitions_for_topic(self.topic)
            if partitions is None:
                logger.error(f"Topic '{self.topic}' does not exist")
                return False
                
            logger.info("Kafka connection successful")
            logger.info(f"Topic '{self.topic}' partitions: {len(partitions)}")
            return True
            
        except KafkaError as e:
            logger.error(f"Kafka connection failed: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Connection exception: {str(e)}")
            return False
    
    def run_prediction(self, trigger_data: Dict[str, Any]) -> bool:
        """
        Run prediction script
        
        Args:
            trigger_data: Trigger data
            
        Returns:
            bool: Whether prediction succeeded
        """
        try:
            logger.info("Starting TFT prediction execution")
            logger.info(f"Trigger data: {trigger_data}")
            logger.info(f"Execution time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Execute prediction script
            cmd = ["python3", self.prediction_script]
            
            logger.info(f"Executing command: {' '.join(cmd)}")
            logger.info(f"Working directory: {self.working_dir}")
            
            start_time = time.time()
            
            # Run prediction script
            result = subprocess.run(
                cmd,
                cwd=self.working_dir,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )
            
            execution_time = time.time() - start_time
            
            if result.returncode == 0:
                logger.info("TFT prediction execution successful")
                logger.info(f"Execution time: {execution_time:.2f} seconds")
                logger.info("Prediction output:")
                logger.info(result.stdout)
                
                if result.stderr:
                    logger.warning("Warning messages:")
                    logger.warning(result.stderr)
                
                return True
            else:
                logger.error("TFT prediction execution failed")
                logger.error(f"Exit code: {result.returncode}")
                logger.error(f"Execution time: {execution_time:.2f} seconds")
                logger.error("Error output:")
                logger.error(result.stderr)
                
                if result.stdout:
                    logger.error("Standard output:")
                    logger.error(result.stdout)
                
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Prediction execution timeout (10 minutes)")
            return False
        except Exception as e:
            logger.error(f"Prediction execution exception: {str(e)}")
            return False
    
    def process_message(self, message) -> bool:
        """
        Process received message
        
        Args:
            message: Kafka message
            
        Returns:
            bool: Whether processing succeeded
        """
        try:
            trigger_data = message.value
            
            logger.info(f"Received prediction trigger message:")
            logger.info(f"  Partition: {message.partition}")
            logger.info(f"  Offset: {message.offset}")
            logger.info(f"  Timestamp: {datetime.fromtimestamp(message.timestamp / 1000)}")
            logger.info(f"  Message content: {trigger_data}")
            
            # Validate message format
            if not isinstance(trigger_data, dict):
                logger.error("Invalid message format: should be JSON object")
                return False
            
            # Check required fields
            required_fields = ['trigger_type', 'timestamp']
            missing_fields = [field for field in required_fields if field not in trigger_data]
            if missing_fields:
                logger.warning(f"Message missing fields: {missing_fields}")
            
            # Check trigger type
            trigger_type = trigger_data.get('trigger_type', 'unknown')
            if trigger_type == 'wide_table_updated':
                logger.info("Detected wide table update trigger, starting prediction...")
                return self.run_prediction(trigger_data)
            else:
                logger.info(f"Ignoring trigger type: {trigger_type}")
                return True
                
        except Exception as e:
            logger.error(f"Message processing exception: {str(e)}")
            return False
    
    def start_consuming(self):
        """Start consuming messages"""
        if not self.consumer:
            logger.error("Consumer not initialized")
            return
        
        logger.info("Starting to listen for prediction trigger messages")
        logger.info("Press Ctrl+C to stop listening")
        
        try:
            message_count = 0
            last_heartbeat = time.time()
            
            for message in self.consumer:
                message_count += 1
                
                logger.info(f"Processing message #{message_count}")
                
                # Process message
                success = self.process_message(message)
                
                if success:
                    logger.info(f"Message #{message_count} processed successfully")
                else:
                    logger.error(f"Message #{message_count} processing failed")
                
                # Periodic heartbeat output
                current_time = time.time()
                if current_time - last_heartbeat > 30:  # Every 30 seconds
                    logger.info(f"Service running... Processed {message_count} messages")
                    last_heartbeat = current_time
                    
        except KeyboardInterrupt:
            logger.info("Received stop signal, shutting down consumer...")
        except Exception as e:
            logger.error(f"Consumption process exception: {str(e)}")
        finally:
            self.close()
    
    def close(self):
        """Close consumer"""
        if self.consumer:
            logger.info("Closing Kafka consumer...")
            self.consumer.close()
            self.consumer = None
            logger.info("Consumer closed")


def main():
    """Main function"""
    logger.info("TFT prediction trigger service starting")
    
    # Get configuration from environment variables
    kafka_servers = os.getenv('KAFKA_SERVERS', 'kafka:29092')
    topic = os.getenv('PREDICTION_TRIGGER_TOPIC', 'tft_prediction_requests')
    group_id = os.getenv('CONSUMER_GROUP_ID', 'prediction_dev_consumer')
    
    logger.info(f"Configuration:")
    logger.info(f"  Kafka servers: {kafka_servers}")
    logger.info(f"  Listening topic: {topic}")
    logger.info(f"  Consumer group: {group_id}")
    
    # Create and start consumer
    consumer = PredictionTriggerConsumer(
        kafka_servers=kafka_servers,
        topic=topic,
        group_id=group_id
    )
    
    # Connect to Kafka
    max_retries = 5
    retry_count = 0
    
    while retry_count < max_retries:
        if consumer.connect():
            break
        
        retry_count += 1
        logger.warning(f"Connection failed, retrying in 5 seconds ({retry_count}/{max_retries})")
        time.sleep(5)
    
    if retry_count >= max_retries:
        logger.error("Unable to connect to Kafka, service exiting")
        sys.exit(1)
    
    # Start consuming messages
    consumer.start_consuming()
    
    logger.info("TFT prediction trigger service stopped")


if __name__ == "__main__":
    main()