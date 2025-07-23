# TFT预测系统 Airflow DAGs

本目录包含TFT室内空气质量预测系统的Airflow工作流定义。

## DAG概述

### 1. tft_prediction_dag.py
- **功能**: 主要预测流水线
- **调度**: 每2小时执行一次
- **任务**:
  - 系统健康检查
  - 数据可用性检查
  - 模型文件验证
  - 执行预测
  - 预测质量验证
  - 监控和警报
  - 数据清理
  - 成功通知

### 2. tft_maintenance_dag.py
- **功能**: 每日系统维护
- **调度**: 每天凌晨2点执行
- **任务**:
  - 每日健康检查
  - 系统备份
  - 系统清理
  - 系统诊断
  - 模型性能检查
  - 生成维护报告
  - 发送维护摘要

## 部署配置

### 1. Airflow变量配置

在Airflow Web UI中配置以下变量：

```bash
# 项目路径
TFT_PROJECT_PATH=/path/to/tft_forecast

# 数据库配置
DB_HOST=localhost
DB_PORT=5433
DB_NAME=app
DB_USER=postgres
DB_PASSWORD=changethis

# 质量阈值
MIN_QUALITY_SCORE=70.0
```

### 2. 环境准备

#### 安装依赖
```bash
# 安装Airflow
pip install apache-airflow[postgres,redis]

# 安装TFT项目依赖
pip install -r requirements.txt
```

#### 配置Airflow
```bash
# 初始化数据库
airflow db init

# 创建用户
airflow users create \
    --username admin \
    --firstname Admin \
    --lastname User \
    --role Admin \
    --email admin@yourcompany.com

# 设置DAG目录
export AIRFLOW__CORE__DAGS_FOLDER=/path/to/tft_forecast/airflow_dags
```

### 3. 连接配置

在Airflow Web UI中配置以下连接：

#### PostgreSQL连接
- **Connection ID**: `postgres_default`
- **Connection Type**: `Postgres`
- **Host**: `localhost`
- **Schema**: `app`
- **Login**: `postgres`
- **Password**: `changethis`
- **Port**: `5433`

### 4. 邮件通知配置

在 `airflow.cfg` 中配置SMTP设置：

```ini
[smtp]
smtp_host = smtp.gmail.com
smtp_starttls = True
smtp_ssl = False
smtp_user = your-email@gmail.com
smtp_password = your-app-password
smtp_port = 587
smtp_mail_from = your-email@gmail.com
```

## 监控和告警

### 1. DAG监控

- **Web UI**: 通过Airflow Web UI监控DAG运行状态
- **日志**: 查看任务日志了解详细执行情况
- **警报**: 配置邮件警报获取失败通知

### 2. 自定义指标

DAGs会推送以下指标到XCom：
- 系统健康状态
- 预测质量分数
- 警报数量
- 清理结果

### 3. 故障处理

#### 常见问题
1. **模型文件缺失**: 检查模型训练是否完成
2. **数据库连接失败**: 验证数据库服务状态
3. **系统资源不足**: 检查CPU/内存使用率
4. **预测质量下降**: 考虑模型重训练

#### 恢复策略
- **自动重试**: DAG配置了自动重试机制
- **备用任务**: 预测任务有Bash备用方案
- **跳过策略**: 维护任务允许部分失败

## 性能优化

### 1. 并行执行
- 检查任务并行执行提升效率
- 独立任务之间无依赖关系

### 2. 资源管理
- 设置任务超时避免无限等待
- 限制最大活跃运行数

### 3. 数据传递
- 使用XCom传递任务间数据
- 避免大数据对象传递

## 安全考虑

### 1. 凭证管理
- 使用Airflow变量存储敏感信息
- 避免在代码中硬编码密码

### 2. 访问控制
- 配置适当的用户角色
- 限制DAG编辑权限

### 3. 日志安全
- 避免在日志中泄露敏感信息
- 定期清理旧日志

## 扩展指南

### 1. 添加新任务
```python
def new_task_function(**context):
    # 任务逻辑
    pass

new_task = PythonOperator(
    task_id='new_task',
    python_callable=new_task_function,
    dag=dag
)

# 添加到依赖链
existing_task >> new_task
```

### 2. 集成外部系统
- **Slack通知**: 使用SlackWebhookOperator
- **监控系统**: 集成Prometheus/Grafana
- **工单系统**: 自动创建故障工单

### 3. 自定义传感器
```python
from airflow.sensors.base import BaseSensorOperator

class CustomSensor(BaseSensorOperator):
    def poke(self, context):
        # 自定义检查逻辑
        return True
```

## 故障排查

### 1. 查看日志
```bash
# 查看任务日志
airflow tasks log tft_prediction_pipeline run_prediction 2025-01-01

# 查看DAG日志
airflow dags show tft_prediction_pipeline
```

### 2. 手动测试
```bash
# 测试单个任务
airflow tasks test tft_prediction_pipeline run_prediction 2025-01-01

# 回填历史数据
airflow dags backfill tft_prediction_pipeline -s 2025-01-01 -e 2025-01-02
```

### 3. 调试模式
- 在开发环境设置debug=True
- 使用print语句输出调试信息
- 检查XCom数据传递

## 最佳实践

1. **幂等性**: 确保任务可重复执行
2. **原子性**: 每个任务应该是原子操作
3. **监控**: 添加充分的日志和监控
4. **文档**: 保持DAG和任务文档更新
5. **测试**: 在部署前充分测试DAG