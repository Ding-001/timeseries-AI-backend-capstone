# TFT Evaluation System

## Overview

The TFT evaluation system provides a unified evaluation management framework that supports model evaluation during training and testing phases, including denormalization, file organization, and result tracking functionality.

## File Structure

```
evaluation/
├── evaluation_manager.py          # Core evaluation manager
├── README_EN.md                   # This document
└── results/                       # Evaluation results directory
    └── {training_session_id}/     # Organized by training session
        ├── test_evaluation_{timestamp}.json
        ├── test_evaluation_report_{timestamp}.txt
        ├── validation_evaluation_{timestamp}.json
        └── validation_evaluation_report_{timestamp}.txt
```

## Core Features

### 1. Evaluation Manager (EvaluationManager)

Main features:
- Unified evaluation interface
- Automatic denormalization processing
- Standardized file organization
- Training session tracking
- Multiple evaluation metrics calculation

### 2. Denormalization Support

The evaluation process automatically attempts denormalization:
- Loads normalizer from `checkpoints/training_dataset.pkl`
- Performs denormalization on predicted and true values
- Calculates evaluation metrics in original data units
- Provides clear identification of normalization status

### 3. Evaluation Metrics

Calculates the following metrics:
- **MAE** (Mean Absolute Error)
- **RMSE** (Root Mean Square Error)  
- **MAPE** (Mean Absolute Percentage Error)

For each target variable:
- CO2 concentration (ppm)
- Indoor temperature (°C)
- Relative humidity (%)
- Occupancy (number of people)

### 4. Result Organization

#### Training Session ID System
Each training session has a unique ID in the format: `YYYYMMDD_HHMMSS`

#### File Naming Convention
- JSON results: `{type}_evaluation_{timestamp}.json`
- Text reports: `{type}_evaluation_report_{timestamp}.txt`

#### Automatic Association
- All related evaluation results are saved in the same session directory
- `training_info.json` is automatically updated with evaluation results
- Supports historical session queries

## Usage

### 1. Run Test Evaluation Independently

```bash
python scripts/run_test_evaluation.py
```

### 2. Integrate in Training Scripts

```python
from evaluation.evaluation_manager import EvaluationManager

# Initialize
manager = EvaluationManager()

# Execute evaluation
results = manager.evaluate_with_denormalization(
    model=model,
    test_dataset=test_dataset,
    evaluation_type="test"
)

# Save results
json_path, report_path = manager.save_evaluation_results(
    evaluation_results=results,
    evaluation_type="test",
    training_session_id="20250719_174742"
)
```

### 3. Query Historical Results

```python
# Get all results for a specific session
session_results = manager.get_session_results("20250719_174742")
```

## Airflow Integration Suggestions

### 1. DAG Task Structure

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

### 2. Session ID Passing

Pass training session ID through Airflow XCom:

```python
def train_tft_model(**context):
    session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    # Training code...
    context['task_instance'].xcom_push(key='session_id', value=session_id)
    return session_id

def run_test_evaluation(**context):
    session_id = context['task_instance'].xcom_pull(key='session_id')
    # Evaluation code...
```

### 3. Result Monitoring

After each DAG run, you can:
- Check the `evaluation/results/{session_id}/` directory
- Parse JSON result files to get performance metrics
- Decide whether to deploy the model based on MAPE thresholds

## Performance Threshold Recommendations

| MAPE Range | Rating | Recommended Action |
|------------|--------|-------------------|
| < 5% | Excellent | Deploy immediately |
| 5-10% | Good | Can deploy, continue monitoring |
| 10-20% | Fair | Need optimization before deployment |
| > 20% | Needs Improvement | Retrain or adjust parameters |

## Current Status

### Completed
- Core evaluation manager functionality
- File organization system
- Denormalization framework
- Independent test evaluation script
- Main training script integration

### Needs Improvement
- Denormalization mechanism (current normalizer doesn't support denormalize method)
- MAPE values are still too high, need to check data flow
- Validation set evaluation integration

### Future Plans
1. Fix denormalization issues to obtain real performance metrics
2. Integrate into main training script
3. Complete Airflow DAG integration
4. Add more evaluation metrics (such as R², etc.)

## Notes

1. **Denormalization Issues**: Current normalizer may not support complete denormalization, evaluation metrics may be based on normalized values
2. **Data Volume Impact**: Test set has few samples (9), metrics may not be stable
3. **Storage Space**: Long-term operation will accumulate many evaluation files, recommend regular cleanup of old results

## Troubleshooting

If you encounter issues, check:
- Detailed logs in the `logs/` directory
- Evaluation status in `checkpoints/training_info.json`
- Detailed metric descriptions in evaluation reports 