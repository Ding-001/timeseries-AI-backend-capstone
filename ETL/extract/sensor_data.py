"""
sensor data extractor
support reading historical data from CSV file and simulating real-time sending to Kafka
"""
import pandas as pd
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Iterator
from kafka import KafkaProducer
from kafka.errors import KafkaError
import os
from pathlib import Path

from ..config.settings import settings
from ..utils.logger import ETLLogger


class SensorDataExtractor:
    """
    sensor data extractor
    
    features:
    1. read historical IAQ data from CSV file
    2. simulate real-time sensor data sending to Kafka
    3. support batch sending and speed control
    4. support loop playback and time acceleration
    """
    
    def __init__(self, kafka_topic: str = None):
        self.logger = ETLLogger("sensor_data_extractor")
        self.kafka_topic = kafka_topic or settings.KAFKA_TOPIC
        
        # Kafka producer configuration
        self.producer = None
        self._init_kafka_producer()
        
        # data file path
        self.data_file_path = os.path.join(
            settings.DATA_ROOT_PATH,
            settings.IAQ_DATA_FILE
        )
        
        # check if the data file exists
        if not os.path.exists(self.data_file_path):
            self.logger.error(f"data file not found: {self.data_file_path}")
            raise FileNotFoundError(f"data file not found: {self.data_file_path}")
    
    def _init_kafka_producer(self):
        """initialize Kafka producer"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                retries=3,
                batch_size=16384,
                linger_ms=10,
                acks='all'
            )
            self.logger.info("Kafka producer initialized successfully")
        except Exception as e:
            self.logger.error(f"Kafka producer initialization failed: {e}")
            raise
    
    def load_data(self) -> pd.DataFrame:
        """
        load IAQ data from CSV file
        
        Returns:
            loaded data DataFrame
        """
        try:
            self.logger.info(f"start loading data file: {self.data_file_path}")
            
            # read CSV file
            df = pd.read_csv(self.data_file_path)
            
            # data preprocessing
            df = self._preprocess_data(df)
            
            self.logger.info(f"data loaded, total {len(df)} records")
            return df
            
        except Exception as e:
            self.logger.error(f"data loading failed: {e}")
            raise
    
    def _preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        data preprocessing
        
        Args:
            df: original data DataFrame
            
        Returns:
            processed data DataFrame
        """
        # convert timestamp
        if 'ts' in df.columns:
            df['ts'] = pd.to_datetime(df['ts'])
        
        # data cleaning
        df = df.dropna(subset=['ts', 'space', 'metric', 'value'])
        
        # sort by time
        df = df.sort_values('ts')
        
        # parse space information
        df = self._parse_space_info(df)
        
        self.logger.info(f"data preprocessing completed, valid records: {len(df)}")
        return df
    
    def _parse_space_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        parse space information
        extract building, level, room information from space field
        
        example: "C27_Level_01_Room_001" -> building="C27", level="01", room="001"
        """
        def parse_space(space_str: str) -> Dict[str, str]:
            """parse single space string"""
            if not space_str:
                return {'building': None, 'level': None, 'room': None}
            
            parts = space_str.split('_')
            return {
                'building': parts[0] if len(parts) > 0 else None,
                'level': parts[2] if len(parts) > 2 else None,
                'room': parts[4] if len(parts) > 4 else None
            }
        
        # apply space parsing
        space_info = df['space'].apply(parse_space)
        df['building'] = space_info.apply(lambda x: x['building'])
        df['level'] = space_info.apply(lambda x: x['level'])
        df['room'] = space_info.apply(lambda x: x['room'])
        
        return df
    
    def create_kafka_message(self, row: pd.Series) -> Dict:
        """
        create Kafka message
        
        Args:
            row: data row
            
        Returns:
            Kafka message dictionary
        """
        message = {
            'ts': row['ts'].isoformat(),
            'space': row['space'],
            'building': row.get('building'),
            'level': row.get('level'),
            'room': row.get('room'),
            'metric': row['metric'],
            'value': float(row['value']) if pd.notna(row['value']) else None,
            'unit': row.get('unit', ''),
            'timestamp': int(row['ts'].timestamp() * 1000),  # milliseconds timestamp
            'source': 'sensor_simulator_v2'
        }
        
        return message
    
    def send_to_kafka(self, message: Dict, key: str = None) -> bool:
        """
        send message to Kafka
        
        Args:
            message: message content
            key: message key
            
        Returns:
            whether the message is sent successfully
        """
        try:
            # use space as key, ensure data from the same space is processed in order
            if key is None:
                key = message.get('space', 'default')
            
            future = self.producer.send(
                self.kafka_topic,
                value=message,
                key=key
            )
            
            # wait for sending to complete
            future.get(timeout=10)
            return True
            
        except KafkaError as e:
            self.logger.error(f"Kafka sending failed: {e}")
            return False
        except Exception as e:
            self.logger.error(f"message sending exception: {e}")
            return False
    
    def simulate_real_time_stream(
        self,
        df: pd.DataFrame,
        speed_factor: float = 1.0,
        batch_size: int = 1,
        start_from: Optional[datetime] = None,
        end_at: Optional[datetime] = None,
        loop: bool = False
    ) -> Iterator[Dict]:
        """
        simulate real-time data stream
        
        Args:
            df: data DataFrame
            speed_factor: speed factor (1.0=real-time, 2.0=2x speed, 0.5=half speed)
            batch_size: batch size
            start_from: start time
            end_at: end time
            loop: whether to loop playback
            
        Yields:
            Kafka message dictionary
        """
        # filter time range
        if start_from:
            df = df[df['ts'] >= start_from]
        if end_at:
            df = df[df['ts'] <= end_at]
        
        if df.empty:
            self.logger.warning("no data matches the condition")
            return
        
        self.logger.info(f"start simulating real-time data stream, total {len(df)} records")
        
        batch = []
        last_ts = None
        sent_count = 0
        
        while True:
            for _, row in df.iterrows():
                current_ts = row['ts']
                
                # calculate time interval
                if last_ts is not None:
                    time_diff = (current_ts - last_ts).total_seconds()
                    if time_diff > 0:
                        # adjust sleep time based on speed factor
                        sleep_time = time_diff / speed_factor
                        if sleep_time > 0.001:  # minimum sleep time 1ms
                            time.sleep(sleep_time)
                
                # create message
                message = self.create_kafka_message(row)
                batch.append(message)
                
                # batch send
                if len(batch) >= batch_size:
                    for msg in batch:
                        if self.send_to_kafka(msg):
                            sent_count += 1
                        yield msg
                    
                    batch.clear()
                    
                    # record progress
                    if sent_count % 1000 == 0:
                        self.logger.info(f"sent {sent_count} messages")
                
                last_ts = current_ts
            
            # send remaining messages
            for msg in batch:
                if self.send_to_kafka(msg):
                    sent_count += 1
                yield msg
            
            batch.clear()
            
            if not loop:
                break
            
            self.logger.info(f"data stream simulation completed, total {sent_count} messages")
            last_ts = None
        
        self.logger.info(f"data stream simulation completed, total {sent_count} messages")
    
    def start_streaming(
        self,
        speed_factor: float = 1.0,
        batch_size: int = 1,
        loop: bool = False
    ):
        """ 
        start data stream transmission
        
        Args:
            speed_factor: speed factor
            batch_size: batch size
            loop: whether to loop playback
        """
        try:
            # load data
            df = self.load_data()
            
            # start simulation
            self.logger.job_start(f"start sensor data stream transmission, speed factor: {speed_factor}")
            
            message_count = 0
            for message in self.simulate_real_time_stream(
                df=df,
                speed_factor=speed_factor,
                batch_size=batch_size,
                loop=loop
            ):
                message_count += 1
                
                # record progress periodically
                if message_count % 100 == 0:
                    self.logger.process_batch(batch_size, message_count)
            
            self.logger.job_end(f"data stream transmission completed, total {message_count} messages")
            
        except Exception as e:
            self.logger.job_error(e, "data stream transmission failed")
            raise
        finally:
            if self.producer:
                self.producer.flush()
                self.producer.close()
    
    def send_batch_data(self, batch_size: int = 1000, max_records: int = None):
        """
        batch send historical data
        
        Args:
            batch_size: batch size
            max_records: maximum number of records
        """
        try:
            # load data
            df = self.load_data()
            
            if max_records:
                df = df.head(max_records)
            
            self.logger.job_start(f"start batch sending data, total {len(df)} records")
            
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
                
                # record batch progress
                self.logger.process_batch(len(batch_df), sent_count, len(df))
                
                # brief rest to avoid overload
                time.sleep(0.01)
            
            self.logger.job_end(f"batch sending completed, success: {sent_count}, failed: {failed_count}")
            
        except Exception as e:
            self.logger.job_error(e, "batch sending failed")
            raise
        finally:
            if self.producer:
                self.producer.flush()
                self.producer.close()
    
    def __del__(self):
        """destructor, ensure Kafka producer is closed"""
        if self.producer:
            self.producer.close()