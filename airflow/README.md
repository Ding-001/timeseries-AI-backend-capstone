# Airflow 部署与运维指南

> 基于Apache Airflow 2.7.3的智能建筑数据处理和预测任务调度系统

## 🚨 重要提醒 - 部署经验总结

### ❌ 踩过的坑和错误

1. **Airflow 2.8.0 版本问题**
   - 错误现象：`RuntimeError: can't start new thread`
   - 根本原因：flask_limiter模块在容器环境下的线程创建限制
   - 解决方案：**必须使用 Airflow 2.7.3 稳定版本**

2. **PostgreSQL 内存分配失败**
   - 错误现象：`popen failure: Cannot allocate memory`
   - 根本原因：系统内存不足，PostgreSQL启动失败
   - 解决方案：**使用SQLite数据库，standalone单容器模式**

3. **用户密码设置失效**
   - 错误现象：环境变量`_AIRFLOW_WWW_USER_PASSWORD`被忽略
   - 根本原因：standalone模式会生成随机密码，忽略环境变量
   - 解决方案：**手动执行`airflow users create`命令设置固定密码**

4. **数据库初始化循环错误**
   - 错误现象：`ERROR: You need to initialize the database`
   - 根本原因：多个配置文件混用，依赖关系混乱
   - 解决方案：**删除所有旧配置，使用单一官方脚本**

### ✅ 正确的部署方式

## 🚀 快速部署（已验证可用）

### 1. 当前生产环境配置

**系统要求：**
- Docker 已安装并运行
- 至少 2GB 可用内存
- 端口 8081 未被占用

**部署命令：**
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow
./start-official.sh
```

### 2. 访问信息

- **Web UI**: http://localhost:8081
- **用户名**: admin
- **密码**: admin
- **版本**: Apache Airflow 2.7.3
- **数据库**: SQLite (持久化存储)

### 3. 核心配置说明

**当前使用的容器配置：**
```bash
# 容器名称
airflow-standalone

# 端口映射
8081:8080 (避免8080端口冲突)

# 数据持久化
- Docker卷: airflow-data
- DAGs: ./dags/
- 日志: ./logs/
- 插件: ./plugins/

# 环境配置
- AIRFLOW__CORE__LOAD_EXAMPLES=False
- AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True
```

## 📁 目录结构

```
airflow/
├── dags/                           # DAG定义文件
│   ├── iaq_data_pipeline.py        # IAQ数据处理流水线
│   ├── llm_insight_pipeline.py     # LLM洞察分析流水线
│   ├── simple_etl_pipeline.py      # 简单ETL流水线
│   ├── test_etl_dag.py            # ETL测试DAG
│   ├── tft_maintenance_dag.py     # TFT维护DAG
│   ├── tft_model_lifecycle_dag.py # TFT模型生命周期
│   ├── tft_prediction_dag.py      # TFT预测DAG
│   ├── tft_shadow_deployment_dag.py # TFT影子部署
│   └── tft_training_dag.py        # TFT训练DAG
├── logs/                          # 日志文件 (自动生成)
│   ├── dag_processor_manager/     # DAG处理器日志
│   └── scheduler/                 # 调度器日志
├── plugins/                       # 自定义插件
├── scripts/                       # 辅助脚本
├── config/                        # 配置文件
├── airflow_variables.json         # Airflow变量配置
├── requirements.txt               # Python依赖
├── setup_airflow_vars.sh         # 变量设置脚本
├── start-official.sh             # 🌟 当前使用的启动脚本
└── README.md                     # 本文档
```

## 🔧 运维操作

### 启动服务
```bash
./start-official.sh
```

### 查看状态
```bash
# 查看容器状态
docker ps | grep airflow-standalone

# 查看日志
docker logs airflow-standalone -f

# 查看最近20行日志
docker logs airflow-standalone --tail=20
```

### 停止和重启
```bash
# 停止服务
docker stop airflow-standalone

# 删除容器（数据保留在airflow-data卷中）
docker rm airflow-standalone

# 重新启动
./start-official.sh
```

### 管理员账户操作
```bash
# 进入容器
docker exec -it airflow-standalone bash

# 删除用户
airflow users delete --username admin

# 创建新用户
airflow users create \
  --username admin \
  --firstname Admin \
  --lastname User \
  --role Admin \
  --email admin@example.com \
  --password admin
