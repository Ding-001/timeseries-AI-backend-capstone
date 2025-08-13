#!/usr/bin/env python3
"""
ETL pipeline test script
"""
from transform.fact_to_wide import FactToWideTransformer
from config.settings import settings
from config.database import engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from kafka import KafkaProducer
import sys
import os
import json
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

# add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


# set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

Session = sessionmaker(bind=engine)


class ETLPipelineTester:
    """ETL pipeline tester"""

    def __init__(self):
        self.producer = None
        self.setup_kafka_producer()

    def setup_kafka_producer(self):
        """set up Kafka producer"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            logger.info("Kafka producer initialized")
        except Exception as e:
            logger.error(f"error setting up Kafka producer: {str(e)}")
            raise

    def generate_test_data(self, num_records: int = 200) -> List[Dict[str, Any]]:
        """generate test data"""
        import random

        test_data = []
        base_time = datetime.utcnow().replace(second=0, microsecond=0)

        spaces = ['K-C27-106', 'K-C27-107', 'K-C27-108']
        metrics = ['CO2', 'Humidity', 'Temperature', 'Occupancy']

        for i in range(num_records):
            # 4 records per group (same time, same space, 4 metrics)
            space_idx = (i // 4) % len(spaces)
            metric_idx = i % 4
            time_offset = (i // (4 * len(spaces))) * 30  # 30 minutes per round

            record_time = base_time + timedelta(minutes=time_offset)
            space = spaces[space_idx]
            metric = metrics[metric_idx]

            # generate realistic values
            if metric == 'CO2':
                value = random.uniform(400, 1200)
            elif metric == 'Humidity':
                value = random.uniform(40, 80)
            elif metric == 'Temperature':
                value = random.uniform(20, 26)
            else:  # Occupancy
                value = random.uniform(0, 5)

            record = {
                'Timeslot': record_time.strftime('%Y-%m-%d %H:%M:%S'),
                'SpaceIdentifier': space,
                'Level': 'L1',
                'BuildingIdentifier': 'C27',
                'Metric': metric,
                'Value': round(value, 2)
            }

            test_data.append(record)

        return test_data

    def send_test_data(self, test_data: List[Dict[str, Any]]):
        """send test data to Kafka"""
        logger.info(f"sending {len(test_data)} test data to Kafka...")

        for i, record in enumerate(test_data):
            try:
                future = self.producer.send(settings.KAFKA_TOPIC, record)
                result = future.get(timeout=10)

                if (i + 1) % 10 == 0:
                    logger.info(f"sent {i + 1}/{len(test_data)} records")

            except Exception as e:
                logger.error(f"error sending record {i}: {str(e)}")
                continue

        # ensure all messages are sent
        self.producer.flush()
        logger.info("test data sent")

    def run_kafka_consumer_test(self, duration: int = 120):
        """run Kafka consumer test"""
        import subprocess

        logger.info(
            f"starting Kafka consumer test, running for {duration} seconds...")

        try:
            process = subprocess.Popen([
                'python', 'extract/kafka_consumer_v2.py'
            ], cwd=os.path.dirname(os.path.abspath(__file__)))

            time.sleep(duration)

            process.terminate()
            process.wait(timeout=10)

            logger.info("Kafka consumer test completed")

        except Exception as e:
            logger.error(f"error running Kafka consumer test: {str(e)}")
            raise

    def test_fact_to_wide_transform(self):
        """test long table to wide table conversion"""
        logger.info("starting long table to wide table conversion test...")

        try:
            transformer = FactToWideTransformer()

            # convert recent 2 hours data
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=2)

            result = transformer.transform_batch(start_time, end_time)
            logger.info(f"conversion test completed: {result}")

            return result

        except Exception as e:
            logger.error(f"error running conversion test: {str(e)}")
            raise

    def verify_data_flow(self):
        """verify data flow completeness"""
        logger.info("verifying data flow completeness...")

        session = Session()
        try:
            # check long table data
            result = session.execute(text("""
                SELECT COUNT(*) as fact_count 
                FROM iaq_fact_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))
            fact_count = result.fetchone()[0]
            logger.info(f"long table records (last 2 hours): {fact_count}")

            # check wide table data
            result = session.execute(text("""
                SELECT COUNT(*) as wide_count 
                FROM iaq_wide_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))
            wide_count = result.fetchone()[0]
            logger.info(f"wide table records (last 2 hours): {wide_count}")

            # check data quality
            result = session.execute(text("""
                SELECT 
                    AVG(co2) as avg_co2,
                    AVG(humidity) as avg_humidity,
                    AVG(temperature) as avg_temp,
                    AVG(occupancy) as avg_occupancy,
                    COUNT(CASE WHEN outdoor_co2 IS NOT NULL THEN 1 END) as has_weather_data
                FROM iaq_wide_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))

            row = result.fetchone()
            if row and row[0]:
                logger.info(f"data quality check:")
                logger.info(f"average CO2: {row[0]:.1f} ppm")
                logger.info(f"average humidity: {row[1]:.1f} %")
                logger.info(f"average temperature: {row[2]:.1f} °C")
                logger.info(f"average occupancy: {row[3]:.1f}")
                logger.info(f"records with weather data: {row[4]}")

            # check extended information
            result = session.execute(text("""
                SELECT 
                    COUNT(CASE WHEN academic_term IS NOT NULL THEN 1 END) as has_academic,
                    COUNT(CASE WHEN is_public_holiday IS NOT NULL THEN 1 END) as has_holiday,
                    COUNT(CASE WHEN time_of_day_category IS NOT NULL THEN 1 END) as has_time_category
                FROM iaq_wide_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))

            row = result.fetchone()
            if row:
                logger.info(f"extended information check:")
                logger.info(f"has academic information: {row[0]}")
                logger.info(f"has holiday information: {row[1]}")
                logger.info(f"has time category: {row[2]}")

            # verify data consistency
            # 4 long table records per wide table record
            expected_wide_count = fact_count // 4
            if wide_count == expected_wide_count:
                logger.info(
                    "data flow verification passed: long table and wide table record count consistent")
            else:
                logger.warning(
                    f"data inconsistency: expected wide table record {expected_wide_count}, actual {wide_count}")

            return {
                'fact_count': fact_count,
                'wide_count': wide_count,
                'expected_wide_count': expected_wide_count,
                'data_consistent': wide_count == expected_wide_count
            }

        except Exception as e:
            logger.error(f"error verifying data flow: {str(e)}")
            raise
        finally:
            session.close()

    def run_full_test(self):
        """run full test"""
        logger.info("starting full ETL pipeline test...")

        try:
            # 1. generate and send test data
            # 20 time points * 3 rooms * 4 metrics
            test_data = self.generate_test_data(240)
            self.send_test_data(test_data)

            # 2. wait for message propagation
            logger.info("waiting for message propagation...")
            time.sleep(5)

            # 3. run Kafka consumer
            self.run_kafka_consumer_test(90)

            # 4. wait for data storage
            logger.info("waiting for data storage...")
            time.sleep(5)

            # 5. run long table to wide table conversion
            transform_result = self.test_fact_to_wide_transform()

            # 6. verify data flow
            verification_result = self.verify_data_flow()

            # 7. test summary
            logger.info("ETL pipeline test completed!")
            logger.info(f"conversion result: {transform_result}")
            logger.info(f"verification result: {verification_result}")

            if verification_result['data_consistent']:
                logger.info("test passed: ETL pipeline works")
                return True
            else:
                logger.error("test failed: data inconsistency")
                return False

        except Exception as e:
            logger.error(f"test failed: {str(e)}")
            return False
        finally:
            if self.producer:
                self.producer.close()


def main():
    """main function"""
    tester = ETLPipelineTester()

    try:
        success = tester.run_full_test()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"test failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
