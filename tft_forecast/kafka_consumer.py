#!/usr/bin/env python3
"""
TFT Prediction Kafka Consumer
Receives prediction requests from backend and executes TFT predictions
"""

import os
import sys
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any
from kafka import KafkaConsumer
from kafka.errors import KafkaError

# Add project path
sys.path.append(os.path.dirname(__file__))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TFTPredictionConsumer:
    """TFT Prediction Kafka Consumer"""
    
    def __init__(self, kafka_servers=['localhost:9092'], topic='tft_prediction_requests'):
        """
        Initialize Kafka consumer
        
        Args:
            kafka_servers: Kafka server address list
            topic: Topic name to listen to
        """
        self.kafka_servers = kafka_servers
        self.topic = topic
        self.consumer = None
        
        logger.info(f"Initializing TFT prediction consumer")
        logger.info(f"Kafka servers: {kafka_servers}")
        logger.info(f"Listening to topic: {topic}")
    
    def connect(self):
        """Connect to Kafka"""
        try:
            self.consumer = KafkaConsumer(
                self.topic,
                bootstrap_servers=self.kafka_servers,
                auto_offset_reset='latest',
                enable_auto_commit=True,
                group_id='tft_prediction_group',
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                consumer_timeout_ms=1000  # 1 second timeout
            )
            logger.info("Kafka consumer connected successfully")
            return True
        except Exception as e:
            logger.error(f"Kafka consumer connection failed: {str(e)}")
            return False
    
    def process_prediction_request(self, message: Dict[str, Any]) -> bool:
        """
        Process prediction request message
        
        Args:
            message: prediction request message
            
        Returns:
            bool: whether processing was successful
        """
        try:
            logger.info(f"Received prediction request: {message.get('timestamp', 'unknown')}")
            
            # Validate message format
            required_fields = ['request_type', 'trigger_source']
            for field in required_fields:
                if field not in message:
                    logger.error(f"Message missing required field: {field}")
                    return False
            
            if message.get('request_type') != 'tft_prediction':
                logger.warning(f"Unknown request type: {message.get('request_type')}")
                return False
            
            # Execute TFT prediction
            logger.info("Starting TFT prediction execution...")
            prediction_result = self.execute_tft_prediction(message)
            
            if prediction_result['status'] == 'success':
                logger.info(f"TFT prediction completed: {prediction_result.get('predictions_generated', 0)} predictions")
                return True
            else:
                logger.error(f"TFT prediction failed: {prediction_result.get('message', 'Unknown error')}")
                return False
                
        except Exception as e:
            logger.error(f"Exception in processing prediction request: {str(e)}")
            import traceback
            logger.error(f"Detailed error: {traceback.format_exc()}")
            return False
    
    def execute_tft_prediction(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute TFT prediction
        
        Args:
            request: prediction request
            
        Returns:
            Dict: prediction result
        """
        try:
            # Method 1: call prediction pipeline
            try:
                from prediction.prediction_pipeline import PredictionPipeline
                
                pipeline = PredictionPipeline()
                result = pipeline.run_full_prediction()
                
                if result and result.get('status') == 'success':
                    return {
                        'status': 'success',
                        'message': 'TFT prediction completed via pipeline',
                        'predictions_generated': result.get('prediction_count', 0),
                        'method': 'prediction_pipeline'
                    }
            except ImportError as e:
                logger.warning(f"Prediction pipeline module not found: {e}")
            except Exception as e:
                logger.warning(f"Prediction pipeline call failed: {e}")
            
            # Method 2: call simple test script
            try:
                import subprocess
                
                script_path = os.path.join(os.path.dirname(__file__), 'simple_prediction_test.py')
                logger.info(f"Executing prediction script: {script_path}")
                
                result = subprocess.run(
                    [sys.executable, script_path],
                    cwd=os.path.dirname(__file__),
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if result.returncode == 0:
                    # Parse prediction record count from output
                    prediction_count = 0
                    for line in result.stdout.split('\n'):
                        if 'predictions' in line.lower() or 'records' in line.lower():
                            import re
                            numbers = re.findall(r'\d+', line)
                            if numbers:
                                prediction_count = max(prediction_count, int(numbers[-1]))
                    
                    return {
                        'status': 'success',
                        'message': 'TFT prediction completed via script',
                        'predictions_generated': prediction_count,
                        'method': 'simple_script',
                        'output': result.stdout[:300]
                    }
                else:
                    return {
                        'status': 'error',
                        'message': f'TFT script failed: {result.stderr}',
                        'method': 'simple_script'
                    }
                    
            except subprocess.TimeoutExpired:
                return {
                    'status': 'timeout',
                    'message': 'TFT prediction script timeout (5 minutes)',
                    'method': 'simple_script'
                }
            except Exception as e:
                return {
                    'status': 'error',
                    'message': f'TFT script execution failed: {str(e)}',
                    'method': 'simple_script'
                }
            
            # If all methods fail, return error
            return {
                'status': 'error',
                'message': 'All TFT prediction methods failed',
                'method': 'all_failed'
            }
        
        except Exception as e:
            return {
                'status': 'error',
                'message': f'TFT prediction execution failed: {str(e)}',
                'method': 'unknown'
            }
    
    def start_consuming(self):
        """Start consuming messages"""
        if not self.connect():
            logger.error("Unable to connect to Kafka, exiting consumer")
            return
        
        logger.info("Starting to listen for TFT prediction requests...")
        
        try:
            while True:
                try:
                    # Get messages
                    message_pack = self.consumer.poll(timeout_ms=1000)
                    
                    if not message_pack:
                        continue
                    
                    for topic_partition, messages in message_pack.items():
                        for message in messages:
                            try:
                                # Process each message
                                success = self.process_prediction_request(message.value)
                                
                                if success:
                                    logger.info(f"Message processed successfully: offset {message.offset}")
                                else:
                                    logger.error(f"Message processing failed: offset {message.offset}")
                                    
                            except Exception as e:
                                logger.error(f"Exception processing single message: {str(e)}")
                                continue
                
                except KafkaError as e:
                    logger.error(f"Kafka error: {str(e)}")
                    # Try to reconnect
                    logger.info("Trying to reconnect to Kafka...")
                    if not self.connect():
                        logger.error("Reconnection failed, waiting 30 seconds before retry...")
                        import time
                        time.sleep(30)
                
                except KeyboardInterrupt:
                    logger.info("Received interrupt signal, stopping consumer...")
                    break
                    
        except Exception as e:
            logger.error(f"Consumer runtime exception: {str(e)}")
        finally:
            if self.consumer:
                self.consumer.close()
                logger.info("Kafka consumer closed")

def main():
    """Main function"""
    # Kafka configuration - use environment variables
    kafka_servers_env = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:29092')
    kafka_servers = kafka_servers_env.split(',') if ',' in kafka_servers_env else [kafka_servers_env]
    
    # Create and start consumer
    consumer = TFTPredictionConsumer(
        kafka_servers=kafka_servers,
        topic=os.getenv('KAFKA_TOPIC', 'tft_prediction_requests')
    )
    
    logger.info("Starting TFT prediction Kafka consumer...")
    consumer.start_consuming()

if __name__ == "__main__":
    main()