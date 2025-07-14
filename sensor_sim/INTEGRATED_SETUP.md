# 集成环境启动指南

## 🚀 一键启动所有服务

现在所有服务都已集成到主项目的docker-compose.yml中！

### 启动完整环境

```bash
# 启动所有服务
docker-compose up -d

# 或者只启动需要的服务
docker-compose up -d db backend frontend kafka zookeeper kafka-ui
```

### 服务端口映射

| 服务 | 端口 | 访问地址 | 说明 |
|------|------|----------|------|
| 前端 | 5173 | http://localhost:5173 | React开发服务器 |
| 后端API | 8000 | http://localhost:8000 | FastAPI服务 |
| PostgreSQL | 5432 | localhost:5432 | 数据库 |
| Adminer | 8080 | http://localhost:8080 | 数据库管理 |
| Kafka | 9092 | localhost:9092 | 消息队列 |
| Kafka UI | 8081 | http://localhost:8081 | Kafka管理界面 |
| MailCatcher | 1080 | http://localhost:1080 | 邮件捕获 |

### 传感器模拟器

```bash
# 启动传感器模拟器
python sensor_sim/run_sensor_sim.py --acceleration-factor 100 --batch-size 5

# 查看实时消息
python tools/kafka/kafka_consumer.py

# 测试Kafka连接
python tools/kafka/test_kafka_connection.py
```

## 🔧 常用操作

### 查看服务状态
```bash
docker-compose ps
```

### 查看日志
```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f kafka
docker-compose logs -f backend
```

### 重启服务
```bash
# 重启Kafka相关服务
docker-compose restart zookeeper kafka kafka-ui

# 重启后端服务
docker-compose restart backend
```

### 停止服务
```bash
# 停止所有服务
docker-compose down

# 停止并删除数据卷
docker-compose down -v
```

## 📊 健康检查

所有服务都配置了健康检查：

- **PostgreSQL**: 检查数据库连接
- **Backend**: 检查API健康端点
- **Kafka**: 检查topic列表

服务会等待依赖服务健康后再启动。

## 🔍 故障排除

### Kafka相关问题
```bash
# 检查Kafka状态
docker exec 9900-kafka-1 kafka-topics --list --bootstrap-server localhost:9092

# 查看消费者组
docker exec 9900-kafka-1 kafka-consumer-groups --list --bootstrap-server localhost:9092
```

### 端口冲突
如果端口被占用，可以修改docker-compose.yml中的端口映射：
```yaml
ports:
  - "新端口:容器端口"
```

### 数据持久化
数据卷配置：
- `postgres_data`: PostgreSQL数据
- `kafka_data`: Kafka消息数据  
- `zookeeper_data`: Zookeeper数据

## 🎯 开发工作流

1. **启动环境**: `docker-compose up -d`
2. **开发前端**: 代码自动热重载
3. **开发后端**: 修改代码后需重启容器
4. **测试数据流**: 运行传感器模拟器
5. **查看数据**: 使用Adminer或Kafka UI

## 📝 环境变量

可以通过.env文件配置：

```bash
# .env文件示例
POSTGRES_PASSWORD=your_password
SECRET_KEY=your_secret_key
OPENAI_API_KEY=your_openai_key
ENVIRONMENT=development
```

现在整个项目环境完全集成，一个命令就能启动所有服务！