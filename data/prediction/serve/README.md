# IAQ预测服务

一个封装完整的IAQ（室内空气质量）预测服务，可以直接读取原始的`C27_2025_IAQ_data_wide_merged.csv`格式文件并输出逆归一化后的预测结果。支持动态房间识别和完整的数据处理流水线。

## 文件结构

```
serve/
├── iaq_prediction_service.py           # 主预测脚本
├── best_multi.ckpt                     # 训练好的TFT模型权重
├── full_denormalization_params.json    # 逆归一化参数文件
├── README.md                           # 中文说明文档
└── README_EN.md                        # 英文说明文档
```

## 使用方法

### 命令行使用
```bash
# 基本用法
python iaq_prediction_service.py input_file.csv [output_file.csv]

# 使用默认输出文件名（自动生成时间戳）
python iaq_prediction_service.py /path/to/C27_2025_IAQ_data_wide_merged.csv

# 指定输出文件名
python iaq_prediction_service.py /path/to/C27_2025_IAQ_data_wide_merged.csv predictions.csv
```

### Python程序调用
```python
from iaq_prediction_service import IAQPredictionService

# 创建服务实例
service = IAQPredictionService()

# 执行预测
results = service.predict("input_data.csv", "output_predictions.csv")

# 查看结果统计
print(f"预测记录数: {len(results)}")
print(f"涉及房间: {results['SpaceIdentifier'].nunique()}")
```

## 输入格式

输入CSV文件必须包含以下列（与原始数据格式完全一致）：

| 列名 | 说明 | 示例 |
|------|------|------|
| `BuildingIdentifier` | 建筑标识符 | C27 |
| `SpaceIdentifier` | 房间标识符 | K-C27-106 |
| `Level` | 楼层信息 | L1 |
| `Timeslot` | 时间戳 | 2024-12-31 13:00:00 |
| `CO2` | 二氧化碳浓度 (ppm) | 414.0 |
| `Humidity` | 湿度 (%) | 79.3 |
| `Occupancy` | 占用率/人数 | 15.2 |
| `Temp` | 温度 (°C) | 22.8 |

**注意**: 允许存在缺失值，服务会自动处理。

## 输出格式

输出CSV文件采用与输入完全相同的格式：

| 列名 | 说明 | 示例 |
|------|------|------|
| `BuildingIdentifier` | 建筑标识符 | C27 |
| `SpaceIdentifier` | 房间标识符 | K-C27-106 |
| `Level` | 楼层信息 | L1 |
| `Timeslot` | 预测时间戳 | 2025-04-14 14:45:00 |
| `CO2` | 预测CO2浓度 (ppm) | 449.5 |
| `Humidity` | 预测湿度 (%) | 68.3 |
| `Occupancy` | 预测占用率 | 1.1 |
| `Temp` | 预测温度 (°C) | 22.7 |

**输出特点**：
- 每个房间预测未来24小时（24条记录）
- 时间基于输入数据的最后时间点向后推算
- 所有数值已完成逆归一化，为真实物理量

## 核心功能

### 1. 智能数据处理
- **动态房间识别**：自动从参数文件中识别支持的房间
- **时间特征工程**：自动生成小时、星期、节假日等特征
- **数据清洗**：处理缺失值和异常数据
- **标准化处理**：使用训练时的统计参数进行标准化

### 2. 高精度预测
- **TFT模型**：使用Temporal Fusion Transformer进行时序预测
- **多目标预测**：同时预测温度、CO2、湿度、占用率
- **房间特异性**：每个房间独立的归一化参数

### 3. 完整逆归一化
- **两步逆归一化**：
  1. 逆转TFT的GroupNormalizer归一化
  2. 逆转原始数据的Z-score标准化
- **物理量输出**：确保输出为真实的物理单位
- **合理性检查**：自动验证预测值的合理性

### 4. 鲁棒性设计
- **错误暴露**：移除过度的异常处理，便于调试
- **参数验证**：检查模型文件和参数文件完整性
- **详细日志**：输出处理过程和统计信息

## 支持的房间

系统动态识别以下房间（基于训练数据）：
- **L1层房间**: K-C27-106, K-C27-107, K-C27-108, K-C27-109, K-C27-110
- **地下室房间**: K-C27-G02, K-C27-G03, K-C27-G07, K-C27-G18

## 预测指标范围

| 指标 | 正常范围 | 单位 |
|------|----------|------|
| 温度 | 15-30 | °C |
| CO2浓度 | 300-800 | ppm |
| 湿度 | 20-80 | % |
| 占用率 | 0-50 | 人 |

## 依赖环境

### Python包要求
```bash
pip install torch pytorch-forecasting pandas numpy scikit-learn holidays
```

### 系统要求
- Python 3.7+
- 内存: 至少4GB（处理大型数据集）
- 存储: 至少1GB可用空间

## 使用示例

### 完整工作流程
```bash
# 1. 准备输入数据（确保格式正确）
# input: C27_2025_IAQ_data_wide_merged.csv

# 2. 运行预测
python iaq_prediction_service.py C27_2025_IAQ_data_wide_merged.csv predictions.csv

# 3. 查看结果
head predictions.csv
```

### 典型输出信息
```
✓ IAQ预测服务初始化完成
=== IAQ预测服务 ===
处理后数据形状: (89892, 19)
时间范围: 2024-12-31 13:00:00 到 2025-04-14 13:45:00
房间数: 9
预测结果形状: torch.Size([9, 24, 4])
逆归一化完成！
物理量预测结果统计:
  Temp: 均值=23.05, 范围=[20.27, 25.98] ✓
  CO2: 均值=428.14, 范围=[408.95, 605.33] ✓
  Humidity: 均值=73.29, 范围=[63.10, 107.67] ⚠️
  Occupancy: 均值=2.55, 范围=[0.70, 23.49] ✓

✓ 预测完成！
预测记录数: 216
涉及房间: 9
时间范围: 2025-04-14 14:45:00 到 2025-04-15 13:45:00
```

## 故障排除

### 常见问题

1. **ImportError**: 缺少依赖包
   ```bash
   pip install pytorch-forecasting
   ```

2. **房间数据不足**: 每个房间需要至少108个时间点
   - 检查输入数据的时间跨度
   - 确保房间ID正确

3. **内存不足**: 处理大数据集时
   - 增加系统内存
   - 减少输入数据大小

4. **预测值异常**: 超出合理范围
   - 检查输入数据质量
   - 验证时间序列连续性

### 调试模式
代码已移除过度的异常处理，错误信息会直接显示，便于问题定位。

## 技术架构

- **模型**: Temporal Fusion Transformer (TFT)
- **框架**: PyTorch Forecasting
- **数据处理**: Pandas + NumPy
- **时间处理**: Python datetime + holidays
- **预测窗口**: 24小时
- **编码器长度**: 84-168小时

## 版本历史

- **v1.2**: 移除硬编码房间映射，支持动态房间识别
- **v1.1**: 修复逆归一化逻辑，输出格式与输入保持一致
- **v1.0**: 初始版本，基础预测功能