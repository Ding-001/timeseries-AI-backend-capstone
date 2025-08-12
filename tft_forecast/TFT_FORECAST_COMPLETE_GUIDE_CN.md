# TFT室内空气质量预测系统 - 完整指南

## 项目概述

本系统基于 Temporal Fusion Transformer (TFT) 深度学习模型，为室内空气质量监测系统提供未来 7 天的预测能力。覆盖 CO2、温度、湿度与占用率等关键指标，可配合既有监控策略进行预警与调优。

### 核心功能
- 预测未来 7 天的 CO2、温度、湿度和占用率
- 每周自动训练并更新模型
- 每 6 小时自动执行预测
- 模型版本管理与自动切换
- 预测性能监控与漂移检测
- Docker 容器化部署
- 33 项测试覆盖与验证

### 项目完成度
- 当前状态：已完成

---

## 快速部署

### 方法 1：一键自动化部署
```bash
# 1) 进入项目目录
cd tft_forecast

# 2) 执行一键启动脚本
./start-tft-system.sh

# 选择 "1) 构建并启动TFT系统"
# 系统将自动：
# - 构建包含所有依赖的 Docker 镜像
# - 启动服务容器
# - 验证环境组件
# - 配置数据持久化
```

### 方法 2：手动 Docker 部署
```bash
# 1) 构建镜像
docker build -t tft-forecast:latest .

# 2) 启动服务栈
docker-compose up -d

# 3) 查看日志确认运行状态
docker logs tft-forecast
```

### 方法 3：本地环境部署
```bash
# 1) 创建 Conda 环境
conda env create -f environment.yml
conda activate tft_forecast

# 2) 验证 CUDA 是否可用
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"

# 3) 训练模型
python scripts/train_model_complete.py

# 4) 执行预测
python scripts/run_prediction_pipeline.py
```

---

## 系统架构

### 核心目录结构
```
tft_forecast/
├── models/              # TFT 模型定义与管理
├── data/                # 数据加载与预处理
├── prediction/          # 预测执行与结果处理
├── monitoring/          # 模型监控与漂移检测
├── tests/               # 测试套件 (33 个测试)
├── airflow_dags/        # Airflow 工作流
└── deployment/          # 部署配置
```

### 技术栈
- **深度学习**：PyTorch 1.12.1+cu113，PyTorch Forecasting 0.10.3
- **数据处理**：Pandas 1.5.3，NumPy 1.21.6
- **数据库**：PostgreSQL（psycopg2-binary 2.9.7）
- **容器化**：Docker + docker-compose
- **测试**：pytest 8.4.1（33 项测试）
- **监控**：自定义漂移检测与告警

---

## 环境要求

### 硬件
- **CPU**：4 核以上（推荐 8 核）
- **内存**：16GB 以上（推荐 32GB）
- **存储**：100GB 可用空间
- **GPU**：CUDA 11.3 兼容（可选，用于加速训练）

### 软件
- **操作系统**：Ubuntu 20.04+ / Debian 11+
- **Python**：3.10
- **Docker**：19.03+
- **PostgreSQL**：13+

---

## 性能指标

### 预测精度（已验证）
- **整体 MAPE**：14.07%（满足生产阈值）
- **温度**：9.95% MAPE
- **占用率**：0.06% MAPE
- **CO2**：24.01% MAPE
- **湿度**：22.25% MAPE

### 系统性能
- **训练时间**：约 30 分钟（90 天数据）
- **预测时间**：约 2 分钟（7 天预测）
- **训练期内存**：约 8GB
- **存储占用**：约 500MB（模型 + 数据）

---

## 测试覆盖

### 测试统计
- 33 / 33 通过
```bash
# 运行所有测试
python -m pytest tests/ -v

# 生成覆盖率报告
python -m pytest tests/ --cov=. --cov-report=html
```

### 覆盖范围
- 配置验证测试（12 项）
- 模块集成测试（5 项）
- 数据质量检查（2 项）
- 实时系统测试（2 项）
- Airflow DAG 功能测试（5 项）
- Kafka 集成测试（1 项）
- 预测工作流测试（1 项）
- 路径与标准化测试（5 项）