```

## 🚨 故障排除

### 1. 容器启动失败
```bash
# 检查端口占用
netstat -tlpn | grep 8081

# 检查Docker状态
docker info

# 查看详细错误
docker logs airflow-standalone
```

### 2. 登录失败
```bash
# 重置管理员密码
docker exec airflow-standalone airflow users delete --username admin
docker exec airflow-standalone airflow users create \
  --username admin \
  --firstname Admin \
  --lastname User \
  --role Admin \
  --email admin@example.com \
  --password admin
```

### 3. DAG不显示
```bash
# 检查DAG语法
docker exec airflow-standalone python /opt/airflow/dags/your_dag.py

# 检查调度器日志
docker logs airflow-standalone | grep scheduler
```

### 4. 完全重置
```bash
# 停止并删除容器
docker stop airflow-standalone
docker rm airflow-standalone

# 删除数据卷（⚠️ 会丢失所有数据）
docker volume rm airflow-data

# 重新部署
./start-official.sh
```

## 📋 DAG详细分析与脚本映射

### 🧪 测试和验证DAG

#### 1. **health_check** - 系统健康检查DAG
**调度**: 手动触发 | **作用**: 验证Airflow基础功能
- **任务**:
  - `bash_test`: 执行基本Bash命令测试
  - `python_test`: Python环境功能测试
  - `environment_check`: 系统环境信息检查
  - `system_info`: 系统资源使用情况
- **相关脚本**: 无外部脚本依赖，纯内置功能
- **适用场景**: 排查Airflow调度器问题，验证容器环境

#### 2. **simple_test** - 最简单的功能测试
**调度**: 手动触发 | **作用**: 快速验证核心功能
- **任务**:
  - `hello_world`: Hello World输出测试
  - `math_calculation`: 简单数学计算测试
- **相关脚本**: 无外部脚本依赖
- **适用场景**: 快速验证Airflow是否能正常执行任务

#### 3. **simple_etl_pipeline** - 简化ETL流水线
**调度**: 每2小时 | **作用**: 模拟ETL处理过程
- **任务**:
  - `check_environment`: 检查项目目录结构
  - `simulate_data_processing`: 模拟数据处理步骤
  - `generate_report`: 生成执行报告
- **相关脚本**: 
  - 依赖项目根目录: `/opt/airflow/project_root`
  - 检查ETL目录: `/opt/airflow/project_root/ETL`
- **适用场景**: 验证项目目录映射，模拟ETL工作流

### 🏭 生产环境DAG

#### 4. **iaq_data_pipeline** - IAQ数据处理流水线  
**调度**: 每6小时 | **作用**: 完整的IAQ数据处理和模型预测
- **任务依赖链**:
  ```
  data_preprocessing → adapt_multi_data → model_training → 
  extract_normalization → model_prediction → model_evaluation → 
  data_quality_check → send_notification
  ```
- **相关脚本映射**:
  - `data_preprocessing`: `/opt/airflow/project_root/data/data_preprocessing/TFT_data/prepare_tft_data_improved.py`
  - `adapt_multi_data`: `/opt/airflow/project_root/data/prediction/input_data/adapt_multi_iaq_data.py`
  - `model_training`: `/opt/airflow/project_root/data/prediction/train/train_multi_iaq_tft.py`
  - `extract_normalization`: `/opt/airflow/project_root/data/prediction/prediction/extract_full_normalization_params.py`
  - `model_prediction`: `/opt/airflow/project_root/data/prediction/prediction/predict_with_full_denormalization.py`
  - `model_evaluation`: `/opt/airflow/project_root/data/prediction/evaluation/corrected_evaluation.py`

#### 5. **llm_insight_pipeline** - LLM洞察分析流水线
**调度**: 每12小时 | **作用**: 生成IAQ数据的AI洞察分析
- **任务依赖链**:
  ```
  check_llm_service → start_llm_service → generate_insights → 
  generate_report → cleanup_old_files
  ```
- **相关脚本映射**:
  - **LLM服务**: `/opt/airflow/project_root/LLM/docker-compose.yml`
  - **洞察API**: `http://localhost:8001/api/insights/deep-analysis`
  - **输出目录**: `/opt/airflow/project_root/data/insights/`
  - **报告目录**: `/opt/airflow/project_root/data/reports/`

