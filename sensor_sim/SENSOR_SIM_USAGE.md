# IAQ传感器模拟器使用说明

## 概述

传感器模拟器已经成功实现，可以读取C27_2025_IAQ_data_long.xlsx文件并模拟实时数据发送到Kafka。

## 项目结构

```
sensor_sim/
├── __init__.py
├── config.yaml          # 配置文件
├── data_loader.py       # 数据加载器
├── kafka_producer.py    # Kafka生产者
├── simulator.py         # 主要模拟器逻辑
├── main.py             # 命令行入口
├── test_simulator.py   # 测试脚本
├── requirements.txt    # 依赖包
└── README.md          # 详细文档
```

## 功能特性

✅ **数据文件支持**: 兼容CSV和XLSX格式  
✅ **数据预处理**: 自动处理列名映射（PropertyValue → Value）  
✅ **时间模拟**: 支持加速因子（如5×速率）  
✅ **循环播放**: 支持数据循环播放  
✅ **批量发送**: 支持批量发送优化  
✅ **实时统计**: TPS、成功率、发送数量等统计  
✅ **优雅退出**: 支持SIGINT/SIGTERM信号处理  
✅ **日志记录**: 详细的日志记录和统计信息  

## 安装依赖

```bash
pip install pandas openpyxl kafka-python PyYAML
```

## 配置文件

`sensor_sim/config.yaml`:
```yaml
kafka:
  bootstrap_servers: "kafka:9092"
  topic: "iaq_stream"
  
simulation:
  data_path: "./data/data_preprocessing/data_set/ C27_2025_IAQ_data_long.xlsx"
  acceleration_factor: 5
  loop_forever: false
  batch_size: 1
  
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  stats_interval: 10
```

## 使用方法

### 1. 基本运行

```bash
# 使用默认配置
python run_sensor_sim.py

# 或者
python -m sensor_sim.main
```

### 2. 命令行参数

```bash
# 指定配置文件
python run_sensor_sim.py --config sensor_sim/config.yaml

# 覆盖数据文件
python run_sensor_sim.py --data-path "path/to/your/data.xlsx"

# 设置加速因子
python run_sensor_sim.py --acceleration-factor 10

# 启用循环播放
python run_sensor_sim.py --loop

# 设置批量大小
python run_sensor_sim.py --batch-size 5

# 指定Kafka配置
python run_sensor_sim.py --kafka-servers "localhost:9092" --topic "my_topic"
```

### 3. 测试运行

```bash
# 运行测试套件
python sensor_sim/test_simulator.py
```

## 数据处理

### 输入数据格式
- 文件: `C27_2025_IAQ_data_long.xlsx`
- 列: `BuildingIdentifier`, `SpaceIdentifier`, `Level`, `Timeslot`, `PropertyValue`
- 数据量: 172,100 行
- 时间范围: 2025-01-01 到 2025-04-14

### 输出JSON格式
```json
{
  "ts": "2025-01-01T00:00:00+11:00",
  "space": "K-C27-G04",
  "metric": "IAQ",
  "value": 412,
  "timestamp": 1704110400000,
  "buildingidentifier": "C27",
  "level": "G"
}
```

## 统计信息

模拟器运行时会显示实时统计:
```
Loop: 1 | Sent: 1000 | TPS: 85.2 | Success Rate: 99.8% | Latest TS: 2025-01-01T12:00:00 | Runtime: 120.5s
```

## 注意事项

1. **Kafka服务器**: 需要先启动Kafka服务器
2. **内存使用**: 大文件(~75MB)会全部加载到内存
3. **时间模拟**: 基于数据中的Timeslot字段计算时间间隔
4. **网络优化**: 使用批量发送减少网络开销

## 故障排除

### 常见错误

1. **NoBrokersAvailable**: Kafka服务器未启动或连接失败
2. **File not found**: 数据文件路径错误
3. **Memory error**: 内存不足，考虑增加系统内存

### 调试方法

1. 使用测试脚本验证组件功能
2. 检查日志文件 `sensor_sim.log`
3. 降低加速因子以减慢发送速度
4. 使用小批量测试数据

## 扩展建议

1. **数据源**: 支持数据库或API数据源
2. **协议**: 支持其他消息协议（如MQTT）
3. **监控**: 添加Prometheus指标
4. **配置**: 支持动态配置更新
5. **容错**: 增加重试和故障恢复机制