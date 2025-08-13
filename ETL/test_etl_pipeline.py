#!/usr/bin/env python3
"""
ETL process test script
"""
import sys
import os
import json
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from kafka import KafkaProducer
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from config.database import engine
from config.settings import settings
from transform.fact_to_wide import FactToWideTransformer

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

Session = sessionmaker(bind=engine)


class ETLPipelineTester:
    """ETL process tester"""
    
    def __init__(self):
        self.producer = None
        self.setup_kafka_producer()
    
    def setup_kafka_producer(self):
        """Setup Kafka producer"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            logger.info("Kafka producer setup complete")
        except Exception as e:
            logger.error(f"Error setting up Kafka producer: {str(e)}")
            raise
    
    def generate_test_data(self, num_records: int = 200) -> List[Dict[str, Any]]:
        """Generate test data"""
        import random
        
        test_data = []
        base_time = datetime.utcnow().replace(second=0, microsecond=0)
        
        spaces = ['K-C27-106', 'K-C27-107', 'K-C27-108']
        metrics = ['CO2', 'Humidity', 'Temperature', 'Occupancy']
        
        for i in range(num_records):
            # Each 4 records as a group (4 metrics for same time and space)
            space_idx = (i // 4) % len(spaces)
            metric_idx = i % 4
            time_offset = (i // (4 * len(spaces))) * 30  # Add 30 minutes each round
            
            record_time = base_time + timedelta(minutes=time_offset)
            space = spaces[space_idx]
            metric = metrics[metric_idx]
            
            # Generate realistic values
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
        """Send test data to Kafka"""
        logger.info(f"Sending {len(test_data)} test records to Kafka...")
        
        for i, record in enumerate(test_data):
            try:
                future = self.producer.send(settings.KAFKA_TOPIC, record)
                result = future.get(timeout=10)
                
                if (i + 1) % 10 == 0:
                    logger.info(f"Sent {i + 1}/{len(test_data)} records")
                    
            except Exception as e:
                logger.error(f"Error sending record {i}: {str(e)}")
                continue
        
        # Ensure all messages are sent
        self.producer.flush()
        logger.info("Test data sending complete")
    
    def run_kafka_consumer_test(self, duration: int = 120):
        """Run Kafka consumer test"""
        import subprocess
        
        logger.info(f"Starting Kafka consumer, running for {duration} seconds...")
        
        try:
            process = subprocess.Popen([
                'python', 'extract/kafka_consumer_v2.py'
            ], cwd=os.path.dirname(os.path.abspath(__file__)))
            
            time.sleep(duration)
            
            process.terminate()
            process.wait(timeout=10)
            
            logger.info("Kafka consumer test complete")
            
        except Exception as e:
            logger.error(f"Error in Kafka consumer test: {str(e)}")
            raise
    
    def test_fact_to_wide_transform(self):
        """Test fact to wide table transformation"""
        logger.info("Starting fact to wide table transformation test...")
        
        try:
            transformer = FactToWideTransformer()
            
            # Transform data from last 2 hours
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=2)
            
            result = transformer.transform_batch(start_time, end_time)
            logger.info(f"Transformation test complete: {result}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error in transformation test: {str(e)}")
            raise
    
    def verify_data_flow(self):
        """Verify data flow integrity"""
        logger.info("Verifying data flow integrity...")
        
        session = Session()
        try:
            # Check fact table data
            result = session.execute(text("""
                SELECT COUNT(*) as fact_count 
                FROM iaq_fact_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))
            fact_count = result.fetchone()[0]
            logger.info(f"Fact table record count (last 2 hours): {fact_count}")
            
            # Check wide table data
            result = session.execute(text("""
                SELECT COUNT(*) as wide_count 
                FROM iaq_wide_v2 
                WHERE timeslot >= NOW() - INTERVAL '2 hours'
            """))
            wide_count = result.fetchone()[0]
            logger.info(f"Wide table record count (last 2 hours): {wide_count}")
            
            # Check data quality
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
                logger.info(f"Data quality check:")
                logger.info(f"  Average CO2: {row[0]:.1f} ppm")
                logger.info(f"  Average humidity: {row[1]:.1f} %")
                logger.info(f"  Average temperature: {row[2]:.1f} °C")
                logger.info(f"  Average occupancy: {row[3]:.1f}")
                logger.info(f"  Records with weather data: {row[4]}")
            
            # Check extended information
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
                logger.info(f"Extended information check:")
                logger.info(f"  Records with term info: {row[0]}")
                logger.info(f"  Records with holiday info: {row[1]}")
                logger.info(f"  Records with time category: {row[2]}")
            
            # Verify data consistency
            expected_wide_count = fact_count // 4  # Each 4 fact records should correspond to 1 wide record
            if wide_count == expected_wide_count:
                logger.info("✅ Data flow verification passed: fact and wide table record counts match")
            else:
                logger.warning(f"⚠️  Data inconsistency: expected {expected_wide_count} wide records, actual {wide_count}")
            
            return {
                'fact_count': fact_count,
                'wide_count': wide_count,
                'expected_wide_count': expected_wide_count,
                'data_consistent': wide_count == expected_wide_count
            }
            
        except Exception as e:
            logger.error(f"Error verifying data flow: {str(e)}")
            raise
        finally:
            session.close()
    
    def run_full_test(self):
        """Run full test"""
        logger.info("🚀 Starting ETL process full test...")
        
        try:
            # 1. Generate and send test data
            test_data = self.generate_test_data(240)  # 20 time points * 3 rooms * 4 metrics
            self.send_test_data(test_data)
            
            # 2. Wait for message propagation
            logger.info("Waiting for message propagation...")
            time.sleep(5)
            
            # 3. Run Kafka consumer
            self.run_kafka_consumer_test(90)
            
            # 4. Wait for data storage
            logger.info("Waiting for data storage...")
            time.sleep(5)
            
            # 5. Run fact to wide table transformation
            transform_result = self.test_fact_to_wide_transform()
            
            # 6. Verify data flow
            verification_result = self.verify_data_flow()
            
            # 7. Test summary
            logger.info("🎉 ETL process test complete!")
            logger.info(f"Transformation result: {transform_result}")
            logger.info(f"Verification result: {verification_result}")
            
            if verification_result['data_consistent']:
                logger.info("✅ Test successful: ETL process working normally")
                return True
            else:
                logger.error("❌ Test failed: data inconsistency")
                return False
                
        except Exception as e:
            logger.error(f"❌ Test failed: {str(e)}")
            return False
        finally:
            if self.producer:
                self.producer.close()


def main():
    """Main function"""
    tester = ETLPipelineTester()
    
    try:
        success = tester.run_full_test()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"Test execution failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()