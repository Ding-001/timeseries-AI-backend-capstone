# TFT模型数据处理和训练指南

## 数据处理流程概述

本项目已将IAQ原始数据成功转换为适合TFT（Temporal Fusion Transformer）模型训练的格式。

### 原始数据问题分析

**时间间隔问题**：
- 原始数据：15分钟间隔，过于密集
- 解决方案：聚合为1小时间隔

**数据缺失问题**：
- 原始数据：大量缺失值和不连贯的时间序列
- 解决方案：选择最完整的房间，插值处理缺失值

**数据质量问题**：
- 原始数据：包含异常值如'0.00.00.00.0'
- 解决方案：数据清洗和异常值过滤

### 数据处理结果

**最终数据集特征**：
- **时间跨度**: 2024-12-31 到 2025-04-14 (104天)
- **时间粒度**: 1小时 (2497个时间点)
- **房间数量**: 8个最完整的房间
- **完整度**: >77%
- **数据量**: 训练集13,976条，验证集3,000条，测试集3,000条

**选择的房间**：
1. K-C27-109 (81.3%完整度)
2. K-C27-106 (81.3%完整度)
3. K-C27-107 (81.3%完整度)
4. K-C27-108 (81.3%完整度)
5. K-C27-110 (81.3%完整度)
6. K-C27-G18 (81.3%完整度)
7. K-C27-G02 (80.8%完整度)
8. K-C27-G07 (77.9%完整度)

## 文件结构

```
data_preprocessing/
├── C27_2025_IAQ_data_wide_merged.csv          # 原始宽格式数据
├── process_data_merged.py                     # 数据合并脚本
├── tft_data_analysis.py                       # TFT适用性分析
├── prepare_tft_data.py                        # TFT数据预处理
├── tft_model_example.py                       # TFT模型训练示例
├── tft_data_temp.csv                          # TFT格式数据
├── tft_data_temp_train.csv                    # 训练集
├── tft_data_temp_val.csv                      # 验证集
├── tft_data_temp_test.csv                     # 测试集
├── tft_data_temp_room_mapping.csv             # 房间编码映射
└── tft_data_temp_time_mapping.csv             # 时间编码映射
```

## 数据格式说明

### TFT数据格式

生成的数据包含以下列：

| 列名 | 类型 | 说明 |
|------|------|------|
| entity_id | int | 房间编号 (0-7) |
| time_idx | int | 时间索引 (0-2496) |
| Temp | float | 目标变量(温度)，已标准化 |
| hour_of_day | int | 小时 (0-23) |
| day_of_week | int | 星期 (0-6) |
| month | int | 月份 (1-12) |
| is_weekend | int | 是否周末 (0/1) |
| is_business_hour | int | 是否工作时间 (0/1) |
| CO2 | float | CO2浓度，已标准化 |
| Humidity | float | 湿度，已标准化 |
| Occupancy | float | 占用率，已标准化 |

### 特征分类

**静态特征**：
- entity_id: 房间标识

**时变已知特征**：
- hour_of_day: 小时
- day_of_week: 星期
- month: 月份
- is_weekend: 周末标识
- is_business_hour: 工作时间标识

**时变未知特征**：
- Temp: 目标变量
- CO2: 二氧化碳浓度
- Humidity: 湿度
- Occupancy: 占用率

## 使用方法

### 1. 数据处理

```bash
# 生成TFT格式数据
python prepare_tft_data.py
```

### 2. 模型训练

```bash
# 需要先安装依赖
pip install pytorch-forecasting pytorch-lightning

# 训练TFT模型
python tft_model_example.py
```

### 3. 自定义配置

可以修改以下参数：

```python
# 训练参数
max_encoder_length = 168     # 编码器长度 (7天)
max_prediction_length = 24   # 预测长度 (24小时)
max_epochs = 50             # 最大训练轮数

# 模型参数
hidden_size = 64            # 隐藏层大小
attention_head_size = 4     # 注意力头数
dropout = 0.1               # Dropout率
```

## 模型性能

### 预期性能指标

**数据充足性**：
- ✅ 时间点数: 2497 (建议>500)
- ✅ 房间数: 8个多元时间序列
- ✅ 特征数: 11个(含时间特征)

**TFT模型优势**：
- 支持多元时间序列预测
- 自动特征选择和注意力机制
- 处理缺失值和不规则时间序列
- 提供可解释性分析

### 建议的预测任务

1. **短期预测** (1-24小时)：适合实时监控
2. **中期预测** (1-7天)：适合设备维护计划
3. **多房间预测**：同时预测多个房间的环境参数

## 扩展建议

### 1. 多目标预测

可以为不同目标变量创建数据集：

```python
# 处理不同目标变量
target_variables = ['Temp', 'CO2', 'Humidity', 'Occupancy']
for target in target_variables:
    prepare_tft_data(target_variable=target)
```

### 2. 数据增强

- 添加外部特征（天气、节假日）
- 增加滞后特征
- 使用滑动窗口统计特征

### 3. 模型优化

- 网格搜索超参数
- 集成多个模型
- 使用更长的历史数据

## 注意事项

1. **内存使用**：大数据集可能需要调整batch_size
2. **训练时间**：完整训练可能需要数小时
3. **GPU加速**：建议使用GPU加速训练
4. **数据质量**：定期检查数据完整性

## 故障排除

### 常见问题

1. **内存不足**：减少batch_size或max_encoder_length
2. **训练过慢**：使用GPU或减少limit_train_batches
3. **数据异常**：检查数据预处理步骤
4. **模型不收敛**：调整学习率或模型架构

### 联系方式

如有问题请检查：
1. 数据文件是否完整
2. 依赖包是否正确安装
3. 参数配置是否合理