# IAQ Prediction Service

A comprehensive Indoor Air Quality (IAQ) prediction service that can directly process raw `C27_2025_IAQ_data_wide_merged.csv` format files and output denormalized prediction results. Features dynamic room recognition and complete data processing pipeline.

## File Structure

```
serve/
├── iaq_prediction_service.py           # Main prediction script
├── best_multi.ckpt                     # Trained TFT model weights
├── full_denormalization_params.json    # Denormalization parameters
├── README.md                           # Chinese documentation
└── README_EN.md                        # English documentation
```

## Usage

### Command Line Interface
```bash
# Basic usage
python iaq_prediction_service.py input_file.csv [output_file.csv]

# Use default output filename (auto-generated timestamp)
python iaq_prediction_service.py /path/to/C27_2025_IAQ_data_wide_merged.csv

# Specify output filename
python iaq_prediction_service.py /path/to/C27_2025_IAQ_data_wide_merged.csv predictions.csv
```

### Programmatic API
```python
from iaq_prediction_service import IAQPredictionService

# Create service instance
service = IAQPredictionService()

# Execute prediction
results = service.predict("input_data.csv", "output_predictions.csv")

# View results statistics
print(f"Prediction records: {len(results)}")
print(f"Rooms involved: {results['SpaceIdentifier'].nunique()}")
```

## Input Format

Input CSV file must contain the following columns (identical to original data format):

| Column | Description | Example |
|--------|-------------|---------|
| `BuildingIdentifier` | Building identifier | C27 |
| `SpaceIdentifier` | Room identifier | K-C27-106 |
| `Level` | Floor information | L1 |
| `Timeslot` | Timestamp | 2024-12-31 13:00:00 |
| `CO2` | CO2 concentration (ppm) | 414.0 |
| `Humidity` | Humidity (%) | 79.3 |
| `Occupancy` | Occupancy count/rate | 15.2 |
| `Temp` | Temperature (°C) | 22.8 |

**Note**: Missing values are allowed and will be automatically handled.

## Output Format

Output CSV file uses the exact same format as input:

| Column | Description | Example |
|--------|-------------|---------|
| `BuildingIdentifier` | Building identifier | C27 |
| `SpaceIdentifier` | Room identifier | K-C27-106 |
| `Level` | Floor information | L1 |
| `Timeslot` | Predicted timestamp | 2025-04-14 14:45:00 |
| `CO2` | Predicted CO2 (ppm) | 449.5 |
| `Humidity` | Predicted humidity (%) | 68.3 |
| `Occupancy` | Predicted occupancy | 1.1 |
| `Temp` | Predicted temperature (°C) | 22.7 |

**Output Features**:
- 24-hour predictions for each room (24 records per room)
- Time calculated from the last timestamp in input data
- All values are denormalized to physical quantities

## Core Features

### 1. Intelligent Data Processing
- **Dynamic Room Recognition**: Automatically identifies supported rooms from parameter files
- **Time Feature Engineering**: Auto-generates hour, weekday, holiday features
- **Data Cleaning**: Handles missing values and outliers
- **Standardization**: Uses training-time statistics for normalization

### 2. High-Precision Prediction
- **TFT Model**: Uses Temporal Fusion Transformer for time series forecasting
- **Multi-Target Prediction**: Simultaneously predicts temperature, CO2, humidity, occupancy
- **Room-Specific**: Independent normalization parameters for each room

### 3. Complete Denormalization
- **Two-Step Denormalization**:
  1. Reverse TFT GroupNormalizer normalization
  2. Reverse original data Z-score standardization
- **Physical Units**: Ensures output in real physical units
- **Validity Checks**: Automatic validation of prediction reasonableness

### 4. Robust Design
- **Error Exposure**: Removed excessive exception handling for easier debugging
- **Parameter Validation**: Checks model and parameter file integrity
- **Detailed Logging**: Outputs processing steps and statistics

## Supported Rooms

