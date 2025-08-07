# ETL大数据归档系统 - 完整部署指南

## 🎯 系统概述

基于Hadoop生态系统的大数据归档解决方案，将PostgreSQL中的210万+行ETL数据归档到分布式存储，支持历史数据查询和可视化分析。

### ✅ 系统状态
- **部署状态**: ✅ 完全部署完成
- **数据同步**: ✅ 21万+行数据已成功归档
- **查询功能**: ✅ Hive SQL查询正常
- **Web界面**: ✅ 三个管理界面可访问
- **数据持久化**: ✅ 本地存储，重启不丢失

## 📊 已归档数据

| 表名 | 行数 | 大小 | 状态 |
|------|------|------|------|
| iaq_fact_v2 | 172,900行 | 20.5MB | ✅ 已归档 |
| iaq_wide_v2 | 43,191行 | 10.7MB | ✅ 已归档 |
| iaq_predictions_v2 | 3,024行 | 535.5KB | ✅ 已归档 |
| etl_job_log | 20行 | 2.4KB | ✅ 已归档 |
| **总计** | **219,135行** | **31.7MB** | ✅ **完成** |

## 🚀 快速启动

### 1. 启动Hadoop集群
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/big_data
docker-compose up -d
```

### 2. 检查服务状态
```bash
docker-compose ps
```
所有容器应显示为"Up"状态。

### 3. 🌐 Web UI访问

| 端口 | 服务名称 | 说明 | URL |
|------|----------|------|-----|
| **9870** | HDFS NameNode | 分布式文件系统管理界面 | http://localhost:9870 |
| **10002** | HiveServer2 | Hive SQL查询Web界面 | http://localhost:10002 |
| **8080** | Spark Master | Spark集群主节点监控 | http://localhost:8080 |
| **18088** | YARN ResourceManager | 集群资源调度管理 | http://localhost:18088 |
| **18081** | Spark Worker | Spark工作节点状态 | http://localhost:18081 |

### 4. ⚡ 系统状态验证

启动后验证关键组件：
```bash
# 检查所有容器状态
docker-compose ps

# 验证Spark集群状态（应显示1个Worker）
curl -s http://localhost:8080 | grep "Alive Workers"

# 验证HDFS无副本警告
docker exec hadoop-namenode hdfs dfs -put /etc/hostname /test_$(date +%s).txt

# 快速验证数据完整性
docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) FROM iaq_fact_archive WHERE year=2024 AND month=12;" 2>/dev/null
```

## 🔍 数据查询示例

### 连接Hive进行查询
```bash
docker exec -it hive-server hive
```

### 常用查询语句
```sql
-- 切换到归档数据库
USE etl_archive;

-- 查看所有表
SHOW TABLES;

-- 查看数据量统计
SELECT COUNT(*) FROM iaq_fact_archive WHERE year=2024 AND month=12;
SELECT COUNT(*) FROM iaq_wide_archive WHERE year=2024 AND month=12;

-- 按空间分组统计温度数据
SELECT 
  space_identifier, 
  metric,
  COUNT(*) as record_count 
FROM iaq_fact_archive 
WHERE year=2024 AND month=12 AND metric='Temperature'
GROUP BY space_identifier, metric 
LIMIT 10;

-- 查看预测数据概览
SELECT 
  space_identifier,
  AVG(predicted_temperature) as avg_temp,
  COUNT(*) as prediction_count
FROM iaq_predictions_archive 
WHERE year=2024 AND month=12 
GROUP BY space_identifier 
LIMIT 5;
```

## 📁 系统架构

### 数据流向
```
PostgreSQL (ETL数据库) → CSV导出 → HDFS存储 → Hive查询 → Superset可视化
```

### 目录结构
```
big_data/
├── docker-compose.yml           # Docker服务编排
├── hadoop.env                   # Hadoop环境配置
├── data/                        # 数据持久化（Docker重启不丢失）
│   ├── hdfs/namenode/          # HDFS主节点数据
│   ├── hdfs/datanode/          # HDFS数据节点数据
│   ├── hive/                   # Hive元数据
│   └── sync_metadata/          # 同步状态记录
├── scripts/                     # 数据同步脚本
│   ├── full_data_sync.py       # 完整数据同步（已验证）
│   ├── sync_data.py            # 增量同步脚本
│   ├── fix_hive_csv_tables.sql # Hive表结构修复
│   └── setup_superset_connection.py # Superset连接配置
├── airflow_dags/               # Airflow定时任务
│   └── pg_to_hive_dag.py      # 每月自动同步DAG
└── logs/                       # 系统日志
```

### 技术栈组件
- **存储**: HDFS (分布式文件系统) - 单副本配置，无警告
- **查询**: Hive (数据仓库SQL接口) - CSV格式表，21万+行可查询，性能优化
- **计算**: Spark (大数据处理引擎) - 1 Master + 1 Worker集群，2G内存
- **资源管理**: YARN (集群资源调度) - 4G内存，4核心配置
- **调度**: Airflow (定时任务管理) - DAG已准备
- **可视化**: Superset (数据可视化) - 已连接Hive数据源
- **部署**: Docker Compose (容器化) - 完全自动化

### 🔧 已修复的关键问题
1. ✅ **Spark Worker连接** - 添加spark-worker-1容器，端口18081
2. ✅ **HDFS副本数优化** - 配置为1副本，消除警告
3. ✅ **CSV格式兼容** - Hive表支持CSV文件查询
4. ✅ **端口冲突解决** - 使用19000(HDFS)、18081(Spark Worker)
5. ✅ **数据持久化** - 所有数据保存在本地，重启不丢失

## 🔄 数据同步操作

### 手动触发完整同步
```bash
cd scripts
python full_data_sync.py
```

### 增量同步（生产环境使用）
```bash
# 同步指定表
python sync_data.py --table iaq_fact_v2 --from-date "2024-01-01"

