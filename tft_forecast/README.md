# TFT室内空气质量预测系统

## 概述
本系统基于Temporal Fusion Transformer (TFT)深度学习模型，为UNSW室内空气质量监测系统提供未来30天的预测能力。

## 主要功能
- 🔮 预测未来30天的CO2、温度、湿度和占用率
- 🔄 每周自动训练更新模型
- ⏰ 每6小时自动执行预测
- 🎯 智能模型版本管理和自动切换
- 📊 预测性能监控和评估

## 快速开始

### 环境要求
- Python 3.9
- PostgreSQL 13+
- CUDA 11.4 (服务器环境)
- Apache Airflow 2.0+
- Conda/Miniconda

### 环境设置
```bash
cd tft_forecast

# 方法1: 使用自动化脚本
source setup_env.sh

# 方法2: 手动创建环境
conda env create -f environment.yml
conda activate tft_iaq

# 验证环境
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```

### 配置数据库
确保ETL系统的PostgreSQL数据库可访问，并创建预测表：
```bash
python scripts/create_prediction_tables.py
```

### 训练第一个模型
```bash
python scripts/train_model.py --days 90 --output ./model_artifacts
```

### 执行预测
```bash
python scripts/predict.py --model latest --horizon 30
```

## 系统架构
详见 [todo.md](./todo.md) 中的完整设计方案。

## 与ETL系统集成
本系统设计为与现有ETL系统无缝集成：
- 从 `iaq_wide_v2` 表读取训练数据
- 将预测结果写入 `iaq_predictions_v2` 表
- 通过Airflow协调训练和预测任务

## 开发状态
当前处于开发初期，详细进度请查看 [todo.md](./todo.md)。

## 联系方式
项目组：9900-f16a-bread2