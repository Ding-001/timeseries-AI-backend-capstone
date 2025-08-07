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

### 🔮 TFT预测和异常检测
- 基于TFT（Temporal Fusion Transformer）的室内空气质量预测
- 实时异常检测和分析
- 多维度参数监控（CO2、温度、湿度、占用率）
- 智能阈值检测和同时段对比分析

### 📅 日期信息服务
- 天气数据获取和历史查询
- 假期信息查询（公共假期、学校假期）
- 校历信息管理（教学周期、学期信息）
- 综合日期信息一站式查询

## 项目结构

```
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── data_upload.py       # 数据上传API
│   │   │   ├── login.py             # 用户认证API
│   │   │   ├── users.py             # 用户管理API
│   │   │   ├── realtime_forecast.py # TFT预测和异常检测API
│   │   │   ├── date_info.py         # 日期信息服务API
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

### 实时预测和异常检测
- `GET /api/v1/realtime-forecast/hourly` - 获取室内空气质量预测数据
- `GET /api/v1/realtime-forecast/anomalies/summary` - 获取异常情况汇总

### 日期信息服务
- `GET /api/v1/date-info/weather` - 获取指定日期天气数据
- `GET /api/v1/date-info/holiday` - 获取指定日期假期信息
- `GET /api/v1/date-info/academic` - 获取指定日期校历信息
- `GET /api/v1/date-info/comprehensive` - 获取指定日期综合信息
- `GET /api/v1/date-info/weather/range` - 获取日期范围内的天气数据

### 用户管理
- `GET /api/v1/users/me` - 获取当前用户信息
- `PUT /api/v1/users/me` - 更新用户信息

## TFT实时预测和异常检测系统

### 🔮 功能概述
本系统集成了基于TFT（Temporal Fusion Transformer）的室内空气质量预测模型，提供实时预测和智能异常检测功能。

### 📊 API接口详情

#### 1. 获取小时预测数据
```bash
GET /api/v1/realtime-forecast/hourly?hours_ahead=1
```

**参数**:
- `hours_ahead`: 预测未来小时数 (1-24)

**响应示例**:
```json
{
  "total_floors": 3,
  "forecast_time": "2025-07-24T06:00:00",
  "floors": [
    {
      "floor_id": "1",
      "room_count": 2,
      "rooms": [
        {
          "room_id": "K17-101",
          "forecasts": [
            {
              "room_id": "K17-101",
              "co2": 568.45,
              "temperature": 23.05,
              "humidity": 42.62,
              "occupancy": 1.0,
              "timestamp": "2025-07-24T06:00:00"
            }
          ],
          "anomalies": [
            {
              "parameter": "co2",
              "value": 3000.0,
              "threshold_type": "high",
              "threshold_value": 2000.0,
              "severity": "severe"
            }
          ]
        }
      ]
    }
  ]
}
```

#### 2. 获取异常情况汇总
```bash
GET /api/v1/realtime-forecast/anomalies/summary?hours_ahead=1
```

**响应示例**:
```json
{
  "summary": {
    "total_rooms": 8,
    "total_floors": 3,
    "total_anomalies": 3,
    "anomaly_rate": 0.38
  },
  "breakdown": {
    "by_type": {
      "high": 1,
      "low": 1,
      "peer_deviation": 1
    },
    "by_severity": {
      "mild": 1,
      "moderate": 1,
      "severe": 1
    },
    "by_parameter": {
      "co2": 1,
      "temperature": 1,
      "humidity": 1
    }
  },
  "forecast_time": "2025-07-24T06:00:00"
}
```

### 🔍 异常检测参数

#### 监控参数
- **CO2浓度** (`co2`): 室内二氧化碳浓度 (ppm)
- **温度** (`temperature`): 室内温度 (°C)
- **湿度** (`humidity`): 室内相对湿度 (%)
- **占用率** (`occupancy`): 房间人员占用数量

#### 异常检测类型
1. **阈值检测** (`high`/`low`):
   - CO2: 300-2000 ppm
   - 温度: 15-35°C
   - 湿度: 20-80%
   - 占用率: 0-10人

2. **同时段对比** (`peer_deviation`):
   - 与同时间段其他房间数据对比
   - 检测显著偏离的异常值
   - 基于统计方差和Z-score计算

#### 严重程度分级
- **轻微** (`mild`): 略微超出正常范围
- **中等** (`moderate`): 明显异常，需要关注
- **严重** (`severe`): 严重异常，需要立即处理

### ⚙️ 异常检测配置
```python
THRESHOLDS = {
    "co2": {
        "low": 300, 
        "high": 2000, 
        "peer_deviation_factor": 2.0
    },
    "temperature": {
        "low": 15, 
        "high": 35, 
        "peer_deviation_factor": 1.5
    },
    "humidity": {
        "low": 20, 
        "high": 80, 
        "peer_deviation_factor": 1.5
    },
    "occupancy": {
        "low": 0, 
        "high": 10, 
        "peer_deviation_factor": 2.0
    }
}
```

### 📈 数据来源
预测数据来源于`iaq_predictions_v2`表，包含以下信息：
- 时间戳和空间标识
- 四项核心指标的预测值
- 楼层和建筑信息
- 预测元数据（预测时间、时间跨度等）

### 💡 使用示例

#### 1. 获取未来1小时的预测数据
```bash
curl -X GET "http://localhost:8000/api/v1/realtime-forecast/hourly?hours_ahead=1" \
     -H "accept: application/json"
