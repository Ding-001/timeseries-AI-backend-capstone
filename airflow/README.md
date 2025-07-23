# Airflow 调度服务

> 基于Apache Airflow的智能建筑数据处理和预测任务调度系统

## 🎯 功能概述

本Airflow服务负责调度和管理以下工作流：

- **IAQ数据处理流水线**: TFT模型训练、预测和评估
- **LLM洞察分析流水线**: 智能洞察生成和报告
- **数据质量监控**: 自动化数据质量检查
- **系统维护任务**: 清理旧文件、备份数据等

## 🚀 快速开始

### 1. 启动服务

```bash
cd airflow
./start.sh
```

### 2. 访问Web UI

- **地址**: http://localhost:8080
- **用户名**: admin
- **密码**: admin123

### 3. 查看DAGs

系统包含以下预定义的DAGs：

- `iaq_data_pipeline`: IAQ数据处理流水线 (每6小时)
- `llm_insight_pipeline`: LLM洞察分析流水线 (每12小时)

## 📁 目录结构

```
airflow/
├── dags/                    # DAG定义文件
│   ├── iaq_data_pipeline.py        # IAQ数据处理流水线
│   └── llm_insight_pipeline.py     # LLM洞察分析流水线
├── config/                  # 配置文件
│   └── airflow.cfg              # Airflow主配置
├── logs/                    # 日志文件 (自动生成)
├── plugins/                 # 自定义插件
├── scripts/                 # 辅助脚本
├── docker-compose.yml       # Docker Compose配置
├── .env                     # 环境变量
├── requirements.txt         # Python依赖
├── start.sh                 # 启动脚本
└── README.md               # 本文档
```

## 🔧 服务架构

### 容器服务

- **airflow-webserver**: Web UI界面 (端口8080)
- **airflow-scheduler**: 任务调度器
- **airflow-worker**: 任务执行器
- **airflow-triggerer**: 触发器服务
- **postgres**: 元数据数据库 (端口5432)
- **redis**: 消息队列 (端口6379)

### 网络配置

- **内部网络**: 所有Airflow服务通过内部网络通信
- **外部访问**: 仅Web UI和数据库端口对外开放
- **项目集成**: 通过文件卷挂载访问项目数据

## 📋 DAG详解

### 1. IAQ数据处理流水线 (`iaq_data_pipeline`)

**调度**: 每6小时运行一次

**任务流程**:
```
数据预处理 → 多维度数据适配 → 模型训练 → 提取归一化参数 → 执行预测 → 模型评估 → 数据质量检查 → 发送通知
```

**功能**:
- 自动化TFT模型训练流程
- 预测结果生成和验证
- 数据质量监控和告警

### 2. LLM洞察分析流水线 (`llm_insight_pipeline`)

**调度**: 每12小时运行一次

**任务流程**:
```
检查LLM服务 → 启动LLM服务 → 生成洞察分析 → 生成报告 → 清理旧文件
```

**功能**:
- 智能洞察分析生成
- 自动化报告生成
- 历史数据清理

## 🛠️ 常用操作

### 管理命令

```bash
# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f airflow-webserver
docker-compose logs -f airflow-scheduler

# 重启服务
docker-compose restart

# 停止服务
docker-compose down

# 完全重建
docker-compose down -v
docker-compose up -d --build
```

### DAG管理

```bash
# 进入Airflow容器
docker-compose exec airflow-webserver bash

# 列出DAGs
airflow dags list

# 测试DAG
airflow dags test iaq_data_pipeline 2025-01-01

# 手动触发DAG
airflow dags trigger iaq_data_pipeline
```

### 数据库操作

```bash
# 连接PostgreSQL
docker-compose exec postgres psql -U airflow -d airflow

# 查看连接
SELECT * FROM connection;

# 查看任务历史
SELECT * FROM task_instance ORDER BY start_date DESC LIMIT 10;
```

## 🔐 安全配置

### 默认密码更改

1. 修改 `.env` 文件中的用户密码：
```bash
_AIRFLOW_WWW_USER_USERNAME=your_username
_AIRFLOW_WWW_USER_PASSWORD=your_secure_password
```

2. 重启服务：
```bash
docker-compose restart
```

### Fernet密钥

系统使用Fernet密钥加密敏感数据。如需更换：

```bash
# 生成新密钥
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# 更新.env文件
AIRFLOW__CORE__FERNET_KEY=your_new_key
```

## 📊 监控和日志

### Web UI监控

访问 http://localhost:8080 查看：
- DAG运行状态
- 任务执行历史
- 系统性能指标
- 错误日志

### 日志文件

- **任务日志**: `./logs/dag_id/task_id/execution_date/`
- **调度器日志**: `./logs/scheduler/`
- **Web服务器日志**: `./logs/webserver/`

### 性能监控

```bash
# 查看资源使用
docker stats

# 查看磁盘使用
du -sh logs/

# 清理旧日志
find logs/ -name "*.log" -mtime +7 -delete
```

## 🚨 故障排除

### 常见问题

1. **服务启动失败**
   - 检查Docker是否运行
   - 确认端口8080未被占用
   - 查看日志: `docker-compose logs`

2. **DAG导入失败**
   - 检查Python语法错误
   - 确认依赖包已安装
   - 查看调度器日志

3. **任务执行失败**
   - 检查文件路径是否正确
   - 确认项目目录挂载正常
   - 查看任务日志

4. **数据库连接问题**
   - 检查PostgreSQL服务状态
   - 确认连接字符串正确
   - 重启数据库服务

### 重置环境

```bash
# 完全重置（删除所有数据）
docker-compose down -v
docker system prune -a
./start.sh
```

## 🔄 集成说明

### 与其他服务的集成

- **Backend**: 可通过API调用后端服务
- **LLM**: 调用LLM服务进行洞察分析
- **数据目录**: 直接访问项目数据文件
- **传感器模拟**: 可启动传感器数据模拟

### 环境变量

系统可通过环境变量配置项目路径：

```bash
PROJECT_ROOT=/opt/airflow/project_root
DATA_DIR=/opt/airflow/project_root/data
PREDICTION_DIR=/opt/airflow/project_root/data/prediction
LLM_DIR=/opt/airflow/project_root/LLM
```

## 📚 扩展开发

### 添加新DAG

1. 在 `dags/` 目录创建新的Python文件
2. 定义DAG和任务
3. 重启调度器或等待自动加载

### 自定义插件

1. 在 `plugins/` 目录创建插件
2. 实现自定义Operator或Hook
3. 在DAG中使用自定义组件

### 连接配置

通过Web UI添加外部服务连接：
- Admin → Connections → Create
- 配置数据库、API等连接信息

## 📈 性能优化

### 资源配置

根据系统资源调整 `.env` 文件中的配置：

```bash
# 调整并发数
AIRFLOW__CORE__PARALLELISM=32
AIRFLOW__CORE__DAG_CONCURRENCY=16

# 调整Worker数量
AIRFLOW__WEBSERVER__WORKERS=4
```

### 数据库优化

```bash
# 调整连接池大小
AIRFLOW__DATABASE__SQL_ALCHEMY_POOL_SIZE=10
AIRFLOW__DATABASE__SQL_ALCHEMY_MAX_OVERFLOW=20
```

## 🆘 支持联系

如需技术支持，请：

1. 查看本文档的故障排除部分
2. 检查 `logs/` 目录下的日志文件
3. 确认系统资源和网络连接
4. 联系项目维护团队

---

**维护团队**: Code Dance Team  
**最后更新**: 2025-01-17  
**Airflow版本**: 2.8.0