#!/usr/bin/env python3
"""
cyclic sensor data simulator
use the optimal dataset to simulate the real sensor data stream
"""

import pandas as pd
import json
import time
from datetime import datetime, timedelta
import logging
from kafka import KafkaProducer
import sys
import os

# add project path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings
KAFKA_BOOTSTRAP_SERVERS = settings.KAFKA_BOOTSTRAP_SERVERS
KAFKA_TOPIC = settings.KAFKA_TOPIC

# set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class CyclicSensorSimulator:
    def __init__(self, data_file, kafka_servers=KAFKA_BOOTSTRAP_SERVERS, kafka_topic=KAFKA_TOPIC):
        """initialize the cyclic sensor simulator"""
        self.data_file = data_file
        self.kafka_servers = kafka_servers
        self.kafka_topic = kafka_topic
        self.producer = None
        self.data = None
        self.current_index = 0
        self.cycle_count = 0
        
    def load_data(self):
        """load data file"""
        logger.info(f"load data file: {self.data_file}")
        try:
            self.data = pd.read_csv(self.data_file)
            self.data['Timeslot'] = pd.to_datetime(self.data['Timeslot'])
            
            # sort by time
            self.data = self.data.sort_values('Timeslot')
            
            logger.info(f"data loaded successfully:")
            logger.info(f"  total records: {len(self.data):,}")
            logger.info(f"  time range: {self.data['Timeslot'].min()} to {self.data['Timeslot'].max()}")
            logger.info(f"  number of rooms: {self.data['SpaceIdentifier'].nunique()}")
            logger.info(f"  number of metrics: {self.data['Metric'].nunique()}")
            
            return True
            
        except Exception as e:
            logger.error(f"data loading failed: {e}")
            return False
    
    def init_kafka_producer(self):
        """initialize Kafka producer"""
        logger.info(f"initialize Kafka producer: {self.kafka_servers}")
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.kafka_servers.split(','),
                value_serializer=lambda v: json.dumps(v, default=str).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                retries=3,
                acks='all'
            )
            logger.info("Kafka producer initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Kafka producer initialization failed: {e}")
            return False
    
    def generate_message(self, row):
        """generate Kafka message"""
        # use current time to replace the original timestamp, simulate real-time data
        current_time = datetime.now()
        
        message = {
            'timestamp': current_time.isoformat(),
            'original_timestamp': row['Timeslot'].isoformat(),
            'building_id': row['BuildingIdentifier'],
            'space_id': row['SpaceIdentifier'], 
            'level': row['Level'],
            'metric': row['Metric'],
            'value': float(row['Value']) if pd.notna(row['Value']) else None,
            'cycle_count': self.cycle_count,
            'data_index': self.current_index
        }
        
        # use room+metric as key, ensure the same room and metric messages are ordered
        key = f"{row['SpaceIdentifier']}_{row['Metric']}"
        
        return key, message
    
    def send_batch(self, batch_size=1000, delay_seconds=0):
        """send a batch of data"""
        if self.data is None or self.producer is None:
            logger.error("data or Kafka producer not initialized")
            return False
        
        batch_sent = 0
        start_time = time.time()
        
        try:
            for i in range(batch_size):
                if self.current_index >= len(self.data):
                    # data loop finished, restart
                    self.current_index = 0
                    self.cycle_count += 1
                    logger.info(f"data loop {self.cycle_count} started")
                
                row = self.data.iloc[self.current_index]
                key, message = self.generate_message(row)
                
                # send to Kafka
                future = self.producer.send(self.kafka_topic, key=key, value=message)
                
                self.current_index += 1
                batch_sent += 1
            
            # ensure all messages are sent
            self.producer.flush()
            
            elapsed_time = time.time() - start_time
            logger.info(f"batch sent completed: {batch_sent} messages, time elapsed: {elapsed_time:.2f} seconds")
            
            # delay
            if delay_seconds > 0:
                time.sleep(delay_seconds)
            
            return True
            
        except Exception as e:
            logger.error(f"batch sending failed: {e}")
            return False
    
    def run_continuous(self, batch_size=1000, delay_seconds=0, max_cycles=None):
        """continuous running cyclic sensor data sending"""
        logger.info("start cyclic sensor data sending")
        logger.info(f"batch size: {batch_size}, delay: {delay_seconds} seconds")
        
        if max_cycles:
            logger.info(f"maximum cycle count: {max_cycles}")
        else:
            logger.info("infinite loop mode")
        
        try:
            while True:
                # check if the maximum cycle count is reached
                if max_cycles and self.cycle_count >= max_cycles:
                    logger.info(f"maximum cycle count {max_cycles} reached, stop sending")
                    break
                
                # send a batch of data
                success = self.send_batch(batch_size, delay_seconds)
                if not success:
                    logger.error("batch sending failed, waiting for retry...")
                    time.sleep(5)
                    continue
                
                # show progress
                if self.current_index % 10000 == 0 or self.current_index == 0:
                    progress = (self.current_index / len(self.data)) * 100
                    logger.info(f"Cycle {self.cycle_count + 1} progress: {progress:.1f}% "
                              f"({self.current_index}/{len(self.data)})")
                
        except KeyboardInterrupt:
            logger.info("received stop signal, closing...")
        except Exception as e:
            logger.error(f"cyclic running error: {e}")
        finally:
            self.cleanup()
    
    def run_single_cycle(self, batch_size=1000, delay_seconds=0):
        """run a single cycle (for testing)"""
        logger.info("start single cycle test sending")
        
        total_batches = (len(self.data) + batch_size - 1) // batch_size
        logger.info(f"total data: {len(self.data)}, total batches: {total_batches}")
        
        batch_count = 0
        while self.current_index < len(self.data):
            batch_count += 1
            remaining = len(self.data) - self.current_index
            current_batch_size = min(batch_size, remaining)
            
            logger.info(f"sending batch {batch_count}/{total_batches} "
                       f"(size: {current_batch_size})")
            
            success = self.send_batch(current_batch_size, delay_seconds)
            if not success:
                logger.error(f"batch {batch_count} sending failed")
                return False
        
        logger.info("single cycle sending completed")
        return True
    
    def cleanup(self):
        """clean up resources"""
        if self.producer:
            logger.info("close Kafka producer...")
            self.producer.close()
        logger.info("cleanup completed")

def main():
    """main function"""
    # data file path
    data_file = "/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/data_set/C27_optimal_9rooms_84days_30min.csv"
    
    # create simulator
    simulator = CyclicSensorSimulator(data_file)
    
    # initialize
    if not simulator.load_data():
        logger.error("data loading failed, exiting")
        return False
    
    if not simulator.init_kafka_producer():
        logger.error("Kafka producer initialization failed, exiting")
        return False
    
    # run mode selection
    import sys
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        if mode == "test":
            # test mode: send small amount of data
            logger.info("test mode: send first 1000 records")
            simulator.run_single_cycle(batch_size=1000, delay_seconds=0)
        elif mode == "single":
            # single cycle mode: send full data
            simulator.run_single_cycle(batch_size=1000, delay_seconds=0)
        elif mode == "full":
            # full mode: send full data
            logger.info("full mode: send full data")
            simulator.run_single_cycle(batch_size=2000, delay_seconds=0)
        else:
            logger.error(f"unknown mode: {mode}")
            return False
    else:
        # default: continuous loop mode
        simulator.run_continuous(batch_size=100, delay_seconds=2)
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)