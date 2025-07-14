# IAQ温度预测TFT模型完整方案

## 📋 项目概述

本项目基于我们预处理的IAQ数据，使用Temporal Fusion Transformer (TFT) 模型进行室内温度预测。完整的流水线包括数据适配、模型训练、性能评估和结果分析。

### 🎯 核心特性

- **单目标预测**: 专注于温度预测，提供高精度结果
- **多房间支持**: 同时预测9个房间的温度变化
- **时间序列建模**: 168小时历史数据预测未来24小时
- **房间级分析**: 详细的房间级别性能评估
- **完整评估**: 多维度性能指标和可视化分析
- **自动化流程**: 一键运行完整训练和评估流水线

## 📊 数据信息

### 输入数据
- **来源**: `../data_preprocessing/TFT_data/`
- **格式**: 改进版TFT标准格式
- **房间数**: 9个高质量房间
- **时间跨度**: 2497小时 (约104天)
- **特征**: 温度、CO2、湿度、占用率 + 时间特征

### 数据质量
- **完整度**: >77% (所有选定房间)
- **连续性**: 完美时间连续性
- **标准化**: 已标准化处理
- **缺失值**: 已插值处理

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装依赖
pip install -r requirements.txt

# 核心依赖包
pip install pytorch-forecasting pytorch-lightning torch pandas numpy matplotlib seaborn scikit-learn holidays
```

### 2. 一键运行完整流水线

```bash
# 执行完整的训练和评估流程
python run_iaq_pipeline.py
```

这个命令会自动执行：
1. ✅ 环境和数据检查
2. 📊 数据格式适配
3. 🧠 TFT模型训练
4. 📈 模型性能评估
5. 📋 结果总结和报告生成

### 3. 分步执行 (可选)

如果需要分步执行或自定义参数：

```bash
# 步骤1: 数据适配
python src/adapt_iaq_data.py

# 步骤2: 模型训练
python src/train_iaq_tft.py --max_epochs 30 --batch_size 32

# 步骤3: 模型评估
python src/evaluate_iaq_model.py --batch_size 32
```

## 📁 项目结构

```
prediction/
├── run_iaq_pipeline.py              # 🚀 一键运行脚本
├── README_IAQ_TFT.md               # 📖 本文档
├── requirements.txt                 # 📦 依赖包列表
├── src/                           # 📂 源代码
│   ├── adapt_iaq_data.py          # 📊 数据适配脚本
│   ├── train_iaq_tft.py           # 🧠 TFT训练脚本
│   ├── evaluate_iaq_model.py      # 📈 增强评估脚本
│   └── utils_io.py                # 🛠️ 工具函数
├── input_data/                    # 📂 适配后数据 (自动生成)
│   ├── train_data.csv
│   ├── val_data.csv
│   ├── test_data.csv
│   └── data_info.json
├── models/                        # 📂 训练模型 (自动生成)
│   ├── best.ckpt                  # 🏆 最佳模型
│   └── training_config.json       # ⚙️ 训练配置
├── logs/                          # 📂 训练日志 (自动生成)
└── iaq_results/                   # 📂 评估结果 (自动生成)
    ├── evaluation_report.html     # 📋 HTML报告
    ├── overall_metrics.json       # 📊 整体指标
    ├── room_metrics.csv          # 🏠 房间分析
    ├── detailed_predictions.csv   # 📈 预测结果
    └── plots/                     # 📊 可视化图表
