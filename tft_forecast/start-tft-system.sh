#!/bin/bash
# TFT Prediction System One-Click Startup Script

echo "TFT Prediction System One-Click Startup Script"
echo "=================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Docker not running, please start Docker service first"
    exit 1
fi

# Display option menu
echo "Please select operation:"
echo "1) Build and start TFT system (first time use)"
echo "2) Start already built TFT system"
echo "3) Run environment test"
echo "4) View system status"
echo "5) Stop system"
echo "6) Clean all containers and images"

read -p "Enter choice [1-6]: " choice

case $choice in
    1)
        echo "Building and starting TFT system..."
        docker-compose build --no-cache
        docker-compose up -d
        echo "System startup completed!"
        echo "Access address: http://localhost:8080"
        ;;
    2)
        echo "Starting TFT system..."
        docker-compose up -d
        echo "System startup completed!"
        ;;
    3)
        echo "Running environment test..."
        docker-compose --profile test up tft-test
        ;;
    4)
        echo "System status:"
        docker-compose ps
        echo ""
        echo "Health check:"
        docker exec tft-forecast python3 -c "
import pytorch_lightning as pl, pytorch_forecasting as pf
from config.data_config import DATABASE_CONFIG
print('Lightning:', pl.__version__, pf.__version__)
print('Database:', DATABASE_CONFIG['host'], ':', DATABASE_CONFIG['port'])
print('System status: Running normally')
" 2>/dev/null || echo "System not running or has issues"
        ;;
    5)
        echo "Stopping TFT system..."
        docker-compose down
        echo "System stopped"
        ;;
    6)
        echo "Cleaning all containers and images..."
        read -p "Confirm cleaning all TFT related containers and images? [y/N]: " confirm
        if [[ $confirm == [yY] ]]; then
            docker-compose down -v --remove-orphans
            docker rmi $(docker images | grep tft-forecast | awk '{print $3}') 2>/dev/null || true
            echo "Cleaning completed"
        else
            echo "Cleaning cancelled"
        fi
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac

echo "Operation completed!"