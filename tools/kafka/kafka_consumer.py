#!/usr/bin/env python3
"""
Kafka consumer - for viewing messages sent by sensor simulator
"""

import json
import sys
from kafka import KafkaConsumer
from kafka.errors import KafkaError


def main():
    print("Starting Kafka Consumer...")
    print("=" * 50)

    try:
        # create consumer
        consumer = KafkaConsumer(
            'iaq_stream',
            bootstrap_servers=['localhost:9092'],
            auto_offset_reset='earliest',  # start from earliest message
            enable_auto_commit=True,
            group_id='sensor-data-viewer',
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            key_deserializer=lambda m: m.decode('utf-8') if m else None
        )

        print("Connected to Kafka")
        print("Subscribed to topic: iaq_stream")
        print("Waiting for messages...")
        print("=" * 50)

        message_count = 0

        # consume messages
        for message in consumer:
            message_count += 1

            # print message information
            print(f"Message #{message_count}")
            print(f"Partition: {message.partition}")
            print(f"Offset: {message.offset}")
            print(f"Key: {message.key}")
            print(f"Value: {json.dumps(message.value, indent=2)}")
            print("-" * 30)

            # print statistics every 10 messages
            if message_count % 10 == 0:
                print(f"Received {message_count} messages so far...")
                print("-" * 30)

            # limit display to first 50 messages, avoid too many outputs
            if message_count >= 50:
                print("Reached 50 messages limit. Consumer will continue running...")
                print("Press Ctrl+C to stop")

        consumer.close()

    except KeyboardInterrupt:
        print("\nConsumer stopped by user")

    except Exception as e:
        print(f"Error: {e}")
        return 1

    print(f"\nTotal messages received: {message_count}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
