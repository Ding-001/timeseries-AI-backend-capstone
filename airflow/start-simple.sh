#!/bin/bash

# airflow simple start script
# for resource limited environment

set -e

echo "start simple airflow (SQLite + single container)..."

# check if docker is running
if ! docker info > /dev/null 2>&1; then
    echo "docker is not running, please start docker"
    exit 1
fi

# enter airflow directory
cd "$(dirname "$0")"

# set environment variables
export AIRFLOW_UID=$(id -u)
export AIRFLOW_PROJ_DIR=$PWD

echo "environment info:"
echo "  - config: simple single container mode"
echo "  - database: SQLite"
echo "  - executor: SequentialExecutor"
echo "  - AIRFLOW_UID: $AIRFLOW_UID"

# clean up previous deployment
echo "clean up previous deployment..."
docker-compose -f docker-compose-simple.yml down -v 2>/dev/null || true

# create necessary directories
echo "create necessary directories..."
mkdir -p dags logs plugins scripts
chmod 755 dags logs plugins scripts 2>/dev/null || true

# start services
echo "start airflow services..."
docker-compose -f docker-compose-simple.yml up -d

# wait for services to start
echo "wait for services to start..."
echo "this may take 1-2 minutes to initialize the database..."

for i in {1..20}; do
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:8081 | grep -q "200"; then
        echo "airflow is ready!"
        break
    elif [ $i -eq 20 ]; then
        echo "start timeout, check container status..."
        docker-compose -f docker-compose-simple.yml logs --tail=20
        break
    else
        echo "waiting... ($i/20)"
        sleep 15
    fi
done

# display final status
echo ""
echo "final service status:"
docker-compose -f docker-compose-simple.yml ps

echo ""
echo "airflow simple deployment completed!"
echo ""
echo "access information:"
echo "  - Web UI: http://localhost:8081"
echo "  - username: admin"
echo "  - password: admin123"
echo ""
echo "manage commands:"
echo "  - check logs: docker-compose -f docker-compose-simple.yml logs -f"
echo "  - stop services: docker-compose -f docker-compose-simple.yml down"
echo "  - restart services: docker-compose -f docker-compose-simple.yml restart"
echo ""
echo "next start: ./start-simple.sh"