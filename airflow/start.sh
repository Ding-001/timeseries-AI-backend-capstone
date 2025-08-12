#!/bin/bash

# airflow auto deploy script
set -e

echo "start auto deploy airflow..."

# check if docker is running
if ! docker info > /dev/null 2>&1; then
    echo "docker is not running, please start docker"
    exit 1
fi

# check if docker compose is installed
if ! command -v docker-compose > /dev/null 2>&1; then
    echo "docker compose is not installed, please install docker compose"
    exit 1
fi

# enter airflow directory
cd "$(dirname "$0")"

# set necessary environment variables
export AIRFLOW_UID=$(id -u)
export AIRFLOW_PROJ_DIR=$PWD

echo "environment info:"
echo "  - AIRFLOW_UID: $AIRFLOW_UID"
echo "  - AIRFLOW_PROJ_DIR: $AIRFLOW_PROJ_DIR"

# clean up previous deployment (if exists)
echo "clean up previous deployment..."
docker-compose down -v 2>/dev/null || true

# create necessary directories and set permissions
echo "create necessary directories..."
mkdir -p dags logs plugins config scripts
chmod 755 dags logs plugins config scripts 2>/dev/null || true

# one-click: initialize and start all services
echo "auto initialize and start airflow..."
docker-compose up -d

# smart wait for services to be ready
echo "wait for services to be ready..."
for i in {1..20}; do
    # check service status instead of web ui response
    WEBSERVER_STATUS=$(docker-compose ps airflow-webserver | grep -c "Up" || echo "0")
    SCHEDULER_STATUS=$(docker-compose ps airflow-scheduler | grep -c "Up" || echo "0")
    
    if [ "$WEBSERVER_STATUS" -gt 0 ] && [ "$SCHEDULER_STATUS" -gt 0 ]; then
        echo "core services are running, check web ui..."
        # check web ui again
        for j in {1..6}; do
            if curl -s -o /dev/null -w "%{http_code}" http://localhost:8081 | grep -q "200"; then
                echo "airflow web ui is ready!"
                break 2
            else
                echo "web ui initializing... ($j/6)"
                sleep 5
            fi
        done
        break
    elif [ $i -eq 20 ]; then
        echo "services startup timeout, please check logs..."
        echo "current service status:"
        docker-compose ps
        echo ""
        echo "can manually check logs:"
        echo "docker-compose logs airflow-webserver"
        echo "docker-compose logs airflow-scheduler"
        break
    else
        echo "waiting for services to start... ($i/20)"
        sleep 6
    fi
done

# check service status
echo "final service status:"
docker-compose ps

# display access information
echo ""
echo "airflow auto deploy completed!"
echo ""
echo "access information:"
echo "  - web ui: http://localhost:8081"
echo "  - username: admin"
echo "  - password: admin123"
echo ""
echo "common commands:"
echo "  - check logs: docker-compose logs -f [service name]"
echo "  - stop services: docker-compose down"
echo "  - restart services: docker-compose restart"
echo "  - check status: docker-compose ps"
echo ""
echo "dag files location: ./dags/"
echo "log files location: ./logs/"
echo ""
echo "next start only need to run: ./start.sh"