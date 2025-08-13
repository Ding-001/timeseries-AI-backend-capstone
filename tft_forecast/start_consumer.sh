#!/bin/bash
# TFT Kafka consumer start script

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Set working directory to script directory
cd "$SCRIPT_DIR"

# Create logs directory
mkdir -p logs

# Activate virtual environment (if exists)
if [ -d "venv_tft" ]; then
    source venv_tft/bin/activate
    echo "OK virtual environment activated"
else
    echo "Warning virtual environment not found, using system Python"
fi

# Install dependencies (if needed)
if [ ! -f ".kafka_deps_installed" ]; then
    echo "Installing Kafka dependencies..."
    pip install kafka-python==2.0.2
    touch .kafka_deps_installed
fi

# Start consumer
echo "Starting TFT Kafka consumer..."
echo "Log file: logs/kafka_consumer.log"
echo "Stop consumer: Ctrl+C or kill \$\$"

# Run in background
nohup python3 start_kafka_consumer.py > logs/kafka_consumer.log 2>&1 &
CONSUMER_PID=$!

echo "OK TFT Kafka consumer started (PID: $CONSUMER_PID)"
echo "View logs: tail -f logs/kafka_consumer.log"
echo "Stop consumer: kill $CONSUMER_PID"

# Save PID to file
echo $CONSUMER_PID > logs/kafka_consumer.pid