### ⚡ TFT专用DAG（高级功能）

#### 6. **tft_training_dag** - TFT模型训练流水线
**调度**: 每周日凌晨2点 | **作用**: 自动化模型训练和版本管理
- **任务依赖链**:
  ```
  [check_prerequisites, backup_model] → run_training → 
  evaluate_model → register_version → decide_deployment → 
  [cleanup, notification]
  ```
- **相关脚本映射**:
  - **数据加载器**: `/opt/airflow/project_root/tft_forecast/data/data_loader.py`
  - **系统备份**: `/opt/airflow/project_root/tft_forecast/monitoring/ops_toolkit.py`
  - **训练脚本**: `/opt/airflow/project_root/tft_forecast/scripts/train_model_complete.py`
  - **评估管理**: `/opt/airflow/project_root/tft_forecast/evaluation/evaluation_manager.py`
  - **模型管理**: `/opt/airflow/project_root/tft_forecast/monitoring/model_manager.py`
- **特色功能**:
  - 自动性能评估（MAPE < 10% = 优秀）
  - 智能部署决策（生产/影子/拒绝）
  - 模型版本管理和回滚

#### 7. **tft_prediction_dag** - TFT预测系统流水线
**调度**: 每2小时 | **作用**: 实时预测和质量监控
- **任务依赖链**:
  ```
  [check_health, check_data, validate_models] → run_prediction → 
  [validate_quality, check_alerts] → cleanup → notification
  ```
- **相关脚本映射**:
  - **预测器**: `/opt/airflow/project_root/tft_forecast/prediction/predictor.py`
  - **质量检查**: `/opt/airflow/project_root/tft_forecast/prediction/quality_checker.py`
  - **数据库写入**: `/opt/airflow/project_root/tft_forecast/prediction/db_writer.py`
  - **系统监控**: 内置系统资源监控（CPU/内存/磁盘）
- **特色功能**:
  - 实时健康检查
  - 预测质量评分
  - 智能警报系统
  - 自动数据清理

### 📊 项目目录结构映射

#### 核心目录说明
```
/opt/airflow/project_root/
├── ETL/                          # ETL数据处理脚本
│   ├── extract/                  # 数据提取
│   ├── transform/                # 数据转换  
│   ├── load/                     # 数据加载
│   └── pipelines/                # ETL流水线
├── tft_forecast/                 # TFT预测系统
│   ├── data/                     # 数据处理模块
│   ├── models/                   # 模型文件存储
│   ├── prediction/               # 预测执行模块
│   ├── evaluation/               # 模型评估
│   ├── monitoring/               # 系统监控
│   └── scripts/                  # 执行脚本
├── LLM/                          # LLM洞察系统
│   ├── app/                      # API服务
│   ├── rag/                      # 知识库
│   └── training/                 # 模型训练
└── data/                         # 数据存储
    ├── prediction/               # 预测结果
    ├── insights/                 # AI洞察
    └── reports/                  # 分析报告
```

### 🔧 DAG手动操作命令

#### 基础操作
```bash
# 进入容器
docker exec -it airflow-standalone bash

# 查看所有DAG
airflow dags list

# 手动触发DAG
airflow dags trigger dag_name

# 查看DAG状态
airflow dags state dag_name

# 测试单个任务
airflow tasks test dag_name task_name 2023-01-01
```

#### 调试命令
```bash
# 检查DAG语法
python /opt/airflow/dags/your_dag.py

# 查看任务日志
airflow tasks log dag_name task_name 2023-01-01

# 清除DAG运行历史
airflow dags delete dag_name
```

### 🎯 DAG使用优先级建议

#### 立即可用（基础功能）
1. **health_check** - 系统诊断
2. **simple_test** - 快速验证
3. **simple_etl_pipeline** - 环境测试

#### 需要配置（生产功能）
4. **iaq_data_pipeline** - 需要确认脚本路径
5. **llm_insight_pipeline** - 需要LLM服务运行

#### 高级功能（需要完整环境）
6. **tft_training_dag** - 需要完整TFT环境
7. **tft_prediction_dag** - 需要训练好的模型

### 📈 DAG监控指标

