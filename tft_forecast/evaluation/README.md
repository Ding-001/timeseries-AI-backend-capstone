# TFT评估系统

## 概述

TFT评估系统提供了统一的评估管理框架，支持训练和测试阶段的模型评估，包含反标准化、文件组织和结果追踪功能。

## 文件结构

```
evaluation/
├── evaluation_manager.py          # 核心评估管理器
├── README.md                      # 本文档
└── results/                       # 评估结果目录
    └── {training_session_id}/     # 按训练会话组织
        ├── test_evaluation_{timestamp}.json
        ├── test_evaluation_report_{timestamp}.txt
        ├── validation_evaluation_{timestamp}.json
        └── validation_evaluation_report_{timestamp}.txt
```

## 核心功能

### 1. 评估管理器 (EvaluationManager)

主要功能：
- ✅ 统一的评估接口
- ✅ 自动反标准化处理
- ✅ 标准化文件组织
- ✅ 训练会话追踪
- ✅ 多种评估指标计算

### 2. 反标准化支持

评估过程会自动尝试反标准化：
- 从`checkpoints/training_dataset.pkl`加载标准化器
- 对预测值和真实值执行反标准化
- 在原始数据单位下计算评估指标
- 提供标准化状态的明确标识

### 3. 评估指标

计算以下指标：
- **MAE** (平均绝对误差)
- **RMSE** (均方根误差)  
- **MAPE** (平均绝对百分比误差)

针对每个目标变量：
- CO2浓度 (ppm)
- 室内温度 (°C)
- 相对湿度 (%)
- 占用率 (人数)

### 4. 结果组织

#### 训练会话ID系统
每个训练会话都有唯一ID，格式为：`YYYYMMDD_HHMMSS`

#### 文件命名规范
- JSON结果：`{type}_evaluation_{timestamp}.json`
- 文本报告：`{type}_evaluation_report_{timestamp}.txt`

#### 自动关联
- 所有相关评估结果保存在同一会话目录下
- `training_info.json`自动更新包含评估结果
- 支持历史会话查询

## 使用方法

### 1. 独立运行测试评估

```bash
python scripts/run_test_evaluation.py
```

### 2. 在训练脚本中集成

```python
from evaluation.evaluation_manager import EvaluationManager

# 初始化
manager = EvaluationManager()

# 执行评估
results = manager.evaluate_with_denormalization(
    model=model,
    test_dataset=test_dataset,
    evaluation_type="test"
)

# 保存结果
json_path, report_path = manager.save_evaluation_results(
    evaluation_results=results,
    evaluation_type="test",
    training_session_id="20250719_174742"
)
```

### 3. 查询历史结果

```python
# 获取特定会话的所有结果
session_results = manager.get_session_results("20250719_174742")
```

## Airflow集成建议

### 1. DAG任务结构

```python
# airflow_dags/tft_training_dag.py
training_task = PythonOperator(
    task_id='train_model',
    python_callable=train_tft_model
)

test_evaluation_task = PythonOperator(
    task_id='evaluate_test_set',
    python_callable=run_test_evaluation
)

training_task >> test_evaluation_task
```

### 2. 会话ID传递

通过Airflow XCom传递训练会话ID：

```python
def train_tft_model(**context):
    session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    # 训练代码...
    context['task_instance'].xcom_push(key='session_id', value=session_id)
    return session_id

def run_test_evaluation(**context):
    session_id = context['task_instance'].xcom_pull(key='session_id')
    # 评估代码...
```

### 3. 结果监控

每个DAG运行后，可以：
- 检查`evaluation/results/{session_id}/`目录
- 解析JSON结果文件获取性能指标
- 基于MAPE阈值决定是否部署模型

## 性能阈值建议

| MAPE范围 | 评级 | 建议行动 |
|----------|------|----------|
| < 5% | 优秀 | 立即部署 |
| 5-10% | 良好 | 可以部署，持续监控 |
| 10-20% | 一般 | 需要优化后部署 |
| > 20% | 需改进 | 重新训练或调参 |

## 当前状态

### ✅ 已完成
- 评估管理器核心功能
- 文件组织系统
- 反标准化框架
- 独立测试评估脚本
- 主训练脚本集成

### ⚠️ 需要改进
- 反标准化机制（当前标准化器不支持denormalize方法）
- MAPE值仍然过高，需要检查数据流
- 验证集评估集成

### 📋 后续计划
1. 修复反标准化问题，获得真实性能指标
2. 集成到主训练脚本
3. 完善Airflow DAG集成
4. 添加更多评估指标（如R²等）

## 注意事项

1. **反标准化问题**：当前标准化器可能不支持完整的反标准化，评估指标可能基于标准化值
2. **数据量影响**：测试集样本数较少(9个)，指标可能不够稳定
3. **存储空间**：长期运行会积累大量评估文件，建议定期清理旧结果

## 联系方式

如有问题，请检查：
- `logs/`目录中的详细日志
- `checkpoints/training_info.json`中的评估状态
- 评估报告中的详细指标说明