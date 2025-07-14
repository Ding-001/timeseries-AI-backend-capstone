# 项目工具集

本目录包含项目开发和运维过程中使用的各种工具脚本。

## 📁 目录结构

```
tools/
├── kafka/           # Kafka相关工具
│   ├── test_kafka_connection.py  # Kafka连接测试
│   └── kafka_consumer.py         # Kafka消息查看器
└── README.md        # 本文件
```

## 🔧 Kafka工具

### test_kafka_connection.py
**用途**: 测试Kafka集群连接状态
```bash
cd tools/kafka
python test_kafka_connection.py
```

**功能**:
- 测试Kafka生产者连接
- 测试Kafka消费者连接  
- 检查主题列表
- 发送和接收测试消息

### kafka_consumer.py
**用途**: 实时查看Kafka消息
```bash
cd tools/kafka
python kafka_consumer.py
```

**功能**:
- 订阅iaq_stream主题
- 实时显示消息内容
- 显示消息统计信息
- 支持Ctrl+C优雅退出

## 🚀 使用前提

1. 确保Kafka服务已启动:
   ```bash
   docker-compose up -d zookeeper kafka
   ```

2. 安装Python依赖:
   ```bash
   pip install kafka-python
   ```

## 📊 常见用法

### 调试数据流
1. 启动消费者: `python tools/kafka/kafka_consumer.py`
2. 启动传感器模拟器: `python run_sensor_sim.py`
3. 观察消息流动情况

### 验证环境
1. 运行连接测试: `python tools/kafka/test_kafka_connection.py`
2. 检查所有组件是否正常工作

## 📝 注意事项

- 这些工具主要用于开发和调试
- 生产环境建议使用Kafka UI界面 (http://localhost:8081)
- 如需修改Kafka配置，请编辑docker-compose.yml