---

## Docker 部署详细说明

### Docker 配置特点
- 基础镜像：python:3.10.12-bullseye（兼容较老 Docker 版本）
- CUDA 支持：11.3
- 以非 root 用户运行
- 健康检查：自动验证关键组件
- 数据持久化：挂载卷保存模型与日志

### 自动化配置特性

**智能启动脚本**（`docker-entrypoint.sh`）：
- 自动验证 Python 环境与依赖
- 检查 PyTorch Lightning 相关组件
- 验证项目模块完整性
- 确保数据目录存在
- 设置正确的用户权限

**启动时的环境验证输出示例**：
```text
TFT 预测系统启动中...
验证 Python 环境...
Python: 3.10.12
PyTorch: 1.12.1+cu113
Pandas: 1.5.3

验证 Lightning 组件...
PyTorch Lightning: 1.9.5
PyTorch Forecasting: 0.10.3
TFT Model: 可用

验证项目组件...
数据库配置: 已加载
数据加载器: 可用

环境配置完成，开始启动服务...
```

### 一键管理脚本
使用 `./start-tft-system.sh` 可进行：
1. 首次部署：构建 + 启动 + 验证
2. 日常启动：快速启动已构建系统
3. 环境测试：验证组件功能
4. 状态检查：查看系统健康
5. 清理维护：安全清理容器与镜像

### Docker Compose 配置
```yaml
version: '3.8'
services:
  tft-forecast:
    build: .
    container_name: tft-forecast
    restart: unless-stopped
    environment:
      - POSTGRES_SERVER=host.docker.internal
      - POSTGRES_PORT=5433
      - TFT_ENV=production
    volumes:
      - ./models:/app/models
      - ./logs:/app/logs
      - ./checkpoints:/app/checkpoints
    ports:
      - "8080:8000"
    healthcheck:
      test: ["CMD", "python3", "-c", "import pytorch_lightning; import pytorch_forecasting; print('OK')"]
```

### 容器化优势
- 自动化高，部署过程明确
- 启动时进行环境自检
- 模型与日志持久化到宿主机
- 健康检查与基础监控
- 下次启动无需额外配置

---

## 数据库集成

### 连接配置
```python
# 连接 ETL 数据库
DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 5433,  # ETL 数据库端口
    'database': 'app',
    'user': 'postgres'
}
```

### 数据表结构
- **输入**：`iaq_wide_v2` — 历史 IAQ 数据（39 个字段）
- **输出**：`iaq_predictions_v2` — 预测结果（7 天）
- **监控**：`model_performance_log` — 性能记录

---

## API 集成与消息队列

### FastAPI 接口
```python
# 主要 API 端点
GET  /tft/health          # 系统健康检查
POST /tft/predict         # 执行预测请求
GET  /tft/predictions     # 获取历史预测
GET  /tft/model/status    # 模型状态查询
POST /tft/model/retrain   # 触发模型重训练
```

### Kafka 集成
- 实时接收传感器 IAQ 数据
- 支持异步预测与结果处理
- 基于事件驱动的处理流程
- 消费者脚本：`start_kafka_consumer.py`、`kafka_consumer.py`

### Shadow 部署系统
使用 `deployment/shadow_deploy.sh` 支持影子部署：
```bash
# 环境变量配置
export SHADOW_DB_HOST="shadow-db.internal.com"
export SHADOW_DB_PORT="5432"
export SHADOW_DEPLOY_PATH="/opt/shadow_deployments"

# 执行 Shadow 部署
./deployment/shadow_deploy.sh
```

**特性**：
- 独立隔离的数据库与部署路径
- 完整的加载与预测功能验证
- 支持新旧模型 A/B 对比
- 一键回滚机制

---

## 自动化工作流

### 5 个生产级 Airflow DAGs

1. **预测执行 DAG**（`tft_prediction_dag.py`）  
   - 调度：每 2 小时  
   - 流程：健康检查 → 数据可用性检查 → 模型验证 → 执行预测 → 质量验证  
   - 错误处理：完整异常捕获与通知  
   - 备用策略：自动备份与恢复

