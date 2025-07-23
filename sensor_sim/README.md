# IAQ 传感器数据模拟器

## 概述

IAQ传感器数据模拟器是一个用于模拟实时传感器数据的工具，它可以读取IAQ（室内空气质量）数据文件，并按照指定的时间顺序和加速因子将数据发送到Kafka消息队列中。

## 功能特性

- 支持CSV和XLSX格式的数据文件
- 可配置的加速因子（如5×速率播放）
- 循环播放支持
- 批量发送优化
- 实时统计和日志打点
- 优雅退出机制（支持SIGINT/SIGTERM）
- 灵活的配置系统

## 安装

```bash
pip install -r requirements.txt
```

## 配置

配置文件 `config.yaml`:

```yaml
kafka:
  bootstrap_servers: "kafka:9092"
  topic: "iaq_stream"
  
simulation:
  data_path: "./data/data_preprocessing/data_set/C27 2025 IAQ data.xlsx"
  acceleration_factor: 5
  loop_forever: false
  batch_size: 1
  
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  stats_interval: 10  # seconds
```

## 使用方法

### 基本用法

```bash
# 使用默认配置
python -m sensor_sim.main

# 指定配置文件
python -m sensor_sim.main --config /path/to/config.yaml
```

### 命令行参数

```bash
# 覆盖数据文件路径
python -m sensor_sim.main --data-path /path/to/data.xlsx

# 设置加速因子
python -m sensor_sim.main --acceleration-factor 10

# 启用循环播放
python -m sensor_sim.main --loop

# 设置批量大小
python -m sensor_sim.main --batch-size 10

# 指定Kafka服务器
python -m sensor_sim.main --kafka-servers localhost:9092

# 指定Kafka主题
python -m sensor_sim.main --topic my_topic

# 干运行模式（不发送到Kafka）
python -m sensor_sim.main --dry-run
```

## 数据格式

输入数据文件应包含以下列：

- `Timeslot`: 时间戳
- `SpaceIdentifier`: 空间标识符
- `Metric`: 指标名称
- `Value`: 数值

## 输出格式

发送到Kafka的JSON消息格式：

```json
{
  "ts": "2025-01-01T12:00:00",
  "space": "Room_001",
  "metric": "CO2",
  "value": 450.5,
  "timestamp": 1704110400000
}
```

## 日志和监控

模拟器会定期打印统计信息：

```
Loop: 1 | Sent: 1000 | TPS: 85.2 | Success Rate: 99.8% | Latest TS: 2025-01-01T12:00:00 | Runtime: 120.5s
```

包含的信息：
- 当前循环次数
- 已发送消息数
- 每秒事务数(TPS)
- 成功率
- 最新时间戳
- 运行时间

## 注意事项

1. **内存使用**: 大CSV/XLSX文件会一次性加载到内存中，确保有足够的RAM
2. **网络优化**: 使用`batch_size > 1`可以减少网络交互次数
3. **时间精度**: 加速因子会影响时间间隔的精度
4. **信号处理**: 支持Ctrl+C或SIGTERM优雅退出

## 故障排除

1. **连接Kafka失败**: 检查Kafka服务器是否运行，网络连接是否正常
2. **数据文件读取失败**: 确认文件路径正确，格式符合要求
3. **内存不足**: 对于大文件，考虑增加系统内存或优化数据处理逻辑

## 开发和扩展

模块结构：
- `data_loader.py`: 数据加载和预处理
- `kafka_producer.py`: Kafka生产者封装
- `simulator.py`: 主要的模拟逻辑
- `main.py`: 命令行入口程序