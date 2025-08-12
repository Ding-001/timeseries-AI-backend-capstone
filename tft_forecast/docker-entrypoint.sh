#!/bin/bash
# TFT Prediction System Docker Startup Script
# Ensure environment is fully configured and verify all components

echo "Starting TFT prediction system..."

# Verify Python environment
echo "Verifying Python environment..."
python3 -c "
import sys, torch, pandas as pd, numpy as np
print('Python:', sys.version.split()[0])
print('PyTorch:', torch.__version__)
print('Pandas:', pd.__version__)
print('NumPy:', np.__version__)
"

# Verify Lightning components
echo "Verifying Lightning components..."
python3 -c "
try:
    import pytorch_lightning as pl
    import pytorch_forecasting as pf
    from pytorch_forecasting import TemporalFusionTransformer
    print('PyTorch Lightning:', pl.__version__)
    print('PyTorch Forecasting:', pf.__version__)
    print('TFT Model: Available')
except Exception as e:
    print('Lightning component error:', e)
    exit(1)
"

# Verify project components
echo "Verifying project components..."
python3 -c "
try:
    from config.data_config import DATABASE_CONFIG
    from data.data_loader import IAQDataLoader
    print('Database configuration: Loaded')
    print('Data loader: Available')
    print('Database connection:', DATABASE_CONFIG['host'], ':', DATABASE_CONFIG['port'])
except Exception as e:
    print('Project component error:', e)
    exit(1)
"

# Check necessary directories
echo "Checking project directories..."
dirs=("logs" "models" "checkpoints" "real_test_results" "quality_test_results")
for dir in "${dirs[@]}"; do
    if [ -d "$dir" ]; then
        echo "$dir/: Exists"
    else
        echo "$dir/: Not found, creating..."
        mkdir -p "$dir"
    fi
done

# Set permissions
chown -R tftuser:tftuser /app

echo "TFT prediction system environment configuration completed!"
echo "System status: Ready"
echo "Starting service..."

# Execute passed command, if no command then start default service
if [ $# -eq 0 ]; then
    exec python3 start_kafka_consumer.py
else
    exec "$@"
fi