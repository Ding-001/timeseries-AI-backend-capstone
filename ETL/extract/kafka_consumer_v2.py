#!/usr/bin/env python3
"""
Kafka consumer - store Kafka messages to long table
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import logging
from datetime import datetime
from typing import Dict, Any, List
from kafka import KafkaConsumer
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import and_

from config.database import engine
from config.settings import settings
from models import IAQFactV2, ETLJobLog

# set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

Session = sessionmaker(bind=engine)


class KafkaToFactConsumer:
    """Kafka to long table consumer"""
    
    def __init__(self):
        self.consumer = None
        self.session = None
        self.setup_consumer()
    
    def setup_consumer(self):
        """set up Kafka consumer"""
        try:
            self.consumer = KafkaConsumer(
                settings.KAFKA_TOPIC,
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                group_id=settings.KAFKA_GROUP_ID,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                auto_offset_reset='earliest',
                enable_auto_commit=True,
                auto_commit_interval_ms=1000,
                max_poll_records=settings.KAFKA_BATCH_SIZE
            )
            logger.info(f"Kafka consumer set up, listening to topic: {settings.KAFKA_TOPIC}")
        except Exception as e:
            logger.error(f"error setting up Kafka consumer: {str(e)}")
            raise
    
    def consume_messages(self):
        """consume Kafka messages and store to database"""
        if not self.consumer:
            logger.error("Kafka consumer not initialized")
            return
        
        session = Session()
        job_log = None
        
        try:
            # create ETL job log
            job_log = ETLJobLog(
                job_name="kafka_to_fact_consumer",
                job_type="extract",
                start_time=datetime.utcnow(),
                status="running"
            )
            session.add(job_log)
            session.commit()
            
            logger.info("start consuming Kafka messages...")
            
            batch_count = 0
            total_processed = 0
            batch_messages = []
            
            for message in self.consumer:
                try:
                    # parse message data
                    record = self._parse_message(message)
                    if record:
                        batch_messages.append(record)
                    
                    # batch process
                    if len(batch_messages) >= settings.KAFKA_BATCH_SIZE:
                        processed = self._process_batch(session, batch_messages)
                        total_processed += processed
                        batch_count += 1
                        batch_messages = []
                        
                        logger.info(f"process batch {batch_count}, this batch {processed} records, total {total_processed} records")
                
                except KeyboardInterrupt:
                    logger.info("received stop signal, closing consumer...")
                    break
                except Exception as e:
                    logger.error(f"error processing message: {str(e)}")
                    continue
            
            # process remaining messages
            if batch_messages:
                processed = self._process_batch(session, batch_messages)
                total_processed += processed
                logger.info(f"process last batch, {processed} records")
            
            # update job log
            job_log.end_time = datetime.utcnow()
            job_log.status = "success"
            job_log.processed_records = total_processed
            session.commit()
            
            logger.info(f"consumption completed, total {total_processed} records")
            
        except Exception as e:
            logger.error(f"error during consumption: {str(e)}")
            if job_log:
                job_log.end_time = datetime.utcnow()
                job_log.status = "failed"
                job_log.error_message = str(e)
                session.commit()
            raise
        finally:
            if self.consumer:
                self.consumer.close()
            session.close()
    
    def _parse_message(self, message) -> Dict[str, Any]:
        """parse Kafka message"""
        try:
            data = message.value
            
            # check existing message format (from original sensor simulator)
            if 'timestamp' in data and 'space_id' in data:
                # original format: timestamp, space_id, metric, value, etc.
                timeslot_str = data.get('original_timestamp', data.get('timestamp'))
                space_id = data.get('space_id')
                building_id = data.get('building_id')
                level = data.get('level')
                metric = data.get('metric')
                value = data.get('value')
                
                # parse timestamp
                if isinstance(timeslot_str, str):
                    for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S.%f']:
                        try:
                            timeslot = datetime.strptime(timeslot_str, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        logger.warning(f"cannot parse time format: {timeslot_str}")
                        return None
                else:
                    timeslot = timeslot_str
                
                return {
                    'timeslot': timeslot,
                    'space_identifier': space_id,
                    'level': level,
                    'building_identifier': building_id,
                    'metric': metric,
                    'value': value,
                    'kafka_offset': message.offset,
                    'source': 'kafka'
                }
            
            # check new test message format
            elif 'Timeslot' in data and 'SpaceIdentifier' in data:
                # verify required fields
                required_fields = ['Timeslot', 'SpaceIdentifier', 'Metric', 'Value']
                for field in required_fields:
                    if field not in data:
                        logger.warning(f"message missing required field: {field}")
                        return None
                
                # parse timestamp
                timeslot_str = data['Timeslot']
                if isinstance(timeslot_str, str):
                    # try multiple time formats
                    for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S.%f']:
                        try:
                            timeslot = datetime.strptime(timeslot_str, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        logger.warning(f"cannot parse time format: {timeslot_str}")
                        return None
                else:
                    timeslot = timeslot_str
                
                # verify value
                try:
                    value = float(data['Value']) if data['Value'] is not None else None
                except (ValueError, TypeError):
                    logger.warning(f"cannot parse value: {data['Value']}")
                    value = None
                
                # data quality check
                if not self._validate_data(data['Metric'], value):
                    logger.warning(f"data quality check failed: {data['Metric']}={value}")
                    return None
                
                return {
                    'timeslot': timeslot,
                    'space_identifier': data['SpaceIdentifier'],
                    'level': data.get('Level'),
                    'building_identifier': data.get('BuildingIdentifier'),
                    'metric': data['Metric'],
                    'value': value,
                    'kafka_offset': message.offset,
                    'source': 'kafka'
                }
            else:
                logger.warning(f"unknown message format: {list(data.keys())}")
                return None
            
        except Exception as e:
            logger.error(f"error parsing message: {str(e)}, message: {message.value}")
            return None
    
    def _validate_data(self, metric: str, value: float) -> bool:
        """data quality validation"""
        if value is None:
            return True  # allow NULL values
        
        # validate based on metric type
        if metric == 'CO2':
            return settings.MIN_CO2_VALUE <= value <= settings.MAX_CO2_VALUE
        elif metric == 'Humidity':
            return settings.MIN_HUMIDITY_VALUE <= value <= settings.MAX_HUMIDITY_VALUE
        elif metric == 'Temperature':
            return settings.MIN_TEMP_VALUE <= value <= settings.MAX_TEMP_VALUE
        elif metric == 'Occupancy':
            return 0 <= value <= 10  # assume maximum occupancy is 10
        
        return True  # unknown metric type, allow through
    
    def _process_batch(self, session, batch_messages: List[Dict[str, Any]]) -> int:
        """batch process messages"""
        try:
            processed_count = 0
            for msg_data in batch_messages:
                # check if the record already exists
                existing = session.query(IAQFactV2).filter(
                    and_(
                        IAQFactV2.timeslot == msg_data['timeslot'],
                        IAQFactV2.space_identifier == msg_data['space_identifier'],
                        IAQFactV2.metric == msg_data['metric']
                    )
                ).first()
                
                if existing:
                    # update existing record
                    existing.value = msg_data['value']
                    existing.level = msg_data.get('level')
                    existing.building_identifier = msg_data.get('building_identifier')
                    existing.source = msg_data.get('source', 'kafka')
                else:
                    # create new record
                    record = IAQFactV2(**msg_data)
                    session.add(record)
                
                processed_count += 1
            
            session.commit()
            return processed_count
            
        except SQLAlchemyError as e:
            logger.error(f"error inserting batch to database: {str(e)}")
            session.rollback()
            
            # try inserting one by one to find the problematic record
            success_count = 0
            for msg_data in batch_messages:
                try:
                    record = IAQFactV2(**msg_data)
                    session.add(record)
                    session.commit()
                    success_count += 1
                except Exception as e:
                    logger.error(f"error inserting single record: {str(e)}, data: {msg_data}")
                    session.rollback()
                    continue
            
            return success_count
        except Exception as e:
            logger.error(f"error processing batch: {str(e)}")
            session.rollback()
            return 0


def main():
    """main function"""
    consumer = KafkaToFactConsumer()
    
    try:
        consumer.consume_messages()
    except KeyboardInterrupt:
        logger.info("consumer stopped")
    except Exception as e:
        logger.error(f"consumer failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()