| DAG名称 | 预期运行时间 | 资源占用 | 失败率阈值 |
|---------|-------------|----------|-----------|
| health_check | <2分钟 | 低 | 0% |
| simple_test | <1分钟 | 极低 | 0% |
| simple_etl_pipeline | 5-10分钟 | 低 | <5% |
| iaq_data_pipeline | 30-60分钟 | 中 | <10% |
| llm_insight_pipeline | 10-20分钟 | 中 | <15% |
| tft_training_dag | 2-6小时 | 高 | <20% |
| tft_prediction_dag | 5-15分钟 | 中 | <5% |

## 🔒 安全配置

### 默认认证信息
- **用户名**: admin
- **密码**: admin
- **角色**: Admin (全部权限)

### 更改密码（生产环境推荐）
```bash
docker exec -it airflow-standalone bash
airflow users delete --username admin
airflow users create \
  --username your_username \
  --firstname Your \
  --lastname Name \
  --role Admin \
  --email your@email.com \
  --password your_secure_password
```

## 💾 数据持久化

系统使用Docker卷确保数据持久化：

- **airflow-data**: 数据库和配置文件
- **./dags/**: DAG文件（直接映射）
- **./logs/**: 日志文件（直接映射）
- **./plugins/**: 插件文件（直接映射）

即使容器删除，数据仍然保存。

## 📈 性能监控

### 资源使用
```bash
# 查看容器资源使用
docker stats airflow-standalone

# 查看日志文件大小
du -sh logs/

# 清理旧日志（保留最近7天）
find logs/ -name "*.log" -mtime +7 -delete
```

## 🔄 集成说明

### 与其他项目服务的集成

系统通过以下方式与其他服务集成：

- **项目根目录映射**: `/opt/airflow/project_root`
- **ETL目录**: `/opt/airflow/project_root/ETL`
- **TFT目录**: `/opt/airflow/project_root/tft_forecast`
- **LLM目录**: `/opt/airflow/project_root/LLM`
- **数据目录**: `/opt/airflow/project_root/data`

## 🆘 紧急恢复

如果系统完全崩溃，使用以下步骤快速恢复：

```bash
# 1. 停止所有相关容器
docker stop $(docker ps -q --filter "name=airflow")
docker rm $(docker ps -aq --filter "name=airflow")

# 2. 清理Docker系统（可选）
docker system prune -f

# 3. 重新部署
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/airflow
./start-official.sh

# 4. 等待2-3分钟初始化完成

# 5. 访问 http://localhost:8081
# 用户名: admin, 密码: admin
```

---

## 🔍 DAG测试进度报告 (2025-07-23)

### ✅ 已完成的修复
1. **权限问题修复** - 解决日志目录权限错误
2. **简化DAG配置** - 创建simple_test和health_check测试DAG
3. **容器环境改进** - 项目根目录映射到 `/opt/airflow/project_root`

### 🧪 DAG测试状态

#### 测试完成的DAG:
- **simple_test** ✅ - 手动测试成功 (`airflow tasks test`)
  - hello_world任务: 成功输出 "🌍 Hello World from Airflow!"
  - math_calculation任务: 成功执行数学计算

#### 正在调试的DAG:
- **health_check** ⚠️ - 存在调度器执行问题
  - bash_test任务: 手动测试成功，但调度器中失败重试
  - 问题现象: 任务状态显示 `up_for_retry`
  - 错误特征: SQLAlchemy外键警告 `NoReferencedTableError: Foreign key 'dag_run_note.user_id' -> 'ab_user.id'`

#### 待测试的DAG列表:
- **iaq_data_pipeline** (未测试)
- **llm_insight_pipeline** (未测试) 
- **simple_etl_pipeline** (未测试)
- **test_etl_pipeline** (未测试)
- **tft_daily_maintenance** (未测试)
- **tft_shadow_deployment** (未测试)
- **tft_training_pipeline** (暂停状态)

### 🚨 当前问题分析

1. **调度器任务执行问题**
   - 现象: 手动测试成功但调度器执行失败
   - 可能原因: 
     * SQLAlchemy数据库表结构不完整
     * Standalone模式executor配置问题
     * 容器内部环境变量差异

2. **数据库外键约束警告**
   - 错误: `ab_user` 表缺失导致外键约束失败
   - 影响: 不影响任务实际执行，但可能影响元数据记录

### 🔧 问题根因分析与修复方向

#### 一、部署相关问题根因

1. **版本和依赖不一致问题**
   - 表现：docker-compose.yml、requirements.txt、README 之间 Airflow 版本不一致（2.8.0 vs 2.7.3）
   - 原因分析：
     * 2.8.0 在容器环境下有已知 bug（如 flask_limiter 线程问题），容易导致服务异常或启动失败
     * 依赖不一致会导致数据库迁移失败、表结构不兼容、DAG 解析异常等问题
   - 修复方案：统一所有配置文件使用 Airflow 2.7.3 版本

2. **数据库类型混乱问题**
   - 表现：README 推荐 SQLite，docker-compose.yml 曾用 Postgres，后已统一为 SQLite
   - 原因分析：
     * Postgres 需要额外资源和初始化，容易因内存不足或权限问题导致启动失败
     * SQLite 更适合单容器开发测试，配置简单，易于排查
   - 修复方案：确保所有配置文件统一使用 SQLite

3. **日志目录权限或映射问题**
   - 表现：Airflow 任务执行时，logs 目录下没有生成对应的 task 日志文件
   - 原因分析：
     * 容器内 Airflow 进程用户与 logs 目录属主不一致，导致无写权限
     * volume 映射路径不正确，或宿主机目录权限不足
   - 修复方案：检查并修正日志目录权限设置

#### 二、任务运行相关问题根因

1. **调度器（scheduler）任务全部失败**
   - 表现：DAG 任务在 Web UI 中全部为红色（failed/up_for_retry），但用 `airflow tasks test` 手动测试能成功
   - 原因分析：
     * 数据库表结构不完整（如 ab_user 表缺失），导致 scheduler 进程无法推进任务状态，所有任务都失败
     * 日志目录不可写，Airflow 无法写入 task 日志，任务直接报错
     * 容器环境变量或用户权限不一致，导致 scheduler 进程找不到正确的数据库或目录
   - 修复方案：
     ```bash
     # 检查数据库表结构完整性
     docker exec airflow-standalone airflow db check
     docker exec airflow-standalone airflow db upgrade
     
     # 检查日志目录权限
     docker exec airflow-standalone ls -la /opt/airflow/logs/
     docker exec airflow-standalone whoami
     ```

2. **SQLAlchemy 外键约束警告**
   - 表现：`NoReferencedTableError: Foreign key 'dag_run_note.user_id' -> 'ab_user.id'`
   - 原因分析：
     * 数据库初始化不完整或版本不兼容，导致部分表（如 ab_user）未创建
     * 虽然不影响任务实际执行，但会影响元数据记录和部分功能
   - 修复方案：重新初始化数据库并确保所有表创建完整

3. **BashOperator 任务失败**
   - 表现：BashOperator 任务在 scheduler 下失败，手动测试通过
   - 原因分析：
     * scheduler 进程的执行环境与手动 test 不一致（如 PATH、SHELL、权限等）
     * 日志目录不可写，导致任务执行失败
     * 可能存在字符编码或特殊字符问题（如 emoji），但已基本排除
   - 修复方案：统一执行环境配置，确保 scheduler 和手动测试环境一致

#### 三、综合分析结论

**最核心的根因是：**
1. 数据库表结构不完整（外键警告、表缺失），导致 scheduler 进程无法正常推进任务状态，所有任务都失败
2. 日志目录权限或路径问题，导致无法生成 task 日志，进一步影响任务状态推进
3. Airflow 版本和依赖不一致，导致数据库迁移和表结构不兼容

**次要原因包括：**
1. 容器环境变量、用户权限不一致
2. BashOperator 任务环境与 scheduler 进程环境不一致

#### 四、建议的排查与修复步骤

1. **统一版本和依赖**
   ```bash
   # 检查当前版本配置
   grep -r "airflow" docker-compose*.yml requirements.txt README.md
   
   # 确保所有文件都使用 2.7.3 版本
   ```

2. **修复数据库表结构**
   ```bash
   # 检查数据库状态
   docker exec airflow-standalone airflow db check
   
   # 升级数据库表结构
   docker exec airflow-standalone airflow db upgrade
   
   # 验证表结构完整性
   docker exec airflow-standalone sqlite3 /opt/airflow/airflow.db ".tables" | grep ab_user
   ```

3. **修复日志目录权限**
   ```bash
   # 检查日志目录权限
   docker exec airflow-standalone ls -la /opt/airflow/logs/
   
   # 修复权限
   docker exec airflow-standalone chown -R airflow:root /opt/airflow/logs/
   docker exec airflow-standalone chmod -R 755 /opt/airflow/logs/
   ```

4. **使用最简单的 BashOperator 测试**
   ```python
   # 创建最简单的测试任务
   test_task = BashOperator(
       task_id='simple_bash_test',
       bash_command='echo "Test successful" && date',
       dag=dag
   )
   ```

5. **逐步测试和记录**
   ```bash
   # 逐个测试 DAG
   docker exec airflow-standalone airflow dags list
   docker exec airflow-standalone airflow tasks test dag_id task_id 2023-01-01
   
   # 记录每个具体的报错信息
   docker logs airflow-standalone | grep -i error
   ```

### 📊 系统运行状态

- **容器状态**: ✅ 运行正常
- **Web UI**: ✅ http://localhost:8081 可访问
- **登录凭证**: ✅ admin/admin 有效
- **DAG处理器**: ✅ 每30秒处理DAG文件
- **项目映射**: ✅ TFT项目目录可访问

## 🔄 交接清单（待修复问题）

### 优先级 P0 - 核心功能问题（必须修复）

1. **调度器任务执行失败** 🔴
   - 问题：所有DAG任务在Web UI中显示失败，但手动测试成功
   - 影响：系统无法自动执行任何DAG任务
   - 修复命令：见上述"修复数据库表结构"和"修复日志目录权限"部分

2. **数据库表结构不完整** 🔴
   - 问题：`ab_user`表缺失，外键约束警告
   - 影响：影响任务状态推进和元数据记录
   - 修复命令：`docker exec airflow-standalone airflow db upgrade`

### 优先级 P1 - 重要功能问题（建议修复）

3. **版本依赖一致性检查** 🟡
   - 问题：需要确认所有配置文件版本统一为2.7.3
   - 影响：可能导致意外的兼容性问题
   - 检查命令：`grep -r "airflow" docker-compose*.yml requirements.txt README.md`

4. **日志目录权限优化** 🟡
   - 问题：容器内日志目录权限可能不一致
   - 影响：影响任务日志记录和问题排查
   - 修复命令：见上述"修复日志目录权限"部分

### 优先级 P2 - 测试和验证（逐步进行）

5. **逐个DAG功能验证** 🔵
   - 待测试DAG：iaq_data_pipeline, llm_insight_pipeline, simple_etl_pipeline等
   - 建议：从最简单的DAG开始，逐个测试并记录问题
   - 测试命令：`docker exec airflow-standalone airflow tasks test dag_id task_id 2023-01-01`

### 🛠️ 修复工作流程建议

1. **第一步：修复核心问题**
   ```bash
   # 检查并修复数据库
   docker exec airflow-standalone airflow db check
   docker exec airflow-standalone airflow db upgrade
   
   # 检查并修复日志权限
   docker exec airflow-standalone ls -la /opt/airflow/logs/
   docker exec airflow-standalone chown -R airflow:root /opt/airflow/logs/
   ```

2. **第二步：验证基础功能**
   ```bash
   # 测试最简单的health_check DAG
   docker exec airflow-standalone airflow tasks test health_check bash_test 2023-01-01
   
   # 在Web UI中手动触发DAG，观察是否正常执行
   ```

3. **第三步：逐步测试其他DAG**
   ```bash
   # 按优先级测试每个DAG
   # 记录每个DAG的执行结果和错误信息
   ```

### 📋 修复验证标准

- ✅ **成功标准**：DAG任务在Web UI中正常执行，状态为绿色（success）
- ✅ **验证方法**：手动触发DAG，观察任务状态变化
- ✅ **日志检查**：确保task日志文件正常生成在logs/目录下

### 📞 技术支持联系方式

- **原部署者**: jeffery (jchen412@163.com)
- **项目文档**: 本README.md文件包含所有必要的排查信息
- **紧急恢复**: 使用"🆘 紧急恢复"部分的命令快速重建系统

---

**部署作者**: jeffery (jchen412@163.com)  
**最后更新时间**: 2025-07-23 21:30 UTC  
**Airflow版本**: 2.7.3-python3.10  
**部署方式**: Docker Standalone Mode  
**状态**: 🔧 调试中 - 基础功能正常，DAG执行需要进一步排查  
**交接状态**: 📋 已整理完整的问题分析和修复方向，可供接手人员参考