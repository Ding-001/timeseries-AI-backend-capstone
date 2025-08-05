# Apache Superset Docker 部署指南

## 概述

本文档记录了在Ubuntu系统上使用Docker部署Apache Superset时遇到的问题、解决方案和完整的部署步骤。

## 部署信息

- **Superset版本**: 3.1.0
- **数据库**: PostgreSQL 13-alpine
- **访问地址**: http://localhost:8088
- **默认用户名**: admin
- **默认密码**: admin
- **界面语言**: 英文

## 遇到的主要问题

### 1. 线程创建失败问题

**问题现象**:
```
RuntimeError: can't start new thread
OpenBLAS blas_thread_init: pthread_create failed
```

**根本原因**:
Ubuntu系统的AppArmor安全策略阻止了Docker容器创建线程，影响了Superset中依赖的科学计算库（NumPy/OpenBLAS）的正常运行。

**问题诊断过程**:
1. 检查系统资源限制 - 正常
2. 检查Docker配置 - 正常  
3. 检查AppArmor状态 - 发现容器受`docker-default`策略约束
4. 测试容器线程创建能力 - 确认失败
5. 使用`--privileged`模式测试 - 成功

### 2. 内存不足问题

**问题现象**:
PostgreSQL 17初始化时提示"Cannot allocate memory"

**解决方案**:
降级到更轻量的PostgreSQL 13-alpine版本

## 解决方案

### 最终配置

在`docker-compose.yml`中为Superset服务添加了以下关键配置：

```yaml
superset:
  image: apache/superset:3.1.0
  privileged: true  # 关键解决方案：允许容器创建线程
  environment:
    - OPENBLAS_NUM_THREADS=1  # 限制OpenBLAS线程数
    - OMP_NUM_THREADS=1       # 限制OpenMP线程数
    - MALLOC_ARENA_MAX=1      # 限制内存分配器
  ulimits:
    nproc: 65535              # 增加进程限制
    nofile:
      soft: 65535
      hard: 65535
```

### 其他尝试过的方案

1. **AppArmor配置调整** - `security_opt: [apparmor:unconfined]` - 无效
2. **增加ulimit限制** - 无效
3. **环境变量优化** - 部分有效但不完整
4. **使用官方docker-bootstrap脚本** - 因线程问题仍然失败

## 完整部署步骤

### 1. 环境准备

确保系统已安装：
- Docker (19.03+)
- Docker Compose (1.29+)

### 2. 项目文件结构

```
superset/
├── docker/                 # 官方Docker配置文件
├── .env                    # 环境变量配置
├── superset_config.py      # Superset配置文件（英文界面）
├── Dockerfile              # 自定义镜像文件（备用）
├── init_superset.sh        # 初始化脚本（备用）
└── DEPLOYMENT_GUIDE.md     # 本文档
```

### 3. 启动服务

```bash
# 进入项目根目录
cd /path/to/capstone-project-25t2-9900-f16a-bread2

# 启动PostgreSQL数据库
docker-compose up -d db

# 等待数据库就绪（约10-15秒）
sleep 15

# 启动Superset服务
docker-compose up -d superset

# 检查服务状态
docker-compose ps
```

### 4. 验证部署

```bash
# 检查容器日志
docker logs superset_app --tail=20

# 测试HTTP响应
curl -I http://localhost:8088/login/

# 应该看到HTTP/1.1 200 OK响应
```

### 5. 访问Superset

1. 在浏览器中打开: http://localhost:8088
2. 使用默认凭据登录:
   - 用户名: `admin`
   - 密码: `admin`

## 停止和重启

### 停止服务
```bash
docker-compose stop superset
# 或完全停止所有服务
docker-compose down
```

### 重启服务
```bash
docker-compose up -d superset
```

### 查看日志
```bash
# 实时日志
docker-compose logs -f superset

# 最近日志
docker logs superset_app --tail=50
```

## 故障排除

### 1. 容器无法启动

检查端口占用：
```bash
netstat -tlnp | grep :8088
```

检查容器权限：
```bash
docker run --rm --privileged python:3.9-slim python -c "
import threading
t = threading.Thread(target=lambda: print('OK'))
t.start()
t.join()
"
```

### 2. 数据库连接问题

检查PostgreSQL状态：
```bash
docker-compose ps db
docker logs capstone-project-25t2-9900-f16a-bread2_db_1
```

### 3. 页面无法访问

检查防火墙设置：
```bash
sudo ufw status
```

检查服务健康状态：
```bash
docker-compose ps
curl -f http://localhost:8088/health
```

## 安全注意事项

1. **privileged模式**: 当前配置使用了`privileged: true`来解决线程问题，这在开发环境中是可接受的，但在生产环境中需要考虑更精细的权限控制。

2. **默认密码**: 请在生产环境中修改默认的admin密码。

3. **网络访问**: 当前配置绑定到所有网络接口(0.0.0.0)，生产环境中建议限制访问范围。

## 系统要求

- **操作系统**: Ubuntu 20.04+ (其他Linux发行版可能需要不同的AppArmor配置)
- **内存**: 最少4GB RAM
- **磁盘**: 最少10GB可用空间
- **网络**: 8088端口可用

## 配置文件说明

### superset_config.py
- 配置了英文界面(`BABEL_DEFAULT_LOCALE = 'en'`)
- 数据库连接配置
- 功能标志设置

### .env
- 数据库连接参数
- 环境变量配置
- 线程限制参数

## 更新和维护

### 更新Superset版本
```bash
# 修改docker-compose.yml中的镜像版本
# 然后执行
docker-compose down
docker-compose pull superset
docker-compose up -d superset
```

### 数据备份
```bash
# 备份PostgreSQL数据
docker exec -t capstone-project-25t2-9900-f16a-bread2_db_1 pg_dumpall -c -U postgres > superset_backup.sql
```

## 联系和支持

如果遇到问题，请检查：
1. Docker和Docker Compose版本
2. 系统AppArmor状态
3. 端口占用情况
4. 容器日志信息

---

*最后更新: 2025-08-05*
*部署环境: Ubuntu 20.04, Docker 19.03.10, Docker Compose 1.29.2*