System dynamically recognizes the following rooms (based on training data):
- **L1 Floor**: K-C27-106, K-C27-107, K-C27-108, K-C27-109, K-C27-110
- **Basement**: K-C27-G02, K-C27-G03, K-C27-G07, K-C27-G18

## Prediction Metric Ranges

| Metric | Normal Range | Unit |
|--------|--------------|------|
| Temperature | 15-30 | °C |
| CO2 Concentration | 300-800 | ppm |
| Humidity | 20-80 | % |
| Occupancy | 0-50 | persons |

## Dependencies

### Python Package Requirements
```bash
pip install torch pytorch-forecasting pandas numpy scikit-learn holidays
```

### System Requirements
- Python 3.7+
- Memory: At least 4GB (for large datasets)
- Storage: At least 1GB available space

## Usage Examples

### Complete Workflow
```bash
# 1. Prepare input data (ensure correct format)
# input: C27_2025_IAQ_data_wide_merged.csv

# 2. Run prediction
python iaq_prediction_service.py C27_2025_IAQ_data_wide_merged.csv predictions.csv

# 3. View results
head predictions.csv
```

### Typical Output Information
```
✓ IAQ prediction service initialized
=== IAQ Prediction Service ===
Processed data shape: (89892, 19)
Time range: 2024-12-31 13:00:00 to 2025-04-14 13:45:00
Number of rooms: 9
Prediction result shape: torch.Size([9, 24, 4])
Denormalization completed!
Physical quantity prediction statistics:
  Temp: mean=23.05, range=[20.27, 25.98] ✓
  CO2: mean=428.14, range=[408.95, 605.33] ✓
  Humidity: mean=73.29, range=[63.10, 107.67] ⚠️
  Occupancy: mean=2.55, range=[0.70, 23.49] ✓

✓ Prediction completed!
Prediction records: 216
Rooms involved: 9
Time range: 2025-04-14 14:45:00 to 2025-04-15 13:45:00
```

## Troubleshooting

### Common Issues

1. **ImportError**: Missing dependencies
   ```bash
   pip install pytorch-forecasting
   ```

2. **Insufficient Room Data**: Each room needs at least 108 time points
   - Check input data time span
   - Verify room ID correctness

3. **Memory Issues**: When processing large datasets
   - Increase system memory
   - Reduce input data size

4. **Abnormal Predictions**: Values outside reasonable ranges
   - Check input data quality
   - Verify time series continuity

### Debug Mode
Code has removed excessive exception handling, error messages will be displayed directly for easier problem identification.

## Technical Architecture

- **Model**: Temporal Fusion Transformer (TFT)
- **Framework**: PyTorch Forecasting
- **Data Processing**: Pandas + NumPy
- **Time Handling**: Python datetime + holidays
- **Prediction Window**: 24 hours
- **Encoder Length**: 84-168 hours

## API Reference

### IAQPredictionService Class

#### Constructor
```python
IAQPredictionService(model_path="best_multi.ckpt", params_path="full_denormalization_params.json")
```

#### Methods
- `predict(input_csv_path, output_csv_path=None)`: Main prediction method
- `preprocess_data(df)`: Data preprocessing
- `create_dataset(processed_df)`: TFT dataset creation
- `load_model_and_predict(prediction_dataset)`: Model loading and prediction
- `denormalize_predictions(pred_values, index_df)`: Two-step denormalization
- `format_results(pred_values, index_df, input_df)`: Result formatting

## Performance Metrics

Based on validation data:
- **Temperature**: RMSE < 1.0°C
- **CO2**: RMSE < 50 ppm
- **Humidity**: RMSE < 10%
- **Occupancy**: RMSE < 5 persons

## Version History

- **v1.2**: Removed hardcoded room mapping, supports dynamic room recognition
- **v1.1**: Fixed denormalization logic, output format matches input
- **v1.0**: Initial version with basic prediction functionality

## License

This software is part of the UNSW capstone project and is intended for academic and research purposes.

## Support

For technical issues or questions, please refer to the troubleshooting section or contact the development team.