#!/usr/bin/env python3
"""
IAQ Consumer Manager

Manages the Kafka consumer for IAQ data processing into PostgreSQL ODS long table.
Supports both standalone execution and Docker containerization.
"""

import argparse
import logging
import os
import sys
import signal
import time
from typing import Optional

# Add app directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.kafka_consumer import IAQKafkaConsumer
from app.core.config import settings


# Global variable for graceful shutdown
consumer_manager: Optional[IAQKafkaConsumer] = None


def setup_logging(log_level: str = "INFO") -> None:
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger = logging.getLogger(__name__)
    logger.info(f"Received signal {signum}, shutting down gracefully...")
    if consumer_manager and consumer_manager.consumer:
        consumer_manager.consumer.close()
    sys.exit(0)


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="IAQ Kafka Consumer Manager")
    parser.add_argument(
        "--bootstrap-servers",
        default=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
        help="Kafka bootstrap servers"
    )
    parser.add_argument(
        "--topic",
        default=os.getenv("KAFKA_TOPIC", "iaq_stream"),
        help="Kafka topic to consume"
    )
    parser.add_argument(
        "--group-id",
        default=os.getenv("KAFKA_GROUP_ID", "iaq_consumer"),
        help="Kafka consumer group ID"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=int(os.getenv("KAFKA_BATCH_SIZE", "100")),
        help="Batch size for processing messages"
    )
    parser.add_argument(
        "--max-messages",
        type=int,
        default=None,
        help="Maximum number of messages to consume (default: infinite)"
    )
    parser.add_argument(
        "--log-level",
        default=os.getenv("LOG_LEVEL", "INFO"),
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level"
    )
    parser.add_argument(
        "--health-check",
        action="store_true",
        help="Perform health check and exit"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    # Setup signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Initialize consumer
        global consumer_manager
        consumer_manager = IAQKafkaConsumer(
            bootstrap_servers=args.bootstrap_servers,
            topic=args.topic,
            group_id=args.group_id,
            batch_size=args.batch_size
        )
        
        # Health check mode
        if args.health_check:
            stats = consumer_manager.get_stats()
            logger.info(f"Health check: {stats}")
            return
        
        # Log configuration
        logger.info("Starting IAQ Consumer Manager")
        logger.info(f"Bootstrap servers: {args.bootstrap_servers}")
        logger.info(f"Topic: {args.topic}")
        logger.info(f"Group ID: {args.group_id}")
        logger.info(f"Batch size: {args.batch_size}")
        logger.info(f"Database: {settings.POSTGRES_SERVER}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}")
        
        # Start consuming
        consumer_manager.start()
        
        # Keep running
        try:
            while consumer_manager.running:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        finally:
            consumer_manager.stop()
        
    except Exception as e:
        logger.error(f"Consumer manager failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()