#!/bin/bash
"""
IAQ LLM One-Click Startup Script
"""

set -e  # Exit immediately on error

echo "IAQ LLM Server One-Click Startup Script"
echo "================================"

# Check current directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Working directory: $SCRIPT_DIR"

# Check conda environment
if ! command -v conda &> /dev/null; then
    echo "Error: conda command not found"
    echo "Please ensure Anaconda/Miniconda is installed and environment variables are configured"
    exit 1
fi

# Activate environment
echo "Activating conda environment: iaq_llm"
eval "$(conda shell.bash hook)"

if ! conda activate iaq_llm; then
    echo "Error: Cannot activate conda environment iaq_llm"
    echo "Please ensure environment is created: conda create -n iaq_llm python=3.10"
    exit 1
fi

echo "Environment activated: $(which python)"

# Check model files
MODEL_PATH="$SCRIPT_DIR/train/iaq_gptneo_model"
if [ ! -d "$MODEL_PATH" ]; then
    echo "Error: Trained model not found"
    echo "Model path: $MODEL_PATH"
    echo "Please run training script first to generate model"
    exit 1
fi

if [ ! -f "$MODEL_PATH/pytorch_model.bin" ]; then
    echo "Error: Model weight file does not exist"
    echo "Please check if training completed successfully"
    exit 1
fi

echo "Model file check passed"

# Check port usage
PORT=8090
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "Warning: Port $PORT is already in use"
    echo "Attempting to terminate occupying process..."
    
    PID=$(lsof -Pi :$PORT -sTCP:LISTEN -t)
    if [ -n "$PID" ]; then
        echo "Terminating process: $PID"
        kill $PID 2>/dev/null || true
        sleep 2
    fi
fi

# Start server
echo "Starting IAQ LLM API server..."
echo "Listen address: http://0.0.0.0:$PORT"
echo "Documentation: http://localhost:$PORT/docs"
echo ""
echo "Press Ctrl+C to stop server"
echo ""

cd "$SCRIPT_DIR/serve"

# Start server
python server.py