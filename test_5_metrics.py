#!/usr/bin/env python3
"""
发送5种指标的测试消息
"""

import json
import time
from datetime import datetime
from kafka import KafkaProducer

def send_5_metric_test():
    """发送5种指标的测试消息"""
    producer = KafkaProducer(
        bootstrap_servers=['localhost:9092'],
        value_serializer=lambda v: json.dumps(v).encode('utf-8'),
        key_serializer=lambda k: k.encode('utf-8') if k else None
    )
    
    # 5种指标的测试消息
    test_messages = [
        {
            "Timeslot": "2025-07-13T22:55:00+10:00",
            "SpaceIdentifier": "Test-Room-001", 
            "Building": "TestBuilding",
            "Level": "L1",
            "Metric": "CO2",
            "Value": 450.5
        },
        {
            "Timeslot": "2025-07-13T22:55:00+10:00",
            "SpaceIdentifier": "Test-Room-001",
            "Building": "TestBuilding", 
            "Level": "L1",
            "Metric": "Humidity",
            "Value": 65.8
        },
        {
            "Timeslot": "2025-07-13T22:55:00+10:00",
            "SpaceIdentifier": "Test-Room-001",
            "Building": "TestBuilding",
            "Level": "L1", 
            "Metric": "Temperature1",
            "Value": 22.5
        },
        {
            "Timeslot": "2025-07-13T22:55:00+10:00",
            "SpaceIdentifier": "Test-Room-001",
            "Building": "TestBuilding",
            "Level": "L1", 
            "Metric": "Temperature2",
            "Value": 23.1
        },
        {
            "Timeslot": "2025-07-13T22:55:00+10:00",
            "SpaceIdentifier": "Test-Room-001",
            "Building": "TestBuilding",
            "Level": "L1", 
            "Metric": "Occupancy",
            "Value": 75.3
        }
    ]
    
    print("Sending 5-metric test messages to Kafka...")
    
    for i, message in enumerate(test_messages):
        key = message["SpaceIdentifier"]
        
        # 发送消息
        future = producer.send('iaq_stream', value=message, key=key)
        
        # 等待确认
        try:
            record_metadata = future.get(timeout=10)
            print(f"✅ {message['Metric']} message sent - Partition: {record_metadata.partition}, Offset: {record_metadata.offset}")
        except Exception as e:
            print(f"❌ Failed to send {message['Metric']} message: {e}")
        
        time.sleep(0.5)
    
    # 确保所有消息都发送了
    producer.flush()
    producer.close()
    
    print("All 5-metric test messages sent!")

if __name__ == "__main__":
    send_5_metric_test()