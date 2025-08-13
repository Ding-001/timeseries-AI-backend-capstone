# Detailed Explanation of the TFT Model Airflow Workflow

## Overall Coordination Flowchart

```
┌─────────────────────────────────────────────────────────────────┐
│                     Triggered every Sunday at 2 AM               │
└────────────────────────┬────────────────────────────────────────┘
                         ▼
              ┌──────────────────┐
              │   Training DAG    │
              │ (3-4 hours)       │
              └────────┬─────────┘
                       ▼
              ┌──────────────────┐
              │  Generate v2      │
              │  Deploy as Shadow │
              └────────┬─────────┘
                       ▼
    ┌──────────────────┴──────────────────┐
    │         Airflow Variables           │
    │  current_model: v1 (unchanged)      │
    │  shadow_model: v2 (new)             │
    │  shadow_start: 2025-01-25 06:00     │
    └──────────────────┬──────────────────┘
                       ▼
           ┌───────────┴───────────┐
           │                       │
           ▼                       ▼
    ┌─────────────┐         ┌─────────────┐
    │ Prediction  │         │ Validation  │
    │ DAG (hourly)│         │ DAG (hourly)│
    └──────┬──────┘         └──────┬──────┘
           │                       │
           ▼                       ▼
    Use current_model(v1)    Use shadow_model(v2)
    Write to predictions     Collect performance metrics
           │                       │
           │                       ▼
           │              ┌────────────────┐
           │              │ Auto-decision  │
           │              │ after 7 days   │
           │              └────────┬───────┘
           │                       ▼
           │              Performance > 5%?
           │                   ├─YES─┐
           │                   │     ▼
           │                   │ Promote v2 to current
           │                   │     │
           └───────────────────┴─────┘
                               │
                               ▼
                      ┌──────────────────┐
                      │ Update Variables │
                      │ current: v2      │
                      │ backup: v1       │
                      └──────────────────┘
```

## Example Timeline

### Week 1: Initial State
```
Sun 02:00 - Training starts
Sun 05:00 - Training completes, v2 deployed as shadow
Sun 06:00 - Shadow validation starts
  - Prediction DAG: continues using v1 (stable)
  - Validation DAG: uses v2 for prediction and metric collection
Mon-Sat  - Ongoing hourly validation
```

### Week 2: Auto-Switch
```
Sun 02:00 - New training run starts (v3 generated)
Sun 05:00 - Validation results:
  - v2 shows 6% improvement → promoted to current
  - v1 demoted to backup
  - v3 becomes the new shadow
Sun 06:00 - New state:
  - Prediction DAG: uses v2 (now current)
  - Validation DAG: begins testing v3
```

## Key Implementation Details

### 1. Model File Organization
```
/opt/airflow/models/
├── current/          # Symlink to current version
├── backup/           # Symlink to backup version
├── shadow/           # Symlink to testing version
└── versions/
    ├── v20250118_020000/
    │   ├── model.pth
    │   ├── encoders.pkl
    │   ├── scalers.pkl
    │   └── config.json
    ├── v20250125_020000/
    └── v20250201_020000/
```

### 2. Smart Model Selection in Prediction DAG
```python
class ModelSelector:
    @staticmethod
    def get_model_for_prediction():
        """Selects prediction model intelligently"""
        current = Variable.get("tft_current_model")
        backup = Variable.get("tft_backup_model", default_var=None)

        try:
            model = load_model(f"versions/{current}/")
            return model, current
        except Exception as e:
            if backup:
                logger.warning(f"Current model failed, falling back: {e}")
                model = load_model(f"versions/{backup}/")
                send_alert("TFT model auto-fallback triggered")
                return model, backup
            else:
                raise Exception("No available models")
```

### 3. Shadow Performance Decision Logic
```python
def evaluate_shadow_performance():
    """Decide whether to promote shadow model"""
    metrics = get_shadow_metrics(days=7)
    current_metrics = get_current_model_metrics()

    decision_criteria = {
        'min_days': 7,
        'min_predictions': 1000,
        'improvement_threshold': 0.05,  # 5%
        'max_degradation': 0.02         # 2%
    }

    # Require at least a full week of validation
    if metrics['days'] < decision_criteria['min_days'] or \
       metrics['count'] < decision_criteria['min_predictions']:
        return "CONTINUE_MONITORING"

    improvement = (current_metrics['mae'] - metrics['mae']) / current_metrics['mae']

    if improvement > decision_criteria['improvement_threshold']:
        return "PROMOTE"
    elif improvement < -decision_criteria['max_degradation']:
        return "REJECT"
    else:
        return "EXTEND_MONITORING"
```

### 4. Seamless Model Switching
```python
def promote_shadow_to_current():
    """Atomic model version switch"""
    with distributed_lock('model_promotion'):
        # 1) Snapshot current state
        current = Variable.get("tft_current_model")
        shadow = Variable.get("tft_shadow_model")

        # 2) Atomically flip symlinks
        os.rename("current", "current.old")
        os.symlink(f"versions/{shadow}", "current")
        os.rename("current.old", "backup")

        # 3) Update Airflow Variables
        Variable.set("tft_backup_model", current)
        Variable.set("tft_current_model", shadow)
        Variable.delete("tft_shadow_model")

        # 4) Persist audit log
        log_model_promotion(new_current=shadow, previous=current)
```

## Monitoring Dashboard Design

### Grafana Panel Config
```yaml
panels:
  - title: "Model Version Status"
    type: stat
    queries:
      - current_model_version
      - shadow_model_version
      - last_training_time

  - title: "Prediction Performance Trends"
    type: graph
    queries:
      - mae_by_hour
      - prediction_latency
      - coverage_rate

  - title: "Shadow Validation Progress"
    type: gauge
    queries:
      - validation_days_completed
      - performance_improvement
      - promotion_probability
```

## Failure Recovery Mechanisms

### 1. Training Failure
- Keep current model serving.
- Send alerts for manual intervention.
- Retry automatically next week.

### 2. Prediction Failure
- Auto-fallback to backup model.
- If both fail, use historical mean.
- Record detailed error logs.

### 3. Validation Anomalies
- Extend validation period.
- Gather more data.
- Require manual review.

---

This design ensures **high availability** and **full automation** across the TFT model lifecycle.