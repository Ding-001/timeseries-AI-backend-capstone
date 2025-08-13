# TFT Model Data Processing Guide

## Overview

This project converts raw IAQ data into TFT (Temporal Fusion Transformer) training format.

## Dataset Summary

- **Time span**: 2024-12-31 to 2025-04-14 (104 days)
- **Granularity**: 1 hour (2497 time points)
- **Rooms**: 8 selected rooms (>77% completeness)
- **Data split**: Training 13,976 / Validation 3,000 / Test 3,000

## Key Files

```
├── prepare_tft_data.py                        # Main preprocessing script
├── tft_model_example.py                       # Training example
├── tft_data_temp_train.csv                    # Training set
├── tft_data_temp_val.csv                      # Validation set
└── tft_data_temp_test.csv                     # Test set
```

## Data Schema

| Column      | Type  | Description          |
| ----------- | ----- | -------------------- |
| entity_id   | int   | Room ID (0-7)        |
| time_idx    | int   | Time index (0-2496)  |
| Temp        | float | Temperature (target) |
| CO2         | float | CO2 concentration    |
| Humidity    | float | Humidity level       |
| Occupancy   | float | Occupancy rate       |
| hour_of_day | int   | Hour (0-23)          |
| day_of_week | int   | Day of week (0-6)    |
| is_weekend  | int   | Weekend flag (0/1)   |

## Quick Start

```bash
# Install dependencies
pip install pytorch-forecasting pytorch-lightning

# Generate TFT data
python prepare_tft_data.py

# Train model
python tft_model_example.py
```

## Model Configuration

```python
max_encoder_length = 168     # 7 days history
max_prediction_length = 24   # 24 hours forecast
hidden_size = 64
attention_head_size = 4
dropout = 0.1
```

## Performance

- Prediction window: 24 hours
- Multi-target: Temperature, CO2, Humidity, Occupancy
- Supports 8 rooms simultaneously

## Troubleshooting

- **Out of memory**: Reduce batch_size
- **Slow training**: Use GPU
- **Poor convergence**: Adjust learning_rate
