# ETL数据库配置文档

## PostgreSQL数据库配置

### 连接信息
- **主机**: localhost
- **端口**: 5433
- **数据库名**: app
- **用户名**: postgres
- **密码**: changethis
- **容器名**: etl_db_1

### 完整连接字符串
```
postgresql://postgres:changethis@localhost:5433/app
```

### Docker容器信息
- **镜像**: postgres:13-alpine
- **健康检查**: pg_isready -U postgres -d app
- **数据卷**: postgres_data_etl

## Kafka配置

### 连接信息
- **Bootstrap Server**: localhost:9092
- **Topic**: iaq_stream_v2
- **Consumer Group**: etl_consumer_group_v2
- **容器名**: etl_kafka_1

### Kafka UI
- **访问地址**: http://localhost:8082
- **容器名**: etl_kafka-ui_1

### Zookeeper
- **端口**: 2181
- **容器名**: etl_zookeeper_1

## 服务启动命令

### 启动所有ETL服务
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL
docker-compose -f docker-compose-etl.yml up -d
```

### 查看服务状态
```bash
docker-compose -f docker-compose-etl.yml ps
```

### 停止服务
```bash
docker-compose -f docker-compose-etl.yml down
```

### 查看数据库日志
```bash
docker logs etl_db_1
```

### 连接到数据库
```bash
# 使用docker exec
docker exec -it etl_db_1 psql -U postgres -d app

# 使用psql直接连接
PGPASSWORD=changethis psql -h localhost -p 5433 -U postgres -d app
```

## 数据库表结构

### 主要表
1. **iaq_fact_v2** - IAQ长表（与CSV格式完全匹配）
2. **iaq_wide_v2** - IAQ宽表（含扩展信息）
3. **unsw_academic_calendar** - UNSW校历表
4. **australia_public_holidays** - 澳洲节假日表
5. **etl_job_log** - ETL任务日志表

### 创建表结构
```bash
# 运行创建表脚本
python /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/ETL/create_tables.py
```

## 注意事项
1. 端口5433是为了避免与主项目的PostgreSQL（端口5432）冲突
2. 所有容器名都有etl_前缀，以区分主项目容器
3. 数据卷postgres_data_etl独立于主项目，确保数据隔离
4. 生产环境应使用更强的密码和密钥管理服务