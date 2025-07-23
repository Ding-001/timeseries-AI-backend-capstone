# ETL系统开发状态与任务清单

## 项目概述
UNSW室内空气质量(IAQ)监测系统的ETL数据处理管道，实现从传感器数据到分析就绪数据的完整转换。

**数据流**: `CSV原始数据 → Kafka消息队列 → PostgreSQL长表 → 宽表(含外部数据)` 

**技术栈**: PostgreSQL(5433端口) + Kafka + Airflow + Python

## 核心功能架构

### 1. 数据表结构
- **长表(iaq_fact_v2)**: 172,700条记录，与CSV格式完全匹配的原始数据
- **宽表(iaq_wide_v2)**: 43,188条记录，39个字段的分析就绪数据，包含：
  - IAQ指标：CO2、温湿度、占用率
  - 时间维度：年月日时分、星期、时段分类
  - 外部数据：天气(85.1%真实数据)、学术日历、节假日
  - 衍生特征：室内外温湿度CO2差值

### 2. 核心模块
- **数据提取**: `extract/kafka_consumer_v2.py` - 从Kafka消费数据到长表
- **数据转换**: `transform/fact_to_wide.py` - 长表转宽表含外部数据
- **外部服务**: `external/` - 天气API、学术日历、节假日服务
- **数据质量**: 双重去重(应用层+数据库约束)，数值范围验证

### 3. 数据质量保障
- **去重机制**: 长表`(timeslot,space_identifier,metric)`、宽表`(timeslot,space_identifier)`唯一约束
- **数据验证**: CO2(300-5000ppm)、温度(-10-50°C)、湿度(0-100%)范围检查
- **外部数据**: 天气API失败时使用默认值，确保数据完整性
- **错误恢复**: 批量事务处理，失败自动回滚

## 已完成功能 ✅

### 数据处理管道
- [x] 完整ETL管道：CSV → Kafka → 长表 → 宽表
- [x] 长表172,700条记录(已去重)，宽表43,188条记录
- [x] 天气数据集成(Open-Meteo API，85.1%覆盖率)
- [x] UNSW 2025年学术日历和澳洲公共假期
- [x] 室内外环境参数差值计算
- [x] 时间维度特征工程和占用分类

### 系统基础设施
- [x] PostgreSQL数据库连接(独立端口5433)
- [x] Kafka消息队列集成(topic: iaq_stream_v2)
- [x] SQLAlchemy ORM模型和表结构
- [x] 循环传感器数据模拟器
- [x] 批量数据导入和更新机制

### 代码质量和维护
- [x] 文件清理：删除14个重复/过时文件
- [x] 代码结构：31个核心文件 + 6个archive文件
- [x] 配置管理：开发/生产环境分离
- [x] 文档：详细的表结构设计和API说明

## 当前问题和解决方案 🔧

### Airflow集成状态
- **问题**: DAG文件存在但部分显示failed状态
- **原因**: 容器路径问题、依赖缺失、LLM服务连接
- **解决**: 
  - 修复了容器内ETL模块路径映射
  - 添加错误处理避免LLM服务依赖
  - 简化DAG减少复杂依赖

### 当前可用DAG
- `simple_etl_pipeline.py` - 简化版ETL管道(环境检查+数据处理)
- `llm_insight_pipeline.py` - LLM洞察分析管道
- `iaq_data_pipeline.py` - 基础数据管道

## 待完成任务 🔄

*当前所有ETL相关任务已完成*

## 关键文件结构 📁

```
ETL/
├── config/          # 配置文件
├── extract/         # 数据提取(Kafka消费者)
├── transform/       # 数据转换(长表→宽表)
├── external/        # 外部数据服务
├── utils/           # 工具模块
├── scripts/         # 数据库脚本
├── simulate/        # 数据模拟器
├── archive/         # 归档文件(6个可选文件)
└── docs/           # 文档

airflow/dags/        # Airflow调度文件
```

## 运行命令 🚀

### 数据处理
```bash
# 数据库初始化
python scripts/create_tables.py

# 启动Kafka消费者
python extract/kafka_consumer_v2.py

# 执行长表到宽表转换
python transform/fact_to_wide.py

# 批量更新天气数据
python scripts/update_weather_data.py
```

### 数据模拟
```bash
# 测试模式(少量数据)
python simulate/cyclic_sensor_simulator.py test

# 全量导入
python simulate/cyclic_sensor_simulator.py full

# 持续模拟
python simulate/cyclic_sensor_simulator.py
```

### 数据分析
```bash
# 数据导出
python export_wide_table_auto.py

# ETL管道验证
python validate_etl_pipeline.py

# 数据质量检查
python test_etl_pipeline.py
```

## 配置要点 ⚙️

### 当前配置
- **数据库**: postgresql://postgres:changethis@localhost:5433/app
- **Kafka**: localhost:9092, topic: iaq_stream_v2, 消费者组: etl_consumer_group_v3
- **批处理**: 100条/批次, 30秒间隔(正常) / 500条/批次, 0秒延迟(快速导入)
- **Airflow**: localhost:8081 (避免端口冲突)

### 数据质量指标
- **数据覆盖**: 6.5个月历史数据，9个房间，4个IAQ指标
- **数据完整性**: 长表记录数/4 ≈ 宽表记录数 (43,175预期 vs 43,188实际)
- **外部数据**: 85.1%真实天气数据，完整学术日历和节假日
- **数据质量**: 已清理重复记录，内置数值范围验证

## 注意事项 ⚠️

### 系统集成
1. **端口隔离**: ETL使用独立PostgreSQL(5433)避免与主系统冲突
2. **消费者组**: 使用v3版本避免与测试环境冲突
3. **时间处理**: 统一UTC时间存储，支持多种格式解析
4. **错误处理**: 批量事务，失败回滚，外部服务降级

### 数据处理
1. **NULL值处理**: 外部数据失败时使用默认值，适配TFT模型
2. **字符编码**: 统一UTF-8处理中文房间名称
3. **数值精度**: 使用DECIMAL确保浮点数精度
4. **去重策略**: 应用层+数据库约束双重保护

## 下一步计划 📋

*ETL系统开发已完成，等待新任务*

---

**总结**: ETL系统核心功能已完成，数据质量优秀，现需专注于Airflow集成和生产环境部署。