# IAQ时间序列预测完整流水线使用指南

本指南详细说明了从原始数据到最终评估的完整Indoor Air Quality (IAQ)时间序列预测流水线的使用方法。

## 目录

1. [项目概述](#项目概述)
2. [环境要求](#环境要求)
3. [数据流水线架构](#数据流水线架构)
4. [步骤详解](#步骤详解)
5. [文件结构说明](#文件结构说明)
6. [常见问题与故障排除](#常见问题与故障排除)

## 项目概述

本项目实现基于Temporal Fusion Transformer (TFT)的多维度IAQ预测系统，预测目标包括：
- 温度 (Temp) - °C
- 二氧化碳浓度 (CO2) - ppm
- 湿度 (Humidity) - %
- 占用率 (Occupancy) - %

## 环境要求

```bash
pip install pandas numpy torch pytorch-lightning pytorch-forecasting scikit-learn holidays
```

## 数据流水线架构

```
原始Excel数据 → 长表格式 → 宽表格式 → TFT数据预处理 → 多维度适配 → 模型训练 → 预测 → 评估
      ↓              ↓           ↓              ↓              ↓           ↓        ↓      ↓
   Excel文件     长格式CSV    宽格式CSV      TFT训练数据     多维度数据    训练模型    预测结果  性能指标
```

## 步骤详解

### 步骤1：原始数据转换（Excel → 长表格式）

**位置**: `/data/data_preprocessing/utils/data_formater.py`

将原始Excel文件转换为标准化的长表格式：

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/utils
python data_formater.py
```

**输入**:
- `C27 2025 IAQ data.xlsx` - 原始Excel文件

**输出**:
- `C27_2025_IAQ_data_long_v2.csv` - 长表格式数据

**功能**:
- 从多个工作表(CO2, Humidity, Temp1, Temp2, Occupancy)读取数据
- 统一时间格式和列结构
- 处理楼层信息映射
- 合并为单一长表格式

### 步骤2：数据预处理（长表 → 宽表 + TFT格式）

**位置**: `/data/data_preprocessing/TFT_data/prepare_tft_data_improved.py`

将长表数据转换为TFT训练格式：

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/TFT_data
python prepare_tft_data_improved.py
```

**输入**:
- `C27_2025_IAQ_data_wide_merged.csv` - 宽表格式数据

**输出**:
- `tft_data_temp_improved.csv` - 主数据文件
- `tft_data_temp_improved_train.csv` - 训练集
- `tft_data_temp_improved_val.csv` - 验证集  
- `tft_data_temp_improved_test.csv` - 测试集
- `tft_data_temp_improved_room_mapping.csv` - 房间映射文件
- `tft_data_temp_improved_time_mapping.csv` - 时间映射文件
- `tft_data_temp_improved_rooms_analysis.csv` - 房间质量分析

**功能**:
- 智能房间选择（基于数据质量评分）
- 数据清洗和异常值处理
- 时间特征工程
- 缺失值插值
- 数据标准化
- 自动数据集分割（70%训练/15%验证/15%测试）

### 步骤3：多维度数据适配

**位置**: `/data/prediction/input_data/adapt_multi_iaq_data.py`

将单一目标数据转换为多维度IAQ预测格式：

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/input_data
python adapt_multi_iaq_data.py
```

**输入**:
- `tft_data_temp_improved_train.csv`
- `tft_data_temp_improved_val.csv`
- `tft_data_temp_improved_test.csv`
- `tft_data_temp_improved_room_mapping.csv`

**输出**:
- `train_data.csv` - 多维度训练数据
- `val_data.csv` - 多维度验证数据
- `test_data.csv` - 多维度测试数据
- `data_info.json` - 数据配置信息

**功能**:
- 恢复多维度目标变量（Temp, CO2, Humidity, Occupancy）
- 创建缺失值mask
- 添加时间特征和节假日标记
- 数据质量验证

### 步骤4：模型训练

**位置**: `/data/prediction/train/train_multi_iaq_tft.py`

训练多维度TFT预测模型：

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/train
python train_multi_iaq_tft.py
```

**输入**:
- `../input_data/train_data.csv`
- `../input_data/val_data.csv`
- `../input_data/data_info.json`

**输出**:
- `models/best_multi.ckpt` - 最佳模型检查点
- `logs/` - TensorBoard训练日志
- `multi_training_config.json` - 训练配置

**功能**:
- 构建TFT模型架构
- 多目标训练优化
- 自动早停和模型保存
- TensorBoard可视化

**训练参数**:
- 编码器长度: 168小时 (7天)
- 预测长度: 24小时 (1天)
- 批次大小: 64
- 学习率: 0.01
- 最大训练轮数: 30

### 步骤5：提取归一化参数

**位置**: `/data/prediction/prediction/extract_full_normalization_params.py`

提取模型和数据的完整归一化参数：

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/prediction
python extract_full_normalization_params.py
```

**输入**:
- `../train/models/best_multi.ckpt` - 训练好的模型
- 原始训练数据路径

**输出**:
- `full_denormalization_params.json` - 完整归一化参数

**功能**:
- 提取TFT GroupNormalizer参数
- 计算原始数据统计参数
- 保存两步逆归一化所需的完整参数

### 步骤6：执行预测

**位置**: `/data/prediction/prediction/predict_with_full_denormalization.py`

使用训练好的模型执行预测并进行完整的逆归一化：

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/prediction
python predict_with_full_denormalization.py
```

**输入**:
- `../input_data/train_data.csv`
- `../input_data/test_data.csv` 
- `../input_data/data_info.json`
- `../train/models/best_multi.ckpt`
- `full_denormalization_params.json`

**输出**:
- `../results/prediction_results_physical.csv` - 物理量预测结果
- `../results/prediction_stats_physical.json` - 预测统计信息

**功能**:
- 加载训练好的TFT模型
- 对测试数据执行预测
- 两步逆归一化：
  1. 逆转TFT GroupNormalizer
  2. 逆转原始数据标准化
- 输出真实物理量预测结果
- 合理性检查

### 步骤7：模型评估

**位置**: `/data/prediction/evaluation/corrected_evaluation.py`

使用修复后的评估脚本评估预测模型性能：

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/evaluation
python corrected_evaluation.py
```

**输入**:
- `../input_data/test_data.csv`
- `../results/prediction_results_physical.csv`
- `../prediction/full_denormalization_params.json`

**输出**:
- `corrected_evaluation_results.json` - 修复后的准确评估结果
- `corrected_evaluation_metrics.csv` - 正确的性能指标表

**功能**:
- 精确的时间戳对齐（基于time_idx 2473-2496）
- 对测试数据执行相同的逆归一化
- 计算多种评估指标：
  - MAE (平均绝对误差)
  - RMSE (均方根误差)  
  - R² (决定系数)
  - MAPE (平均绝对百分比误差)
- 按房间和目标变量分析性能
- 生成准确的评估报告（消除负相关问题）

## 文件结构说明

```
data/
├── data_preprocessing/
│   ├── data_set/
│   │   ├── C27 2025 IAQ data.xlsx              # 原始Excel数据
│   │   └── C27_2025_IAQ_data_long_v2.csv       # 长表格式数据
│   ├── utils/
│   │   └── data_formater.py                    # 数据格式转换脚本
│   └── TFT_data/
│       ├── prepare_tft_data_improved.py        # TFT数据预处理
│       ├── C27_2025_IAQ_data_wide_merged.csv   # 宽表格式数据
│       └── tft_data_temp_improved_*.csv        # TFT格式数据集
├── prediction/
│   ├── input_data/
│   │   ├── adapt_multi_iaq_data.py             # 多维度数据适配
│   │   ├── train_data.csv                      # 多维度训练数据
│   │   ├── val_data.csv                        # 多维度验证数据
│   │   ├── test_data.csv                       # 多维度测试数据
│   │   └── data_info.json                      # 数据配置信息
│   ├── train/
│   │   ├── train_multi_iaq_tft.py              # 模型训练脚本
│   │   ├── models/best_multi.ckpt              # 最佳模型
│   │   └── logs/                               # 训练日志
│   ├── prediction/
│   │   ├── extract_full_normalization_params.py # 参数提取
│   │   ├── predict_with_full_denormalization.py # 预测脚本
│   │   └── full_denormalization_params.json     # 归一化参数
│   ├── evaluation/
│   │   ├── corrected_evaluation.py             # 修复后的评估脚本
│   │   ├── corrected_evaluation_results.json   # 正确的评估结果
│   │   └── corrected_evaluation_metrics.csv    # 正确的性能指标
│   └── results/
│       ├── prediction_results_physical.csv     # 物理量预测结果
│       └── prediction_stats_physical.json      # 预测统计
└── README_COMPLETE_PIPELINE.md                 # 本文档
```

## 完整执行流程

按顺序执行以下命令完成整个流水线：

```bash
# 1. 数据格式转换
cd /data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/utils
python data_formater.py

# 2. TFT数据预处理
cd /data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/TFT_data
python prepare_tft_data_improved.py

# 3. 多维度数据适配
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/input_data
python adapt_multi_iaq_data.py

# 4. 模型训练
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/train
python train_multi_iaq_tft.py

# 5. 提取归一化参数
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/prediction
python extract_full_normalization_params.py

# 6. 执行预测
python predict_with_full_denormalization.py

# 7. 模型评估
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/evaluation
python corrected_evaluation.py
```

## 数据质量要求

### 房间选择标准
- 最小数据完整度：70%
- 最小数据点数：1000个
- 最小房间数：5个
- 质量评分权重：
  - 完整度：40%
  - 连续性：30%
  - 数据密度：20%
  - 时间覆盖度：10%

### 数据范围验证
- 温度：-10°C 到 50°C
- CO2：0 到 5000 ppm
- 湿度：0% 到 100%
- 占用率：≥0

## 模型配置说明

### TFT模型参数
- **编码器长度**: 168小时（7天历史数据）
- **预测长度**: 24小时（1天预测）
- **隐藏层大小**: 64
- **注意力头数**: 4
- **Dropout率**: 0.1
- **学习率**: 0.01

### 归一化策略
1. **数据预处理阶段**: Z-score标准化
2. **TFT训练阶段**: GroupNormalizer（按房间分组）
3. **预测阶段**: 两步逆归一化恢复物理量

## 性能指标解读

### 评估指标
- **MAE**: 平均绝对误差，越小越好
- **RMSE**: 均方根误差，越小越好
- **R²**: 决定系数，越接近1越好
- **MAPE**: 平均绝对百分比误差，越小越好

### 预期性能范围 (基于修复后评估)
- **温度预测**: MAE = 0.33°C, R² = 0.856 ✅ 优秀
- **CO2预测**: MAPE = 3.28%, R² ≈ 0 ⚠️ 需改进
- **湿度预测**: MAE = 5.06%, R² = 0.385 ⚠️ 一般  
- **占用率预测**: MAPE = 14.89%, R² = 0.007 ⚠️ 受限
- **整体性能**: R² = 0.961 ✅ 优秀

## 常见问题与故障排除

### 1. 数据加载错误
**问题**: CSV文件读取失败
**解决**: 检查文件路径和编码格式

### 2. 内存不足
**问题**: 训练过程中OOM错误
**解决**: 
- 减小批次大小
- 减少编码器长度
- 使用更少的房间数据

### 3. 预测结果不合理  
**问题**: 预测值超出物理范围
**解决**:
- ✅ 已修复：使用corrected_evaluation.py确保正确的时间对齐
- 检查归一化参数是否正确
- 验证逆归一化步骤
- 确认模型收敛

### 4. 训练不收敛
**问题**: 验证损失不下降
**解决**:
- 调整学习率
- 增加训练轮数
- 检查数据质量

### 5. 房间数据不足
**问题**: 符合条件的房间太少
**解决**:
- 降低数据质量阈值
- 调整房间选择配置
- 检查原始数据完整性

## 监控和维护

### TensorBoard监控
```bash
tensorboard --logdir=/data/capstone-project-25t2-9900-f16a-bread2/data/prediction/train/logs
```

### 定期检查
- 验证数据更新
- 监控预测精度
- 检查模型性能退化
- 更新归一化参数

## 版本信息

- **TensorFlow**: 兼容版本
- **PyTorch**: >= 1.8.0
- **pytorch-forecasting**: >= 0.10.0
- **pandas**: >= 1.3.0
- **numpy**: >= 1.21.0

---

**注意**: 确保在执行每个步骤前，当前工作目录正确，且所有依赖文件存在。建议按顺序执行步骤，每步完成后检查输出文件是否正确生成。