```

## ⚙️ 配置参数

### 训练参数
```python
--max_epochs 30                    # 最大训练轮数
--batch_size 32                    # 批次大小
--learning_rate 0.0003             # 学习率
--hidden_size 64                   # 隐藏层大小
--attention_head_size 4            # 注意力头数
--dropout 0.1                      # Dropout率
--max_encoder_length 168           # 编码器长度 (7天)
--max_prediction_length 24         # 预测长度 (24小时)
```

### 模型架构
- **模型类型**: Temporal Fusion Transformer
- **输入历史**: 168小时 (7天)
- **预测窗口**: 24小时 (1天)
- **目标变量**: 温度 (Temp1)
- **协变量**: CO2, 湿度, 占用率
- **时间特征**: 小时, 星期, 月份, 节假日等

## 📈 性能评估

### 评估指标
- **MAE**: 平均绝对误差
- **RMSE**: 均方根误差  
- **R²**: 决定系数
- **MAPE**: 平均绝对百分比误差
- **SMAPE**: 对称平均绝对百分比误差
- **NRMSE**: 标准化均方根误差

### 分析维度
1. **整体性能**: 所有房间的综合表现
2. **房间级别**: 每个房间的详细分析
3. **时间模式**: 不同时间段的预测准确性
4. **误差分布**: 预测误差的统计分析

### 可视化输出
- 📊 整体预测散点图
- 🏠 房间性能对比图
- 📈 时间序列预测示例
- 📉 误差分布图

## 🎯 预期性能

基于我们高质量的数据集，预期性能指标：

- **温度预测RMSE**: < 1.0°C
- **平均MAE**: < 0.8°C
- **模型R²**: > 0.85
- **房间一致性**: 各房间性能差异 < 20%

## 🔧 自定义和扩展

### 修改目标变量
```python
# 在 adapt_iaq_data.py 中修改
target_column = 'CO2'  # 改为预测CO2
target_column = 'Humidity'  # 改为预测湿度
```

### 调整时间窗口
```python
# 在训练脚本中修改
--max_encoder_length 336    # 14天历史
--max_prediction_length 48  # 48小时预测
```

### 添加新特征
```python
# 在数据适配脚本中添加
time_varying_known_reals = [
    "hour", "weekday", "month", 
    "temperature_outdoor",  # 新增室外温度
    "humidity_outdoor"      # 新增室外湿度
]
```

## 📋 故障排除

### 常见问题

1. **依赖包问题**
   ```bash
   pip install --upgrade pytorch-forecasting pytorch-lightning
   ```

2. **内存不足**
   ```bash
   # 减少批次大小
   python src/train_iaq_tft.py --batch_size 16
   ```

3. **GPU使用**
   ```bash
   # 确保PyTorch可以访问GPU
   python -c "import torch; print(torch.cuda.is_available())"
   ```

4. **数据文件缺失**
   ```bash
   # 确保TFT数据预处理已完成
   ls ../data_preprocessing/TFT_data/tft_data_temp_improved*.csv
   ```

### 性能调优

- **提高精度**: 增加`hidden_size`和`max_encoder_length`
- **加快训练**: 减少`batch_size`和`max_epochs`
- **内存优化**: 使用梯度累积和混合精度训练

## 📚 输出文件说明

### 训练输出
- `models/best.ckpt`: 最佳模型检查点
- `models/training_config.json`: 完整训练配置
- `logs/`: TensorBoard训练日志

### 评估输出
- `evaluation_report.html`: 完整的HTML评估报告
- `overall_metrics.json`: 整体性能指标
- `room_metrics.csv`: 房间级别详细分析
- `detailed_predictions.csv`: 完整预测结果数据
- `plots/`: 所有可视化图表

### 使用预测结果
```python
# 加载预测结果
import pandas as pd
predictions = pd.read_csv('iaq_results/detailed_predictions.csv')

# 加载房间性能
room_performance = pd.read_csv('iaq_results/room_metrics.csv')

# 找出最佳表现房间
best_room = room_performance.loc[room_performance['MAE'].idxmin(), 'room']
print(f"最佳预测房间: {best_room}")
```

## 🤝 贡献和支持

这个项目专门为IAQ温度预测任务设计，基于高质量的预处理数据和成熟的TFT框架。如有问题或需要功能扩展，请参考代码注释或联系开发团队。

## 📄 许可和致谢

- 基于pytorch-forecasting框架
- 使用Google研究院的TFT模型
- 数据来源于UNSW C27建筑IAQ监测系统