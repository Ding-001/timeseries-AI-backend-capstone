# 🚀 IAQ数据流水线 Docker 部署指南

## 概述

本项目实现了完整的IAQ（室内空气质量）数据处理流水线，包含：

- **Module A**: 传感器数据模拟器 (Producer-SIM)
- **Module B**: Kafka消息队列集群
- **Module C**: 消费者-PostgreSQL入库 (Consumer-PG)
- **Web界面**: FastAPI后端 + 管理界面

## 🏗️ 架构图

```
📊 传感器模拟器 → 📨 Kafka → 🔄 消费者 → 🗄️ PostgreSQL → 🌐 Web API
   (Module A)    (Module B)   (Module C)     数据库      后端界面
```

## 🚀 快速启动

### 方法1: 一键启动完整流水线

```bash
# 启动完整数据流水线
chmod +x start_full_pipeline.sh
./start_full_pipeline.sh
```

### 方法2: 分步骤启动

```bash
# 1. 启动基础设施（数据库、Kafka、后端）
docker-compose up -d --build db kafka zookeeper backend

# 2. 等待服务启动完成（约30秒）
docker-compose ps

# 3. 启动完整流水线（包含传感器模拟器和消费者）
docker-compose --profile full up -d --build
```

### 方法3: 只启动基础服务（手动测试）

```bash
# 只启动基础设施，手动运行传感器和消费者
docker-compose up -d --build db kafka zookeeper backend
```

## 📊 服务访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 🌐 后端API | http://localhost:8000 | FastAPI接口和文档 |
| 📨 Kafka UI | http://localhost:8081 | Kafka集群管理界面 |
| 🗄️ Adminer | http://localhost:8080 | 数据库管理界面 |
| 📧 邮件捕获器 | http://localhost:1080 | 开发邮件测试工具 |

## 📈 数据流监控

### 查看实时日志

```bash
# 查看传感器模拟器日志
docker-compose logs -f sensor-simulator

# 查看消费者日志
docker-compose logs -f iaq-consumer

# 查看所有服务日志
docker-compose --profile full logs -f
```

### 数据库检查

```bash
# 连接到数据库检查数据
docker-compose exec db psql -U postgres -d app

# 查看数据量统计
docker-compose exec db psql -U postgres -d app -c "
SELECT metric, COUNT(*) as count 
FROM iaq_fact 
GROUP BY metric 
ORDER BY count DESC;
"
```

## 🎛️ 配置选项

### 传感器模拟器配置

编辑 `sensor_sim/config.yaml`:

```yaml
simulation:
  acceleration_factor: 5      # 时间加速倍数
  loop_forever: false        # 是否循环发送
  batch_size: 1              # 批量大小
  
  # 启用/禁用特定传感器类型
  worksheets:
    - name: "CO2"
      metric: "CO2"
      enabled: true
    - name: "Humidity"
      metric: "Humidity"
      enabled: true
    # ... 其他传感器
```

### 消费者配置

通过环境变量配置：

```bash
# 在docker-compose.yml中修改
environment:
  - KAFKA_GROUP_ID=production_iaq_consumer
  - KAFKA_BATCH_SIZE=100
  - KAFKA_BATCH_TIMEOUT=5.0
```

## 🛠️ 开发模式

### 代码热重载

传感器模拟器和后端支持代码热重载：

```bash
# 修改代码后自动重启服务
docker-compose --profile full up -d --build
```

### 独立测试

```bash
# 只运行基础设施
docker-compose up -d db kafka zookeeper backend

# 手动运行传感器模拟器
cd sensor_sim && python run_sensor_sim.py

# 手动运行消费者
cd Backend/backend && python consumer_manager.py start
```

## 📊 性能监控

### 系统状态检查

```bash
# 检查所有服务状态
docker-compose --profile full ps

# 检查服务健康状态
docker-compose --profile full exec backend curl -f http://localhost:8000/api/v1/utils/health-check/
```

### 数据处理统计

```bash
# 查看Kafka主题信息
docker-compose exec kafka kafka-topics --bootstrap-server localhost:9092 --describe --topic iaq_stream

# 查看消费者组状态
docker-compose exec kafka kafka-consumer-groups --bootstrap-server localhost:9092 --describe --group production_iaq_consumer
```

## 🔧 故障排除

### 常见问题

1. **端口冲突**
   ```bash
   # 检查端口占用
   lsof -i :5432  # PostgreSQL
   lsof -i :9092  # Kafka
   lsof -i :8000  # Backend
   ```

2. **服务启动顺序**
   ```bash
   # 确保按顺序启动
   docker-compose up -d db zookeeper
   sleep 10
   docker-compose up -d kafka
   sleep 20
   docker-compose up -d backend
   sleep 10
   docker-compose --profile full up -d
   ```

3. **网络连接问题**
   ```bash
   # 检查Docker网络
   docker network ls
   docker network inspect 9900_default
   ```

### 重置系统

```bash
# 停止所有服务并清理数据
docker-compose --profile full down -v

# 重新构建并启动
docker-compose --profile full up -d --build
```

## 📝 数据模式

### IAQ数据表结构

```sql
CREATE TABLE iaq_fact (
    id SERIAL PRIMARY KEY,
    ts VARCHAR NOT NULL,           -- 时间戳
    building VARCHAR(50),          -- 建筑物
    space VARCHAR(100) NOT NULL,   -- 空间标识
    level VARCHAR(50),             -- 楼层
    metric VARCHAR(50) NOT NULL,   -- 指标类型
    value DOUBLE PRECISION NOT NULL, -- 数值
    kafka_offset INTEGER,          -- Kafka偏移量
    created_at VARCHAR NOT NULL    -- 创建时间
);
```

### 支持的指标类型

- `CO2`: 二氧化碳浓度 (ppm)
- `Humidity`: 湿度百分比 (%)
- `Temperature1`: 温度传感器1 (°C)
- `Temperature2`: 温度传感器2 (°C)
- `Occupancy`: 占用率 (%)

## 🎯 扩展功能

### 添加新的传感器类型

1. 在Excel文件中添加新工作表
2. 更新 `sensor_sim/config.yaml`
3. 重启传感器模拟器

### 自定义数据处理

1. 修改 `Backend/backend/app/kafka_consumer.py`
2. 添加新的数据验证和转换逻辑
3. 重新构建消费者服务

---

## 🚀 现在就开始使用吧！

```bash
./start_full_pipeline.sh
```

数据将自动从传感器模拟器流向PostgreSQL数据库，整个流水线完全自动化运行！