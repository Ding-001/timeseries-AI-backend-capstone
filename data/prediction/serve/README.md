# IAQ Prediction Service

Indoor Air Quality prediction service using TFT model. Processes raw IAQ data and outputs 24-hour predictions.

## Quick Start

```bash
# Install dependencies
pip install torch pytorch-forecasting pandas numpy scikit-learn holidays

# Run prediction
python iaq_prediction_service.py input_file.csv [output_file.csv]
```

## Python API

```python
from iaq_prediction_service import IAQPredictionService

service = IAQPredictionService()
results = service.predict("input_data.csv", "output_predictions.csv")
```

## Data Format

**Required Input Columns**:
- `BuildingIdentifier`, `SpaceIdentifier`, `Level`, `Timeslot`
- `CO2`, `Humidity`, `Occupancy`, `Temp`

**Output**: Same format as input with 24-hour predictions for each room.

## Features

- Multi-target prediction: Temperature, CO2, Humidity, Occupancy
- Dynamic room recognition from training data
- Automatic data preprocessing and normalization
- 24-hour prediction window

## Supported Rooms

- **L1 Floor**: K-C27-106, K-C27-107, K-C27-108, K-C27-109, K-C27-110
- **Basement**: K-C27-G02, K-C27-G03, K-C27-G07, K-C27-G18

## Expected Ranges

| Metric | Range | Unit |
|--------|-------|------|
| Temperature | 15-30 | °C |
| CO2 | 300-800 | ppm |
| Humidity | 20-80 | % |
| Occupancy | 0-50 | persons |

## Requirements

- Python 3.7+
- Memory: 4GB+ for large datasets

## Troubleshooting

- **ImportError**: `pip install pytorch-forecasting`
- **Memory issues**: Reduce input data size
- **Room data insufficient**: Each room needs 108+ time points