```

#### 2. 获取未来6小时的异常汇总
```bash
curl -X GET "http://localhost:8000/api/v1/realtime-forecast/anomalies/summary?hours_ahead=6" \
     -H "accept: application/json"
```

#### 3. Python客户端示例
```python
import requests

# 获取预测数据
response = requests.get("http://localhost:8000/api/v1/realtime-forecast/hourly?hours_ahead=2")
forecast_data = response.json()

# 遍历楼层和房间
for floor in forecast_data['floors']:
    print(f"楼层 {floor['floor_id']}: {floor['room_count']} 个房间")
    
    for room in floor['rooms']:
        print(f"  房间 {room['room_id']}")
        
        # 检查异常
        if room['anomalies']:
            print(f"    ⚠️  发现 {len(room['anomalies'])} 个异常:")
            for anomaly in room['anomalies']:
                print(f"      - {anomaly['parameter']}: {anomaly['value']} ({anomaly['severity']})")
        else:
            print("    ✅ 无异常")
```

## 日期信息服务系统

### 📅 功能概述
日期信息服务提供天气数据、假期信息、校历数据的统一查询接口，支持TFT预测模型的特征工程需求。

### 🌤️ API接口详情

#### 1. 获取天气数据
```bash
GET /api/v1/date-info/weather?date_str=2025-07-23
```

**响应示例**:
```json
{
  "date": "2025-07-23",
  "temperature": 22.5,
  "humidity": 65.0,
  "precipitation": 0.0,
  "wind_speed": 12.3,
  "surface_pressure": 1013.2,
  "cloud_cover": 30.0,
  "weather_condition": "Partly Cloudy",
  "uv_index": 6,
  "outdoor_co2": 410.5
}
```

#### 2. 获取假期信息
```bash
GET /api/v1/date-info/holiday?date_str=2025-07-23
```

**响应示例**:
```json
{
  "date": "2025-07-23",
  "is_public_holiday": false,
  "is_school_holiday": true,
  "holiday_name": "Winter Break",
  "holiday_type": "school_holiday"
}
```

#### 3. 获取校历信息
```bash
GET /api/v1/date-info/academic?date_str=2025-07-23
```

**响应示例**:
```json
{
  "date": "2025-07-23",
  "is_teaching_period": false,
  "term_info": {
    "term": "semester_2",
    "year": 2025,
    "week_in_term": 0
  },
  "academic_week": null,
  "period_type": "break"
}
```

#### 4. 获取综合信息
```bash
GET /api/v1/date-info/comprehensive?date_str=2025-07-23
```

**响应示例**:
```json
{
  "date": "2025-07-23",
  "weather": {
    "date": "2025-07-23",
    "temperature": 22.5,
    "humidity": 65.0,
    "weather_condition": "Partly Cloudy",
    // ... 其他天气字段
  },
  "holiday": {
    "date": "2025-07-23",
    "is_public_holiday": false,
    "is_school_holiday": true,
    // ... 其他假期字段
  },
  "academic": {
    "date": "2025-07-23",
    "is_teaching_period": false,
    "period_type": "break",
    // ... 其他校历字段
  }
}
```

#### 5. 获取天气范围数据
```bash
GET /api/v1/date-info/weather/range?start_date=2025-07-20&end_date=2025-07-25
```

**响应示例**:
```json
{
  "start_date": "2025-07-20",
  "end_date": "2025-07-25",
  "total_days": 6,
  "weather_data": [
    {
      "date": "2025-07-20",
      "temperature": 21.0,
      "humidity": 70.0,
      "weather_condition": "Cloudy"
    },
    // ... 更多日期数据
  ]
}
```

### 📊 数据字段说明

#### 天气数据字段
- **temperature**: 温度 (°C)
- **humidity**: 相对湿度 (%)
- **precipitation**: 降水量 (mm)
- **wind_speed**: 风速 (km/h)
- **surface_pressure**: 地面气压 (hPa)
- **cloud_cover**: 云量 (%)
- **weather_condition**: 天气状况描述
- **uv_index**: 紫外线指数 (0-11)
- **outdoor_co2**: 室外CO2浓度 (ppm)

#### 假期信息字段
- **is_public_holiday**: 是否为公共假期
- **is_school_holiday**: 是否为学校假期
- **holiday_name**: 假期名称
- **holiday_type**: 假期类型

#### 校历信息字段
- **is_teaching_period**: 是否为教学期间
- **term_info**: 学期详细信息
- **academic_week**: 学术周数
- **period_type**: 时期类型 (teaching/break/exam)

### 💡 使用示例

#### 1. 获取今日综合信息
```bash
curl -X GET "http://localhost:8000/api/v1/date-info/comprehensive?date_str=$(date +%Y-%m-%d)" \
     -H "accept: application/json"
```

#### 2. 批量获取一周天气数据
```bash
curl -X GET "http://localhost:8000/api/v1/date-info/weather/range?start_date=2025-07-20&end_date=2025-07-27" \
     -H "accept: application/json"
```

#### 3. Python客户端示例
```python
import requests
from datetime import datetime, timedelta

# 获取未来7天的天气数据
start_date = datetime.now().strftime('%Y-%m-%d')
end_date = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')

response = requests.get(
    f"http://localhost:8000/api/v1/date-info/weather/range",
    params={
        "start_date": start_date,
        "end_date": end_date
    }
)

weather_data = response.json()

for day in weather_data['weather_data']:
    print(f"{day['date']}: {day['temperature']}°C, {day['weather_condition']}")
```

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
