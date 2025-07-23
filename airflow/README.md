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

## 📋 DAG详解

### 当前活跃的DAGs

1. **iaq_data_pipeline**: IAQ数据处理流水线
2. **llm_insight_pipeline**: LLM洞察分析流水线  
3. **simple_etl_pipeline**: 简单ETL流水线
4. **test_etl_dag**: ETL测试DAG
5. **tft_maintenance_dag**: TFT维护任务
6. **tft_model_lifecycle_dag**: TFT模型生命周期管理
7. **tft_prediction_dag**: TFT预测任务
8. **tft_shadow_deployment_dag**: TFT影子部署
9. **tft_training_dag**: TFT训练任务

### 手动触发DAG
```bash
# 进入容器
docker exec -it airflow-standalone bash

# 触发DAG
airflow dags trigger your_dag_name

# 查看DAG列表
airflow dags list
```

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

### 🔧 下一步排查方向

1. **数据库表结构检查**
   ```bash
   docker exec airflow-standalone airflow db check
   ```

2. **简化health_check任务**
   - 移除emoji字符避免编码问题
   - 使用更简单的bash命令测试

3. **逐个测试其他DAG**
   - 按优先级触发并观察执行状态
   - 记录每个DAG的具体错误信息

### 📊 系统运行状态

- **容器状态**: ✅ 运行正常
- **Web UI**: ✅ http://localhost:8081 可访问
- **登录凭证**: ✅ admin/admin 有效
- **DAG处理器**: ✅ 每30秒处理DAG文件
- **项目映射**: ✅ TFT项目目录可访问

---

**部署作者**: jeffery (jchen412@163.com)  
**最后更新时间**: 2025-07-23 08:20 UTC  
**Airflow版本**: 2.7.3-python3.10  
**部署方式**: Docker Standalone Mode  
**状态**: 🔧 调试中 - 基础功能正常，DAG执行需要进一步排查