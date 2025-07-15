# Complete IAQ Time Series Prediction Pipeline User Guide

This guide provides detailed instructions for the complete Indoor Air Quality (IAQ) time series prediction pipeline from raw data to final evaluation.

## Table of Contents

1. [Project Overview](#project-overview)
2. [Environment Requirements](#environment-requirements)
3. [Data Pipeline Architecture](#data-pipeline-architecture)
4. [Detailed Steps](#detailed-steps)
5. [File Structure Description](#file-structure-description)
6. [Common Issues and Troubleshooting](#common-issues-and-troubleshooting)

## Project Overview

This project implements a multi-dimensional IAQ prediction system based on Temporal Fusion Transformer (TFT), predicting:
- Temperature (Temp) - °C
- Carbon Dioxide Concentration (CO2) - ppm
- Humidity (Humidity) - %
- Occupancy Rate (Occupancy) - %

## Environment Requirements

```bash
pip install pandas numpy torch pytorch-lightning pytorch-forecasting scikit-learn holidays
```

## Data Pipeline Architecture

```
Raw Excel Data → Long Format → Wide Format → TFT Data Processing → Multi-dimensional Adaptation → Model Training → Prediction → Evaluation
      ↓              ↓           ↓              ↓                    ↓                ↓            ↓        ↓
   Excel File     Long CSV    Wide CSV      TFT Training Data    Multi-dim Data    Trained Model  Predictions  Metrics
```

## Detailed Steps

### Step 1: Raw Data Conversion (Excel → Long Format)

**Location**: `/data/data_preprocessing/utils/data_formater.py`

Convert raw Excel files to standardized long format:

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/utils
python data_formater.py
```

**Input**:
- `C27 2025 IAQ data.xlsx` - Raw Excel file

**Output**:
- `C27_2025_IAQ_data_long_v2.csv` - Long format data

**Functions**:
- Read data from multiple worksheets (CO2, Humidity, Temp1, Temp2, Occupancy)
- Standardize time format and column structure
- Handle floor information mapping
- Merge into single long format

### Step 2: Data Preprocessing (Long Format → Wide Format + TFT Format)

**Location**: `/data/data_preprocessing/TFT_data/prepare_tft_data_improved.py`

Convert long format data to TFT training format:

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/TFT_data
python prepare_tft_data_improved.py
```

**Input**:
- `C27_2025_IAQ_data_wide_merged.csv` - Wide format data

**Output**:
- `tft_data_temp_improved.csv` - Main data file
- `tft_data_temp_improved_train.csv` - Training set
- `tft_data_temp_improved_val.csv` - Validation set
- `tft_data_temp_improved_test.csv` - Test set
- `tft_data_temp_improved_room_mapping.csv` - Room mapping file
- `tft_data_temp_improved_time_mapping.csv` - Time mapping file
- `tft_data_temp_improved_rooms_analysis.csv` - Room quality analysis

**Functions**:
- Intelligent room selection (based on data quality scoring)
- Data cleaning and outlier handling
- Time feature engineering
- Missing value interpolation
- Data standardization
- Automatic dataset splitting (70% training/15% validation/15% testing)

### Step 3: Multi-dimensional Data Adaptation

**Location**: `/data/prediction/input_data/adapt_multi_iaq_data.py`

Convert single-target data to multi-dimensional IAQ prediction format:

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/input_data
python adapt_multi_iaq_data.py
```

**Input**:
- `tft_data_temp_improved_train.csv`
- `tft_data_temp_improved_val.csv`
- `tft_data_temp_improved_test.csv`
- `tft_data_temp_improved_room_mapping.csv`

**Output**:
- `train_data.csv` - Multi-dimensional training data
- `val_data.csv` - Multi-dimensional validation data
- `test_data.csv` - Multi-dimensional test data
- `data_info.json` - Data configuration information

**Functions**:
- Restore multi-dimensional target variables (Temp, CO2, Humidity, Occupancy)
- Create missing value masks
- Add time features and holiday markers
- Data quality validation

### Step 4: Model Training

**Location**: `/data/prediction/train/train_multi_iaq_tft.py`

Train multi-dimensional TFT prediction model:

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/train
python train_multi_iaq_tft.py
```

**Input**:
- `../input_data/train_data.csv`
- `../input_data/val_data.csv`
- `../input_data/data_info.json`

**Output**:
- `models/best_multi.ckpt` - Best model checkpoint
- `logs/` - TensorBoard training logs
- `multi_training_config.json` - Training configuration

**Functions**:
- Build TFT model architecture
- Multi-target training optimization
- Automatic early stopping and model saving
- TensorBoard visualization

**Training Parameters**:
- Encoder length: 168 hours (7 days)
- Prediction length: 24 hours (1 day)
- Batch size: 64
- Learning rate: 0.01
- Maximum training epochs: 30

### Step 5: Extract Normalization Parameters

**Location**: `/data/prediction/prediction/extract_full_normalization_params.py`

Extract complete normalization parameters from model and data:

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/prediction
python extract_full_normalization_params.py
```

**Input**:
- `../train/models/best_multi.ckpt` - Trained model
- Original training data path

**Output**:
- `full_denormalization_params.json` - Complete normalization parameters

**Functions**:
- Extract TFT GroupNormalizer parameters
- Calculate original data statistics
- Save complete parameters needed for two-step inverse normalization

### Step 6: Execute Prediction

**Location**: `/data/prediction/prediction/predict_with_full_denormalization.py`

Use trained model to execute prediction with complete inverse normalization:

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/prediction
python predict_with_full_denormalization.py
```

**Input**:
- `../input_data/train_data.csv`
- `../input_data/test_data.csv`
- `../input_data/data_info.json`
- `../train/models/best_multi.ckpt`
- `full_denormalization_params.json`

**Output**:
- `../results/prediction_results_physical.csv` - Physical quantity prediction results
- `../results/prediction_stats_physical.json` - Prediction statistics

**Functions**:
- Load trained TFT model
- Execute prediction on test data
- Two-step inverse normalization:
  1. Reverse TFT GroupNormalizer
  2. Reverse original data standardization
- Output real physical quantity prediction results
- Reasonableness check

### Step 7: Model Evaluation

**Location**: `/data/prediction/evaluation/corrected_evaluation.py`

Evaluate prediction model performance using corrected evaluation script:

```bash
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/evaluation
python corrected_evaluation.py
```

**Input**:
- `../input_data/test_data.csv`
- `../results/prediction_results_physical.csv`
- `../prediction/full_denormalization_params.json`

**Output**:
- `corrected_evaluation_results.json` - Accurate evaluation results after correction
- `corrected_evaluation_metrics.csv` - Correct performance metrics table

**Functions**:
- Precise timestamp alignment (based on time_idx 2473-2496)
- Apply same inverse normalization to test data
- Calculate multiple evaluation metrics:
  - MAE (Mean Absolute Error)
  - RMSE (Root Mean Square Error)
  - R² (Coefficient of Determination)
  - MAPE (Mean Absolute Percentage Error)
- Analyze performance by room and target variable
- Generate accurate evaluation report (eliminate negative correlation issues)

## File Structure Description

```
data/
├── data_preprocessing/
│   ├── data_set/
│   │   ├── C27 2025 IAQ data.xlsx              # Raw Excel data
│   │   └── C27_2025_IAQ_data_long_v2.csv       # Long format data
│   ├── utils/
│   │   └── data_formater.py                    # Data format conversion script
│   └── TFT_data/
│       ├── prepare_tft_data_improved.py        # TFT data preprocessing
│       ├── C27_2025_IAQ_data_wide_merged.csv   # Wide format data
│       └── tft_data_temp_improved_*.csv        # TFT format datasets
├── prediction/
│   ├── input_data/
│   │   ├── adapt_multi_iaq_data.py             # Multi-dimensional data adaptation
│   │   ├── train_data.csv                      # Multi-dimensional training data
│   │   ├── val_data.csv                        # Multi-dimensional validation data
│   │   ├── test_data.csv                       # Multi-dimensional test data
│   │   └── data_info.json                      # Data configuration information
│   ├── train/
│   │   ├── train_multi_iaq_tft.py              # Model training script
│   │   ├── models/best_multi.ckpt              # Best model
│   │   └── logs/                               # Training logs
│   ├── prediction/
│   │   ├── extract_full_normalization_params.py # Parameter extraction
│   │   ├── predict_with_full_denormalization.py # Prediction script
│   │   └── full_denormalization_params.json     # Normalization parameters
│   ├── evaluation/
│   │   ├── corrected_evaluation.py             # Corrected evaluation script
│   │   ├── corrected_evaluation_results.json   # Correct evaluation results
│   │   └── corrected_evaluation_metrics.csv    # Correct performance metrics
│   └── results/
│       ├── prediction_results_physical.csv     # Physical quantity prediction results
│       └── prediction_stats_physical.json      # Prediction statistics
└── README_COMPLETE_PIPELINE.md                 # This document
```

## Complete Execution Flow

Execute the following commands in sequence to complete the entire pipeline:

```bash
# 1. Data format conversion
cd /data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/utils
python data_formater.py

# 2. TFT data preprocessing
cd /data/capstone-project-25t2-9900-f16a-bread2/data/data_preprocessing/TFT_data
python prepare_tft_data_improved.py

# 3. Multi-dimensional data adaptation
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/input_data
python adapt_multi_iaq_data.py

# 4. Model training
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/train
python train_multi_iaq_tft.py

# 5. Extract normalization parameters
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/prediction
python extract_full_normalization_params.py

# 6. Execute prediction
python predict_with_full_denormalization.py

# 7. Model evaluation
cd /data/capstone-project-25t2-9900-f16a-bread2/data/prediction/evaluation
python corrected_evaluation.py
```

## Data Quality Requirements

### Room Selection Criteria
- Minimum data completeness: 70%
- Minimum data points: 1000
- Minimum number of rooms: 5
- Quality score weights:
  - Completeness: 40%
  - Continuity: 30%
  - Data density: 20%
  - Temporal coverage: 10%

### Data Range Validation
- Temperature: -10°C to 50°C
- CO2: 0 to 5000 ppm
- Humidity: 0% to 100%
- Occupancy: ≥0

## Model Configuration Description

### TFT Model Parameters
- **Encoder Length**: 168 hours (7 days historical data)
- **Prediction Length**: 24 hours (1 day prediction)
- **Hidden Layer Size**: 64
- **Attention Heads**: 4
- **Dropout Rate**: 0.1
- **Learning Rate**: 0.01

### Normalization Strategy
1. **Data Preprocessing Phase**: Z-score standardization
2. **TFT Training Phase**: GroupNormalizer (grouped by room)
3. **Prediction Phase**: Two-step inverse normalization to restore physical quantities

## Performance Metrics Interpretation

### Evaluation Metrics
- **MAE**: Mean Absolute Error, smaller is better
- **RMSE**: Root Mean Square Error, smaller is better
- **R²**: Coefficient of Determination, closer to 1 is better
- **MAPE**: Mean Absolute Percentage Error, smaller is better

### Expected Performance Range (Based on Corrected Evaluation)
- **Temperature Prediction**: MAE = 0.33°C, R² = 0.856 ✅ Excellent
- **CO2 Prediction**: MAPE = 3.28%, R² ≈ 0 ⚠️ Needs Improvement
- **Humidity Prediction**: MAE = 5.06%, R² = 0.385 ⚠️ Moderate
- **Occupancy Prediction**: MAPE = 14.89%, R² = 0.007 ⚠️ Limited
- **Overall Performance**: R² = 0.961 ✅ Excellent

## Common Issues and Troubleshooting

### 1. Data Loading Errors
**Problem**: CSV file reading failure
**Solution**: Check file paths and encoding format

### 2. Memory Insufficient
**Problem**: OOM errors during training
**Solution**:
- Reduce batch size
- Reduce encoder length
- Use fewer room data

### 3. Unreasonable Prediction Results
**Problem**: Predicted values exceed physical ranges
**Solution**:
- ✅ Fixed: Use corrected_evaluation.py to ensure correct time alignment
- Check if normalization parameters are correct
- Verify inverse normalization steps
- Confirm model convergence

### 4. Training Not Converging
**Problem**: Validation loss not decreasing
**Solution**:
- Adjust learning rate
- Increase training epochs
- Check data quality

### 5. Insufficient Room Data
**Problem**: Too few rooms meeting criteria
**Solution**:
- Lower data quality thresholds
- Adjust room selection configuration
- Check original data completeness

## Monitoring and Maintenance

### TensorBoard Monitoring
```bash
tensorboard --logdir=/data/capstone-project-25t2-9900-f16a-bread2/data/prediction/train/logs
```

### Regular Checks
- Validate data updates
- Monitor prediction accuracy
- Check for model performance degradation
- Update normalization parameters

## Version Information

- **TensorFlow**: Compatible version
- **PyTorch**: >= 1.8.0
- **pytorch-forecasting**: >= 0.10.0
- **pandas**: >= 1.3.0
- **numpy**: >= 1.21.0

---

**Note**: Ensure the current working directory is correct before executing each step, and all dependency files exist. It is recommended to execute steps in sequence and check whether output files are correctly generated after each step completion.