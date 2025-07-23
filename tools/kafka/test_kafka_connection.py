#!/usr/bin/env python3
"""
测试Kafka连接
"""

import json
import time
import sys
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError


def test_kafka_connection():
    """测试Kafka连接"""
    print("Testing Kafka connection...")
    
    # 测试生产者
    try:
        producer = KafkaProducer(
            bootstrap_servers=['localhost:9092'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            key_serializer=lambda k: k.encode('utf-8') if k else None
        )
        print("✓ Kafka producer created successfully")
        
        # 发送测试消息
        test_message = {
            'test': True,
            'message': 'Hello Kafka!',
            'timestamp': time.time()
        }
        
        future = producer.send('iaq_stream', value=test_message, key='test')
        record_metadata = future.get(timeout=10)
        
        print(f"✓ Message sent to topic: {record_metadata.topic}")
        print(f"✓ Partition: {record_metadata.partition}")
        print(f"✓ Offset: {record_metadata.offset}")
        
        producer.close()
        
    except Exception as e:
        print(f"✗ Producer test failed: {e}")
        return False
    
    # 测试消费者
    try:
        consumer = KafkaConsumer(
            'iaq_stream',
            bootstrap_servers=['localhost:9092'],
            auto_offset_reset='latest',
            enable_auto_commit=True,
            group_id='test-group',
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            consumer_timeout_ms=5000
        )
        print("✓ Kafka consumer created successfully")
        
        # 发送另一条测试消息
        producer2 = KafkaProducer(
            bootstrap_servers=['localhost:9092'],
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        
        test_message2 = {
            'test': True,
            'message': 'Consumer test message',
            'timestamp': time.time()
        }
        
        producer2.send('iaq_stream', value=test_message2)
        producer2.flush()
        producer2.close()
        
        # 尝试消费消息
        messages_received = 0
        for message in consumer:
            print(f"✓ Message received: {message.value}")
            messages_received += 1
            if messages_received >= 1:
                break
        
        consumer.close()
        
        if messages_received > 0:
            print(f"✓ Successfully received {messages_received} message(s)")
        else:
            print("⚠ No messages received (this might be normal)")
            
    except Exception as e:
        print(f"✗ Consumer test failed: {e}")
        return False
    
    return True


def check_kafka_topics():
    """检查Kafka主题"""
    print("\nChecking Kafka topics...")
    
    try:
        from kafka.admin import KafkaAdminClient
        
        admin_client = KafkaAdminClient(
            bootstrap_servers=['localhost:9092']
        )
        
        topics = admin_client.list_topics()
        print(f"✓ Available topics: {list(topics)}")
        
        if 'iaq_stream' in topics:
            print("✓ iaq_stream topic exists")
        else:
            print("⚠ iaq_stream topic does not exist")
            
    except Exception as e:
        print(f"✗ Error checking topics: {e}")
        return False
    
    return True


def main():
    """主函数"""
    print("=" * 50)
    print("Kafka Connection Test")
    print("=" * 50)
    
    # 检查主题
    topics_ok = check_kafka_topics()
    
    # 测试连接
    connection_ok = test_kafka_connection()
    
    print("\n" + "=" * 50)
    if topics_ok and connection_ok:
        print("✓ All Kafka tests passed!")
        print("✓ Kafka is ready for sensor simulator")
        return 0
    else:
        print("✗ Some Kafka tests failed")
        print("Please check if Kafka is running:")
        print("  docker-compose -f kafka-docker-compose.yml ps")
        return 1


if __name__ == '__main__':
    sys.exit(main())