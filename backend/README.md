# Backend API - 建筑传感器数据分析系统

## 项目概述

这是一个基于FastAPI的建筑传感器数据分析后端系统，提供用户认证、数据上传、预处理等功能。系统支持CO2、温度、湿度等传感器数据的处理和分析。

## 技术栈

- **FastAPI** - 现代、快速的Python Web框架
- **SQLAlchemy** - Python ORM，数据库操作
- **PostgreSQL** - 主数据库
- **Pydantic** - 数据验证和序列化
- **Pandas** - 数据处理和分析
- **Docker** - 容器化部署
- **JWT** - 用户认证

## 主要功能

### 🔐 用户认证系统
- 用户注册和登录
- JWT Token认证
- 密码重置功能
- 用户权限管理

### 📊 数据上传和处理
- 支持CSV和Excel文件上传
- 传感器数据验证和预处理
- 数据清洗和异常值处理
- 时间序列数据格式化

### 🔧 数据预处理模块
- 多进程并行数据处理
- 智能数据分割（按楼层、房间）
- 时区处理和格式化
- 数据质量检查和清洗

## 项目结构

```
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── data_upload.py    # 数据上传API
│   │   │   ├── login.py          # 用户认证API
│   │   │   ├── users.py          # 用户管理API
│   │   │   └── ...
│   │   └── main.py               # API路由配置
│   ├── core/
│   │   ├── config.py             # 配置管理
│   │   ├── security.py           # 安全相关
│   │   └── db.py                 # 数据库配置
│   ├── models.py                 # 数据模型
│   └── crud.py                   # 数据库操作
├── preprocess/                   # 数据预处理模块
│   ├── main.py                   # 主处理流程
│   ├── clean.py                  # 数据清洗
│   ├── split.py                  # 数据分割
│   └── timeslot.py               # 时间处理
├── Dockerfile                    # Docker镜像配置
├── pyproject.toml                # Python依赖配置
└── alembic.ini                   # 数据库迁移配置
```

## 快速开始

### 环境要求
- Python 3.10+
- PostgreSQL 17+
- Docker & Docker Compose

### 使用Docker启动（推荐）

1. **克隆项目**
```bash
git clone <repository-url>
cd <project-directory>
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，设置数据库密码等
```

3. **启动服务**
```bash
docker-compose up -d
```

4. **访问API文档**
```
http://localhost:8000/docs
```

### 本地开发

1. **安装依赖**
```bash
cd backend
pip install -e .
```

2. **启动数据库**
```bash
docker-compose up -d db
```

3. **运行后端服务**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API接口

### 认证相关
- `POST /api/v1/login/access-token` - 用户登录
- `POST /api/v1/signup` - 用户注册
- `POST /api/v1/password-recovery/{email}` - 密码重置

### 数据上传
- `POST /api/v1/data/upload/sensor-data` - 上传传感器数据文件

### 用户管理
- `GET /api/v1/users/me` - 获取当前用户信息
- `PUT /api/v1/users/me` - 更新用户信息

## 数据预处理

### 使用预处理模块
```python
from preprocess.main import preprocess_excel

# 处理Excel文件
preprocess_excel("path/to/your/data.xlsx")
```

### 预处理功能
- **并行处理**: 多进程加速Excel转换
- **数据清洗**: 自动处理异常值和缺失数据
- **智能分割**: 按楼层和房间自动分割数据
- **格式转换**: Excel → CSV → Parquet

## 配置说明

### 环境变量
```bash
# 数据库配置
POSTGRES_SERVER=localhost
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=app

# 安全配置
SECRET_KEY=your_secret_key
ACCESS_TOKEN_EXPIRE_MINUTES=11520

# 邮件配置（可选）
SMTP_HOST=smtp.gmail.com
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_password
```

## 开发指南

### 添加新的API端点
1. 在 `app/api/routes/` 下创建新的路由文件
2. 在 `app/api/main.py` 中注册路由
3. 添加相应的数据模型和CRUD操作

### 数据库迁移
```bash
# 创建新的迁移
alembic revision --autogenerate -m "description"

# 应用迁移
alembic upgrade head
```

### 运行测试
```bash
pytest
```

## 部署

### 生产环境部署
1. 修改 `.env` 文件中的生产配置
2. 使用 `docker-compose.prod.yml` 启动服务
3. 配置反向代理（如Nginx或Traefik）

### 健康检查
```bash
curl http://localhost:8000/api/v1/utils/health-check/
```

## 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 许可证

本项目基于 MIT 许可证开源。

---

**注意**: 这是一个活跃的开发项目，API可能会发生变化。
