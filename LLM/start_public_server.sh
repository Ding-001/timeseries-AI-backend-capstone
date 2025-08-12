#!/bin/bash
"""
IAQ LLM Public Network Service Startup Script
Start local API service and Cloudflare tunnel simultaneously
"""

set -e

echo "IAQ LLM Public Network Service Starting"
echo "============================"

# Check cloudflared
if ! command -v cloudflared &> /dev/null; then
    echo "Error: cloudflared command not found"
    echo "Please install first: sudo dpkg -i cloudflared-linux-amd64.deb"
    exit 1
fi

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check port usage
PORT=8090
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "Warning: Port $PORT is already in use"
    echo "Attempting to terminate occupying process..."
    PID=$(lsof -Pi :$PORT -sTCP:LISTEN -t)
    if [ -n "$PID" ]; then
        kill $PID 2>/dev/null || true
        sleep 2
    fi
fi

# Activate conda environment
echo "Activating conda environment: iaq_llm"
eval "$(conda shell.bash hook)"
conda activate iaq_llm

# Enter serve directory
cd serve

echo "Starting LLM API service..."
# Start API service in background
python server.py &
API_PID=$!

# Wait for API to start
echo "Waiting for API service to start..."
sleep 10

# Check if API started successfully
if curl -s http://localhost:8090/health > /dev/null; then
    echo "API service started successfully"
else
    echo "API service failed to start"
    kill $API_PID 2>/dev/null || true
    exit 1
fi

echo ""
echo "Starting Cloudflare tunnel..."
echo "Note: After tunnel starts, public network address will be displayed"
echo "Team members use this address + /v1 as OpenAI base_url"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Start Cloudflare tunnel (run in foreground)
cloudflared tunnel --url http://localhost:8090

# Cleanup: if tunnel stops, also stop API service
echo ""
echo "Stopping API service..."
kill $API_PID 2>/dev/null || true
echo "All services stopped"