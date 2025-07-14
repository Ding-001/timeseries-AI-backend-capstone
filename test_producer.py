#!/usr/bin/env python3
"""
简单的测试生产者 - 发送几条测试消息到Kafka
"""

import json
import time
from datetime import datetime
from kafka import KafkaProducer

def send_test_messages():
    """发送测试消息"""
    producer = KafkaProducer(
        bootstrap_servers=['localhost:9092'],
        value_serializer=lambda v: json.dumps(v).encode('utf-8'),
        key_serializer=lambda k: k.encode('utf-8') if k else None
    )
    
    # 创建测试消息
    test_messages = [
        {
            "Timeslot": "2025-07-13T22:45:00+10:00",
            "SpaceIdentifier": "Room-001", 
            "Building": "TestBuilding",
            "Level": "Level-1",
            "Metric": "CO2",
            "Value": 450.5
        },
        {
            "Timeslot": "2025-07-13T22:45:15+10:00",
            "SpaceIdentifier": "Room-002",
            "Building": "TestBuilding", 
            "Level": "Level-1",
            "Metric": "CO2",
            "Value": 380.2
        },
        {
            "Timeslot": "2025-07-13T22:45:30+10:00",
            "SpaceIdentifier": "Room-003",
            "Building": "TestBuilding",
            "Level": "Level-2", 
            "Metric": "CO2",
            "Value": 420.7
        }
    ]
    
    print("Sending test messages to Kafka...")
    
    for i, message in enumerate(test_messages):
        key = message["SpaceIdentifier"]
        
        # 发送消息
        future = producer.send('iaq_stream', value=message, key=key)
        
        # 等待确认
        try:
            record_metadata = future.get(timeout=10)
            print(f"✅ Message {i+1} sent - Topic: {record_metadata.topic}, Partition: {record_metadata.partition}, Offset: {record_metadata.offset}")
        except Exception as e:
            print(f"❌ Failed to send message {i+1}: {e}")
        
        time.sleep(1)
    
    # 确保所有消息都发送了
    producer.flush()
    producer.close()
    
    print("All test messages sent!")

if __name__ == "__main__":
    send_test_messages()