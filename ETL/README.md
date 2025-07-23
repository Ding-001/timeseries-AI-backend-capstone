# ETL Module

独立的ETL（Extract, Transform, Load）模块，负责数据处理管道。

## 目录结构

```
ETL/
├── extract/          # 数据提取模块
│   ├── __init__.py
│   ├── sensor_data.py    # 传感器数据提取
│   ├── database.py       # 数据库数据提取
│   └── kafka_consumer.py # Kafka消息消费
├── transform/        # 数据转换模块
│   ├── __init__.py
│   ├── cleaning.py       # 数据清洗
│   ├── aggregation.py    # 数据聚合
│   └── feature_engineering.py # 特征工程
├── load/            # 数据加载模块
│   ├── __init__.py
│   ├── database.py       # 数据库加载
│   └── file_output.py    # 文件输出
├── pipelines/       # ETL流水线定义
│   ├── __init__.py
│   ├── iaq_pipeline.py   # IAQ数据管道
│   └── electricity_pipeline.py # 电力数据管道
├── config/          # 配置文件
│   ├── __init__.py
│   ├── settings.py       # 配置设置
│   └── database.py       # 数据库配置
├── utils/           # 工具函数
│   ├── __init__.py
│   ├── logger.py         # 日志工具
│   └── validators.py     # 数据验证
├── tests/           # 测试文件
│   ├── __init__.py
│   └── test_pipelines.py
└── requirements.txt  # 依赖包
```

## 与其他模块的关系

- **Backend**: 提供API接口触发ETL任务
- **Airflow**: 调度和监控ETL流水线
- **Data**: 存储原始数据和处理结果
- **LLM**: 使用ETL处理后的数据进行训练和推理

## 使用方式

1. **提取数据**: 从传感器、数据库或消息队列获取原始数据
2. **转换数据**: 清洗、聚合、特征工程等处理
3. **加载数据**: 将处理后的数据存储到目标系统
4. **流水线**: 将ETL步骤组合成完整的数据处理流水线