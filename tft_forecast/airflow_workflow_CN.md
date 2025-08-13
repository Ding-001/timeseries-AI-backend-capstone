# TFT模型Airflow工作流详解

## 整体联动流程图 chart

```
┌─────────────────────────────────────────────────────────────────┐
│                     每周日凌晨2点触发                              │
└────────────────────────┬────────────────────────────────────────┘
                         ▼
              ┌──────────────────┐
              │   训练DAG启动     │
              │  (3-4小时完成)    │
              └────────┬─────────┘
                       ▼
              ┌──────────────────┐
              │  生成新模型v2     │
              │  部署为Shadow     │
              └────────┬─────────┘
                       ▼
    ┌──────────────────┴──────────────────┐
    │         Airflow Variables           │
    │  current_model: v1 (不变)           │
    │  shadow_model: v2 (新)              │
    │  shadow_start: 2025-01-25 06:00     │
    └──────────────────┬──────────────────┘
                       ▼
           ┌───────────┴───────────┐
           │                       │
           ▼                       ▼
    ┌─────────────┐         ┌─────────────┐
    │  预测DAG    │         │  验证DAG     │
    │ (每小时)     │         │ (每小时)      │
    └──────┬──────┘         └──────┬──────┘
           │                       │
           ▼                       ▼
    使用current_model(v1)    使用shadow_model(v2)
    写入predictions表        收集性能指标
           │                       │
           │                       ▼
           │              ┌────────────────┐
           │              │ 7天后自动决策  │
           │              └────────┬───────┘
           │                       ▼
           │              性能提升>5%？
           │                   ├─是─┐
           │                   │    ▼
           │                   │ 提升v2为current
           │                   │    │
           └───────────────────┴────┘
                               │
                               ▼
                      ┌──────────────────┐
                      │ Variables更新    │
                      │ current: v2      │
                      │ backup: v1       │
                      └──────────────────┘
```

## 详细时间线示例

### Week 1: 初始状态
```
周日 02:00 - 训练开始
周日 05:00 - 训练完成，v2部署为shadow
周日 06:00 - Shadow验证开始
  - 预测DAG: 继续使用v1预测（稳定运行）
  - 验证DAG: 开始用v2预测并收集指标
周一-周六  - 持续验证（每小时）
```

### Week 2: 自动切换
```
周日 02:00 - 新一轮训练开始（生成v3）
周日 05:00 - 验证结果：
  - v2性能提升6% → 自动提升为current
  - v1降级为backup
  - v3成为新的shadow
周日 06:00 - 新状态：
  - 预测DAG: 使用v2（新的current）
  - 验证DAG: 开始验证v3
```

## 关键实现细节

### 1. 模型文件组织
```
/opt/airflow/models/
├── current/          # 软链接指向当前版本
├── backup/           # 软链接指向备份版本
├── shadow/           # 软链接指向测试版本
└── versions/
    ├── v20250118_020000/
    │   ├── model.pth
    │   ├── encoders.pkl
    │   ├── scalers.pkl
    │   └── config.json
    ├── v20250125_020000/
    └── v20250201_020000/
```

### 2. 预测DAG的智能切换
```python
class ModelSelector:
    @staticmethod
    def get_model_for_prediction():
        """智能选择预测模型"""
        current = Variable.get("tft_current_model")
        backup = Variable.get("tft_backup_model", default_var=None)
        
        # 尝试加载当前模型
        try:
            model = load_model(f"versions/{current}/")
            return model, current
        except Exception as e:
            # 自动降级到备份
            if backup:
                logger.warning(f"当前模型加载失败，降级到备份: {e}")
                model = load_model(f"versions/{backup}/")
                send_alert("TFT模型自动降级")
                return model, backup
            else:
                raise Exception("无可用模型")
```

### 3. Shadow验证的决策逻辑
```python
def evaluate_shadow_performance():
    """评估shadow模型是否应该提升"""
    metrics = get_shadow_metrics(days=7)
    current_metrics = get_current_model_metrics()
    
    decision_criteria = {
        'min_days': 7,
        'min_predictions': 1000,
        'improvement_threshold': 0.05,  # 5%
        'max_degradation': 0.02         # 2%
    }
    
    # 决策逻辑
    if metrics['days'] < decision_criteria['min_days']:
        return "CONTINUE_MONITORING"
    
    improvement = (current_metrics['mae'] - metrics['mae']) / current_metrics['mae']
    
    if improvement > decision_criteria['improvement_threshold']:
        return "PROMOTE"
    elif improvement < -decision_criteria['max_degradation']:
        return "REJECT"
    else:
        return "EXTEND_MONITORING"
```

### 4. 无缝切换实现
```python
def promote_shadow_to_current():
    """原子操作切换模型版本"""
    with distributed_lock('model_promotion'):
        # 1. 备份当前配置
        current = Variable.get("tft_current_model")
        shadow = Variable.get("tft_shadow_model")
        
        # 2. 更新软链接（原子操作）
        os.rename("current", "current.old")
        os.symlink(f"versions/{shadow}", "current")
        os.rename("current.old", "backup")
        
        # 3. 更新Variables
        Variable.set("tft_backup_model", current)
        Variable.set("tft_current_model", shadow)
        Variable.delete("tft_shadow_model")
        
        # 4. 记录切换日志
        log_model_promotion(shadow, current)
```

## 监控Dashboard设计

### Grafana面板配置
```yaml
panels:
  - title: "模型版本状态"
    type: stat
    queries:
      - current_model_version
      - shadow_model_version
      - last_training_time
      
  - title: "预测性能趋势"
    type: graph
    queries:
      - mae_by_hour
      - prediction_latency
      - coverage_rate
      
  - title: "Shadow验证进度"
    type: gauge
    queries:
      - validation_days_completed
      - performance_improvement
      - promotion_probability
```

## 故障恢复机制

### 1. 训练失败
- 保持现有模型继续服务
- 发送告警，人工介入
- 下周自动重试

### 2. 预测失败
- 自动降级到备份模型
- 如果都失败，使用历史均值
- 记录详细错误日志

### 3. 验证异常
- 延长验证期
- 收集更多数据
- 人工审核决策

确保系统的高可用性和自动化程度