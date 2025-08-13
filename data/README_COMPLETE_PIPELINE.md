# IAQ Prediction Pipeline Guide

Complete Indoor Air Quality time series prediction pipeline using Temporal Fusion Transformer (TFT).

## Overview

Predicts multi-dimensional IAQ metrics:
- Temperature (°C)
- CO2 concentration (ppm) 
- Humidity (%)
- Occupancy rate (%)

## Requirements

```bash
pip install pandas numpy torch pytorch-lightning pytorch-forecasting scikit-learn holidays
```

## Pipeline Architecture

```
Excel Data → Long Format → Wide Format → TFT Processing → Multi-target → Training → Prediction → Evaluation
```

## Pipeline Steps

### 1. Data Conversion
```bash
cd data/data_preprocessing/utils
python data_formater.py
```
Convert Excel to long format CSV.

### 2. TFT Preprocessing  
```bash
cd data/data_preprocessing/TFT_data
python prepare_tft_data_improved.py
```
Generate TFT training format with room selection and feature engineering.

### 3. Multi-target Adaptation
```bash
cd data/prediction/input_data
python adapt_multi_iaq_data.py
```
Convert to multi-dimensional prediction format.

### 4. Model Training
```bash
cd data/prediction/train
python train_multi_iaq_tft.py
```
Train TFT model with 168h encoder, 24h prediction window.

### 5. Extract Parameters
```bash
cd data/prediction/prediction
python extract_full_normalization_params.py
```
Save normalization parameters for inverse transformation.

### 6. Generate Predictions
```bash
python predict_with_full_denormalization.py
```
Execute predictions with proper denormalization.

### 7. Evaluate Model
```bash
cd data/prediction/evaluation
python corrected_evaluation.py
```
Calculate MAE, RMSE, R², MAPE metrics.

## Key Files

```
data/
├── data_preprocessing/utils/data_formater.py
├── data_preprocessing/TFT_data/prepare_tft_data_improved.py
├── prediction/input_data/adapt_multi_iaq_data.py
├── prediction/train/train_multi_iaq_tft.py
├── prediction/prediction/extract_full_normalization_params.py
├── prediction/prediction/predict_with_full_denormalization.py
└── prediction/evaluation/corrected_evaluation.py
```

## Model Configuration

- Encoder length: 168 hours (7 days)
- Prediction length: 24 hours  
- Hidden size: 64
- Attention heads: 4
- Learning rate: 0.01

## Expected Performance

- Temperature: MAE = 0.33°C, R² = 0.856
- Overall: R² = 0.961
- CO2 and Occupancy predictions have limitations

## Troubleshooting

- **Memory errors**: Reduce batch size or encoder length
- **Training issues**: Adjust learning rate or check data quality
- **Prediction errors**: Verify file paths and normalization parameters