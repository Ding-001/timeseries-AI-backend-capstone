# TFT预测系统使用说明

## 📋 系统概述

TFT（Temporal Fusion Transformer）预测系统是一个完整的时间序列预测解决方案，用于预测室内空气质量（IAQ）数据。系统支持从数据库读取历史数据、执行AI预测、并将结果写入预测表的完整流程。

## 🚀 快速开始

### 1. 启动系统
```bash
# 启动Docker容器（会自动安装所有依赖）
docker-compose up -d

# 等待约2-3分钟包安装完成后，执行预测
docker-compose exec tft-prediction python3 main.py
```

### 2. 查看结果
预测结果会自动写入数据库的 `iaq_predictions_v2` 表中。

## ⚙️ 配置文件说明

系统通过 `prediction_config.yml` 进行配置：

### 核心配置项

```yaml
prediction:
  # 时间模式
  time_mode: "manual"  # "current" 或 "manual"
  
  # 预测开始时间（manual模式下生效）
  manual_start_time: "2025-04-10 00:00:00"
  
  # 预测间隔（分钟）
  time_interval_minutes: 30
  
  # 分批预测配置
  batch_prediction:
    enabled: true        # 启用分批预测以支持长期预测
    target_hours: 168    # 目标预测时长（小时）
  
  # 历史数据配置
  data:
    history_days: 14                          # 模型输入的历史数据天数
    history_end_time: "2025-04-10 00:00:00"  # 历史数据截止时间
```

### 时间模式详解

#### 1. current 模式（实时预测）
- 从当前时间开始预测
- 使用数据库最新数据作为历史输入
- 适用于实时预测场景

#### 2. manual 模式（指定时间预测）
- 从指定时间开始预测
- 可精确控制历史数据范围
- 适用于历史回测或特定时间段预测

## 🔧 系统架构

### 核心模块

```
prediction_dev/
├── main.py                    # 主入口程序
├── predictor.py              # 核心预测器
├── prediction_config.yml     # 配置文件
├── data/
│   ├── data_loader.py       # 数据加载器
│   └── preprocessor.py      # 数据预处理器
├── config/
│   └── data_config.py       # 数据配置
├── db_writer.py             # 数据库写入器
├── checkpoints/             # 模型权重文件
└── docker-compose.yml       # Docker配置
```

### 数据流程

```
历史数据库 → 数据加载 → 数据预处理 → TFT模型预测 → 结果后处理 → 预测数据库
```

## 🎯 功能特性

### 1. 智能数据选择
- 优先使用最近14天数据
- 数据不足时自动扩展时间窗口
- 支持手动指定历史数据时间范围

### 2. 分批预测支持
- 突破模型168步（84小时）的单次预测限制
- 支持任意长度预测（如168小时/7天）
- 自动分批执行并合并结果

### 3. 灵活时间配置
- **current模式**：实时预测
- **manual+latest**：从历史数据最新时间继续
- **manual+指定时间**：从特定时间开始

### 4. 完整数据处理
- 异常值检测和处理
- 缺失值填充
- 特征工程（滞后特征、周期性特征）
- 数据标准化

## 📊 预测输出

### 预测目标变量
- **CO2浓度** (ppm)
- **温度** (°C)
- **湿度** (%)
- **人员占用率** (人数)

### 预测结果表结构
```sql
-- iaq_predictions_v2 表结构
id                    SERIAL PRIMARY KEY
timeslot             TIMESTAMP          -- 预测时间点
space_identifier     INTEGER            -- 房间标识
co2                  FLOAT              -- CO2预测值
temperature          FLOAT              -- 温度预测值
humidity             FLOAT              -- 湿度预测值  
occupancy            FLOAT              -- 占用率预测值
prediction_date      TIMESTAMP          -- 预测生成时间
prediction_horizon_hours INTEGER        -- 预测跨度(小时)
source               VARCHAR            -- 预测来源
created_at           TIMESTAMP          -- 创建时间
updated_at           TIMESTAMP          -- 更新时间
```