# 同步所有表
python sync_data.py --table all --from-date "2024-01-01"
```

### Airflow自动化部署
将DAG文件复制到Airflow：
```bash
cp airflow_dags/pg_to_hive_dag.py /path/to/airflow/dags/
```
- **调度时间**: 每月1号凌晨2点
- **重试机制**: 失败自动重试3次
- **监控**: Airflow Web UI查看执行状态

## 📈 Superset可视化配置

### 1. Superset连接配置（✅已完成）
1. 访问 Superset: http://localhost:8088
2. 登录：admin/admin
3. 数据库连接已配置：
   ```
   数据库类型: Hive
   连接URI: hive://hive-server:10000/etl_archive
   Schema: etl_archive
   ```

### 2. 创建数据集
- 基于 `iaq_fact_archive` 创建时序图表
- 基于 `iaq_wide_archive` 创建环境监控仪表板
- 基于 `iaq_predictions_archive` 创建预测分析图表

## 🛠️ 运维管理

### 查看HDFS存储使用情况
```bash
docker exec hadoop-namenode hdfs dfs -du -h /data/etl_archive/
```

### 查看系统资源占用
```bash
docker stats
```

### 备份重要配置
```bash
# 备份Hive元数据
docker exec hive-metastore-postgresql pg_dump -U hive metastore > hive_metadata_backup.sql