2. **系统维护 DAG**（`tft_maintenance_dag.py`）  
   - 调度：每日 02:00  
   - 流程：健康检查 → 备份 → 清理 → 诊断 → 性能检查 → 报告生成  
   - 自动优化：数据库清理与性能优化

3. **模型训练 DAG**：每周训练新模型与性能基准测试  
4. **Shadow 部署 DAG**：自动化影子部署与 A/B 测试  
5. **生命周期管理 DAG**：覆盖模型从训练到上线与下线的全流程

### 智能监控与告警

#### 多维度监控
- 系统资源：CPU、内存、磁盘
- 服务状态：数据库连接、模型文件、预测数据
- 预测质量：MAPE、预测分布、业务规则合规
- 性能指标：预测延迟、查询时间、推理耗时

#### 7 项数据质量检查
1. 基本信息：数据类型、字段完整性、规模
2. 缺失值：字段缺失率与影响评估
3. 数值范围：CO2、温度、湿度、占用率的合理区间
4. 异常值：Z-score 与 IQR 方法
5. 时间连续性：采样间隔与时间序列完整性
6. 重复数据：重复记录识别与清理建议
7. 质量评分：0–100 分综合评分与建议

#### 告警分级
- Warning：性能下降、数据质量波动
- Critical：系统故障、预测失败

---

## 开发与维护

### 常用操作
```bash
# 查看系统状态
python monitoring/system_monitor.py --status

# 手动训练
python scripts/train_model_complete.py --days 90

# 执行预测
python scripts/run_prediction_pipeline.py --horizon 7

# 查看性能报告
python evaluation/evaluation_manager.py --report
```

### 故障排查
```bash
# 检查测试
python -m pytest tests/test_config.py -v

# 验证数据库连接
python tests/test_db_predictions.py

# 检查模型文件
ls -la models/production_v*/
```

---

## 项目成就

### 核心技术亮点

#### 深度学习相关
- TFT（Temporal Fusion Transformer），参数量约 429,437
- 自适应时间窗口选择策略
- 稳定目标变量（如占用率）的噪声注入
- 统计近似的反标准化策略（在缺少完整 normalizer 时恢复预测值）

#### 高级特征工程（共 39 个字段）
1. 时间序列特征：滚动统计（6、12、24、48 窗口）
2. 周期特征：小时/星期/月的正弦余弦编码
3. 统计特征：分位数、变异系数、偏度、峰度
4. 交互特征：温湿度交互、CO2–占用率交互
5. 趋势特征：一阶/二阶差分、变化率、方向
6. 异常检测特征：Z-score、IQR

#### 系统工程
- 端到端 MLOps 流程（数据处理→训练→部署）
- 5 个 Airflow DAG 覆盖模型生命周期
- 多层级容错与备用策略
- 模块化架构与清晰接口

#### 质量保证
- 33 项测试覆盖配置、集成、数据质量与工作流
- 业务规则校验与结果修正
- 支持多房间数据并行处理（现有 9 个房间）
- 完整容器化，启动即验证环境

#### 生产部署
- 影子部署脚本与 A/B 对比
- 模型版本化与性能对照
- 系统与业务指标的实时监控
- 预测质量的规则化检查

---

## 参考文档

### 分析与报告
- `TFT_MODEL_ANALYSIS_REPORT.md` — 模型分析
- `TFT_TEST_EVALUATION_ANALYSIS.md` — 测试评估
- `AIRFLOW_INTEGRATION_REPORT.md` — Airflow 集成

### 开发与部署
- `deployment/production_checklist.md` — 生产部署清单
- `deployment/env_example.sh` — 环境变量示例
- `deployment/shadow_deploy.sh` — 影子部署脚本

### 测试

- `evaluation/README.md` — 评估框架说明

---

## 总结

系统已覆盖训练、预测、监控与告警的完整流程；在 33 项测试验证下达到当前部署目标。整体 MAPE 为 14.07%，满足生产阈值；支持容器化与自动化工作流，文档与目录结构清晰，便于后续维护与扩展。

---

**最后更新**：2025-08-12  
**状态**：就绪