## 🛠️ 常用操作

### 修改预测时间范围
```yaml
# 预测7天（168小时）
batch_prediction:
  enabled: true
  target_hours: 168

# 预测3天（72小时）  
batch_prediction:
  enabled: true
  target_hours: 72
```

### 切换到实时预测模式
```yaml
prediction:
  time_mode: "current"
```

### 指定历史数据时间范围
```yaml
prediction:
  manual_start_time: "2025-05-01 00:00:00"
  data:
    history_end_time: "2025-05-01 00:00:00"  # 历史数据截止时间
```

## 🐛 故障排除

### 常见问题

#### 1. 包安装失败
```bash
# 重新构建Docker容器
docker-compose down
docker-compose up --build -d
```

#### 2. 数据库连接失败
检查环境变量配置：
```yaml
environment:
  - POSTGRES_SERVER=localhost
  - POSTGRES_PORT=5433      # 注意：使用ETL数据库端口
  - POSTGRES_DB=app
  - POSTGRES_USER=postgres
  - POSTGRES_PASSWORD=changethis
```

#### 3. 模型文件缺失
确保以下文件存在：
```
checkpoints/
├── best_model.ckpt           # 训练好的TFT模型
├── training_dataset.pkl     # 训练数据集
└── validation_dataset.pkl   # 验证数据集
```

#### 4. 预测时间范围错误
检查配置文件中的时间逻辑：
- `manual_start_time`: 预测开始时间
- `history_end_time`: 历史数据截止时间
- 确保历史数据截止时间 >= 预测开始时间

## 📈 性能优化

### 1. 批处理配置
```yaml
# 适中的批次大小，平衡性能和内存使用
batch_prediction:
  target_hours: 168  # 不建议超过336小时
```

### 2. 历史数据范围
```yaml
data:
  history_days: 14   # 保持14天，模型最优性能
```

### 3. 预测间隔
```yaml
# 30分钟间隔提供最佳精度
time_interval_minutes: 30  # 不建议修改
```

## 🔄 集成指南

### 后端API集成

```python
# 示例：调用预测系统
import subprocess
import json

def run_prediction():
    """执行预测并返回结果"""
    try:
        # 执行预测
        result = subprocess.run([
            'docker-compose', 'exec', '-T', 'tft-prediction', 
            'python3', 'main.py'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            return {"status": "success", "message": "预测完成"}
        else:
            return {"status": "error", "message": result.stderr}
            
    except Exception as e:
        return {"status": "error", "message": str(e)}
```

### 数据库查询示例

```sql
-- 查询最新预测结果
SELECT 
    timeslot,
    space_identifier,
    co2,
    temperature,
    humidity,
    occupancy
FROM iaq_predictions_v2 
WHERE prediction_date = (
    SELECT MAX(prediction_date) FROM iaq_predictions_v2
)
ORDER BY space_identifier, timeslot;
```

## 📞 支持

### 系统状态检查
```bash
# 检查容器状态
docker-compose ps

# 查看容器日志
docker-compose logs tft-prediction

# 进入容器调试
docker-compose exec tft-prediction bash
```

### 日志级别
系统提供详细的日志输出，包括：
- 📊 数据加载进度
- 🔧 预处理步骤
- 🧠 模型推理状态
- 💾 数据库写入结果

通过观察日志可以快速定位问题并了解系统运行状态。

---

## 📝 更新日志

### v1.0.0 (当前版本)
- ✅ 完整的端到端预测流程
- ✅ 分批预测支持
- ✅ 灵活的时间配置
- ✅ Docker容器化部署
- ✅ 详细的配置文档

---

**注意**: 本系统专为室内空气质量预测设计，预测精度依赖于历史数据质量和模型训练效果。建议在生产环境使用前进行充分测试。