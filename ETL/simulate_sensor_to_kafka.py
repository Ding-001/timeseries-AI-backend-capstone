#!/usr/bin/env python3
"""
Simulate sensor data sending to Kafka
Read data from C27_optimal_9rooms_84days_30min.csv, simulate real-time sending
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import json
import time
from datetime import datetime
from kafka import KafkaProducer
from kafka.errors import KafkaError
import logging
from config.settings import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SensorDataSimulator:
    """Sensor data simulator"""
    
    def __init__(self):
        self.kafka_topic = settings.KAFKA_TOPIC
        self.producer = self._init_kafka_producer()
        
        # CSV data file path
        self.csv_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
        
    def _init_kafka_producer(self):
        """Initialize Kafka producer"""
        try:
            producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                retries=3,
                acks='all'
            )
            logger.info("Kafka producer initialized successfully")
            return producer
        except Exception as e:
            logger.error(f"Kafka producer initialization failed: {e}")
            raise
    
    def load_source_data(self):
        """Load source data"""
        try:
            logger.info(f"Load source data: {self.csv_file}")
            df = pd.read_csv(self.csv_file)
            
            # Convert time format
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # Sort by time
            df = df.sort_values('Timeslot')
            
            logger.info(f"Data loaded successfully: {len(df):,} records")
            logger.info(f"Time range: {df['Timeslot'].min()} to {df['Timeslot'].max()}")
            logger.info(f"Number of rooms: {df['SpaceIdentifier'].nunique()}")
            logger.info(f"Metric types: {df['Metric'].unique()}")
            
            return df
            
        except Exception as e:
            logger.error(f"Data loading failed: {e}")
            raise
    
    def create_kafka_message(self, row):
        """Create Kafka message"""
        message = {
            "Timeslot": row['Timeslot'].strftime('%Y-%m-%d %H:%M:%S'),
            "SpaceIdentifier": row['SpaceIdentifier'],
            "Level": row['Level'],
            "BuildingIdentifier": row['BuildingIdentifier'],
            "Metric": row['Metric'],
            "Value": float(row['Value']) if pd.notna(row['Value']) else None,
            "timestamp": int(row['Timeslot'].timestamp() * 1000),
            "source": "csv_simulator"
        }
        return message
    
    def send_to_kafka(self, message, key=None):
        """Send message to Kafka"""
        try:
            if key is None:
                key = f"{message['SpaceIdentifier']}_{message['Metric']}"
            
            future = self.producer.send(
                self.kafka_topic,
                value=message,
                key=key
            )
            
            # Wait for sending completion
            future.get(timeout=10)
            return True
            
        except KafkaError as e:
            logger.error(f"Kafka sending failed: {e}")
            return False
        except Exception as e:
            logger.error(f"Message sending exception: {e}")
            return False
    
    def simulate_batch_data(self, batch_size=100, max_records=None):
        """Batch simulate data (suitable for testing)"""
        logger.info("Start batch data simulation...")
        
        try:
            df = self.load_source_data()
            
            if max_records:
                df = df.head(max_records)
                logger.info(f"Limit records to: {max_records}")
            
            sent_count = 0
            failed_count = 0
            
            for i in range(0, len(df), batch_size):
                batch_df = df.iloc[i:i + batch_size]
                
                for _, row in batch_df.iterrows():
                    message = self.create_kafka_message(row)
                    
                    if self.send_to_kafka(message):
                        sent_count += 1
                    else:
                        failed_count += 1
                
                # Record progress
                if (i // batch_size + 1) % 10 == 0:
                    logger.info(f"Processed {i + len(batch_df):,} / {len(df):,} records")
                
                # Brief rest to avoid overload
                time.sleep(0.01)
            
            # Ensure all messages are sent
            self.producer.flush()
            
            logger.info(f"Batch simulation completed")
            logger.info(f"Successfully sent: {sent_count:,} records")
            logger.info(f"Failed to send: {failed_count:,} records")
            
            return sent_count, failed_count
            
        except Exception as e:
            logger.error(f"Batch simulation failed: {e}")
            raise
        finally:
            if self.producer:
                self.producer.close()
    
    def simulate_realtime_data(self, speed_factor=1.0, max_duration_minutes=5):
        """Real-time data simulation (send at actual time intervals)"""
        logger.info(f"Start real-time data simulation (speed factor: {speed_factor}x, max duration: {max_duration_minutes} minutes)...")
        
        try:
            df = self.load_source_data()
            
            sent_count = 0
            start_time = time.time()
            last_timeslot = None
            
            for _, row in df.iterrows():
                current_timeslot = row['Timeslot']
                
                # Check if timeout
                if time.time() - start_time > max_duration_minutes * 60:
                    logger.info(f"Reach max duration {max_duration_minutes} minutes, stop simulation")
                    break
                
                # Calculate time interval
                if last_timeslot is not None:
                    time_diff = (current_timeslot - last_timeslot).total_seconds()
                    if time_diff > 0:
                        sleep_time = time_diff / speed_factor
                        if sleep_time > 0.001:  # Minimum interval 1ms
                            time.sleep(min(sleep_time, 1))  # Maximum interval 1 second
                
                # Send message
                message = self.create_kafka_message(row)
                
                if self.send_to_kafka(message):
                    sent_count += 1
                    
                    # Record progress periodically
                    if sent_count % 100 == 0:
                        elapsed = time.time() - start_time
                        logger.info(f"Sent {sent_count} messages, running time: {elapsed:.1f} seconds")
                
                last_timeslot = current_timeslot
            
            # Ensure all messages are sent
            self.producer.flush()
            
            total_time = time.time() - start_time
            logger.info(f"Real-time simulation completed")
            logger.info(f"Sent messages: {sent_count:,}")
            logger.info(f"Running time: {total_time:.1f} seconds")
            
            return sent_count
            
        except Exception as e:
            logger.error(f"Real-time simulation failed: {e}")
            raise
        finally:
            if self.producer:
                self.producer.close()

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Sensor data simulator')
    parser.add_argument('--mode', choices=['batch', 'realtime'], default='batch',
                       help='Simulation mode: batch=batch, realtime=real-time')
    parser.add_argument('--batch-size', type=int, default=100,
                       help='Batch size for batch mode')
    parser.add_argument('--max-records', type=int,
                       help='Maximum records (for testing)')
    parser.add_argument('--speed-factor', type=float, default=1.0,
                       help='Speed factor for real-time mode')
    parser.add_argument('--max-duration', type=int, default=5,
                       help='Maximum runtime for real-time mode (minutes)')
    
    args = parser.parse_args()
    
    simulator = SensorDataSimulator()
    
    try:
        if args.mode == 'batch':
            sent, failed = simulator.simulate_batch_data(
                batch_size=args.batch_size,
                max_records=args.max_records
            )
            logger.info(f"Batch simulation result: Success {sent}, Failed {failed}")
        else:
            sent = simulator.simulate_realtime_data(
                speed_factor=args.speed_factor,
                max_duration_minutes=args.max_duration
            )
            logger.info(f"Real-time simulation result: Sent {sent} messages")
            
    except KeyboardInterrupt:
        logger.info("Received stop signal, closing...")
    except Exception as e:
        logger.error(f"Simulation failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()