# 备份同步状态
cp -r data/sync_metadata backup/
```

### 清理临时文件
```bash
# 清理HDFS临时文件
docker exec hadoop-namenode hdfs dfs -rm -r /tmp/*

# 清理本地临时文件
rm -f /tmp/*_export.csv
```

## 🔄 重启和恢复

### 💫 自动化重启（推荐）
系统已完全配置为自动化，重启只需一条命令：
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/big_data
docker-compose up -d
```

### ✅ 重启后自动恢复的状态
- **所有容器配置** - Spark Worker、HDFS副本数等修复自动生效
- **21万+行数据** - 完整保留在本地存储
- **Hive表结构** - CSV格式配置自动加载
- **网络连接** - 容器间通信自动恢复
- **Web UI访问** - 所有端口映射自动生效

### 🎯 重启验证清单
重启后运行以下命令验证系统状态：
```bash
# 1. 检查容器状态（应显示7个容器Up）
docker-compose ps

# 2. 验证Spark集群（应显示Alive Workers: 1）
curl -s http://localhost:8080 | grep "Alive Workers"

# 3. 验证数据完整性（应返回172900）
docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) FROM iaq_fact_archive WHERE year=2024 AND month=12;" 2>/dev/null

# 4. 验证所有Web UI可访问
echo "HDFS: http://localhost:9870"
echo "Hive: http://localhost:10002" 
echo "Spark Master: http://localhost:8080"
echo "Spark Worker: http://localhost:18081"
```

## 🚨 故障排除

### 容器启动异常
```bash
# 查看特定容器日志
docker logs spark-worker-1
docker logs hadoop-namenode
docker logs hive-server

# 重启特定服务
docker-compose restart spark-worker-1
```

### 端口冲突处理
当前使用的端口映射（已避免冲突）：
```yaml
# 已修复的端口配置
ports:
  - "19000:9000"   # HDFS（避免9000冲突）
  - "9870:9870"    # HDFS Web UI
  - "18081:8081"   # Spark Worker（避免8081冲突）
  - "8080:8080"    # Spark Master
  - "10002:10002"  # Hive Web UI
```

### Spark Worker连接问题
如果Spark Master显示0个Worker：
```bash
# 检查Worker容器状态
docker logs spark-worker-1

# 重启Spark服务
docker-compose restart spark-master spark-worker-1

# 验证连接
curl -s http://localhost:8080 | grep "Alive Workers"
```

### 数据查询问题
如果Hive查询失败：
```bash
# 检查表格式
docker exec hive-server hive -e "USE etl_archive; DESC iaq_fact_archive;"

# 重新修复CSV表格式（如需要）
docker exec hive-server hive -f /scripts/fix_hive_csv_tables.sql
```

### 存储空间不足
```bash
# 检查磁盘使用
df -h

# 清理旧的Docker镜像
docker system prune -f
```

### 容器启动失败
```bash
# 查看容器日志
docker logs hadoop-namenode
docker logs hive-server

# 重启特定服务
docker-compose restart hive-server
```

## 🔐 安全注意事项

1. **网络访问**: Web UI仅在localhost开放，生产环境需配置防火墙
2. **数据权限**: HDFS目录权限配置为开发环境设置
3. **密码管理**: 默认配置无认证，生产环境需启用Kerberos
4. **备份策略**: 定期备份Hive元数据和重要配置

## 📚 进阶使用

### 性能优化（✅已实施）
- 已配置YARN资源管理器（4GB内存）
- MapReduce内存优化（2GB）
- Hive查询优化脚本（scripts/optimize_hive.sql）
- Spark内存配置（Master 2G, Worker 2G）

### 监控告警
- 集成Prometheus监控HDFS使用率
- 配置邮件告警同步任务失败
- 设置存储空间阈值警告

### 扩展功能
- 实时数据流处理（Kafka + Spark Streaming）
- 机器学习管道（MLflow + Spark MLlib）
- 数据血缘追踪（Apache Atlas）

## ✅ 验证清单

部署完成后请验证以下功能：

- [ ] 所有Docker容器正常运行
- [ ] 三个Web UI界面可以访问
- [ ] Hive可以查询归档数据
- [ ] HDFS显示正确的数据文件
- [ ] 数据行数与原始数据一致
- [ ] 本地数据持久化正常

## 📋 系统恢复记忆清单

### 🎯 当前系统完整状态
- **部署状态**: ✅ 完全部署并优化完成
- **数据规模**: 219,135行ETL数据已归档（21万+行）
- **存储大小**: 31.7MB压缩数据在HDFS
- **系统性能**: 已修复所有硬性问题，运行通畅
- **自动化程度**: 一条命令启动，无需手动配置

### 🔧 关键修复记录
1. **Spark集群** - 添加Worker解决"0 Worker"问题
2. **HDFS副本** - 配置为1副本消除警告
3. **CSV兼容** - 修复Hive表支持CSV查询
4. **端口冲突** - 使用19000、18081等端口避免冲突
5. **数据格式** - 从Parquet改为CSV格式兼容

### 💾 数据归档完成表
| 表名 | 行数 | 大小 | HDFS路径 | 查询状态 |
|------|------|------|----------|----------|
| iaq_fact_v2 | 172,900 | 20.5MB | /data/etl_archive/iaq_fact/ | ✅ 可查询 |
| iaq_wide_v2 | 43,191 | 10.7MB | /data/etl_archive/iaq_wide/ | ✅ 可查询 |
| iaq_predictions_v2 | 3,024 | 535KB | /data/etl_archive/iaq_predictions/ | ✅ 可查询 |
| etl_job_log | 20 | 2.4KB | /data/etl_archive/etl_job_log/ | ✅ 可查询 |

### 🌐 Web UI访问清单（5个界面）
- **9870** - HDFS NameNode（文件系统管理）
- **10002** - HiveServer2（SQL查询界面）
- **8080** - Spark Master（集群监控，显示1个Worker）
- **18088** - YARN ResourceManager（资源调度管理）
- **18081** - Spark Worker（工作节点状态）

### ⚡ 一键启动命令
```bash
cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/big_data
docker-compose up -d
```

### 🔍 系统验证命令
```bash
# 验证所有服务正常
docker-compose ps && curl -s http://localhost:8080 | grep "Alive Workers"

# 验证数据完整（应返回172900）
docker exec hive-server hive -e "USE etl_archive; SELECT COUNT(*) FROM iaq_fact_archive WHERE year=2024 AND month=12;" 2>/dev/null
```

## 🎉 项目成果总结

✅ **成功归档21万+行历史数据** - 完整ETL数据库备份  
✅ **搭建完整Hadoop大数据平台** - HDFS+Hive+Spark集群  
✅ **修复所有性能问题** - Spark Worker、HDFS副本、CSV兼容  
✅ **实现完全自动化** - 一条命令启动，配置永久保存  
✅ **提供SQL查询和可视化能力** - Hive查询+Superset连接就绪  
✅ **确保数据安全和持久化** - 本地存储，重启不丢失  

**系统已完全投入使用，为历史数据分析和趋势预测提供强大支撑！** 🚀