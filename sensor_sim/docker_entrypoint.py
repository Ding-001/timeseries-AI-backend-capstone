#!/usr/bin/env python3
"""
Docker container entry point
handle environment variables and start sensor simulator
"""

import os
import yaml
import sys
from pathlib import Path


def update_config_with_env():
    """update config file with environment variables"""
    config_path = Path("config.yaml")

    # read config file
    with open(config_path, 'r') as f:
        config_content = f.read()

    # replace environment variables
    kafka_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
    kafka_topic = os.getenv('KAFKA_TOPIC', 'iaq_stream')

    # simple string replacement
    config_content = config_content.replace(
        '${KAFKA_BOOTSTRAP_SERVERS:-localhost:9092}',
        kafka_servers
    )
    config_content = config_content.replace(
        '${KAFKA_TOPIC:-iaq_stream}',
        kafka_topic
    )

    # write back to config file
    with open(config_path, 'w') as f:
        f.write(config_content)

    print(f"Updated config: Kafka={kafka_servers}, Topic={kafka_topic}")


def main():
    """main function"""
    print("Starting IAQ Sensor Simulator in Docker...")

    # update config
    update_config_with_env()

    # wait for Kafka to be ready
    import time
    print("Waiting for Kafka to be ready...")
    time.sleep(10)

    # launch sensor simulator
    print("Launching sensor simulator...")

    # directly import and run main function, avoid module import issue
    try:
        from main import main as sensor_main
        sensor_main()
    except ImportError as e:
        print(f"Import error: {e}")
        # downgrade to system call
        os.system("python main.py")


if __name__ == "__main__":
    main()
