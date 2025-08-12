#!/bin/bash

# airflow official recommended minimal start script
# based on official documentation: https://airflow.apache.org/docs/apache-airflow/stable/howto/docker-compose/index.html

set -e

echo "start airflow standalone..."

# enter directory
cd "$(dirname "$0")"

# set necessary directories and fix permissions
mkdir -p dags logs plugins
chmod 755 dags logs plugins

# fix log directory permissions (set to current user)
echo "fix directory permissions..."
chown -R $(id -u):$(id -g) dags logs plugins 2>/dev/null || true

# stop previous container
echo "clean up previous deployment..."
docker stop airflow-standalone 2>/dev/null || true
docker rm airflow-standalone 2>/dev/null || true

# create persistent data volume
echo "create persistent data volume..."
docker volume create airflow-data 2>/dev/null || true

# use official recommended standalone mode, manually set fixed password
echo "start airflow standalone container..."
docker run -d \
  --name airflow-standalone \
  -p 8081:8080 \
  -v "$(pwd)/dags:/opt/airflow/dags" \
  -v "$(pwd)/logs:/opt/airflow/logs" \
  -v "$(pwd)/plugins:/opt/airflow/plugins" \
  -v "$(pwd)/../..:/opt/airflow/project_root" \
  -v airflow-data:/opt/airflow \
  -e AIRFLOW_UID=$(id -u) \
  -e AIRFLOW_GID=$(id -g) \
  -e AIRFLOW__CORE__LOAD_EXAMPLES=False \
  -e AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True \
  -e PROJECT_ROOT=/opt/airflow/project_root \
  apache/airflow:2.7.3-python3.10 \
  bash -c "
    # install necessary python packages
    echo 'install project dependencies...'
    pip install --quiet pydantic-settings sqlalchemy psycopg2-binary kafka-python requests pandas
    
    # initialize database
    airflow db init
    # delete existing admin user (if exists)
    airflow users delete --username admin 2>/dev/null || true
    # create admin user with fixed password
    airflow users create \
      --username admin \
      --firstname Admin \
      --lastname User \
      --role Admin \
      --email admin@example.com \
      --password admin
    
    echo 'airflow is ready, start services...'
    # start webserver and scheduler
    airflow webserver --port 8080 &
    airflow scheduler
  "

echo "wait for airflow to initialize..."
echo "this may take 1-2 minutes to initialize the database and create user..."

# wait for services to be ready
for i in {1..12}; do
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:8081 | grep -q "200"; then
        echo "airflow is ready!"
        break
    elif [ $i -eq 12 ]; then
        echo "start timeout, check logs..."
        docker logs airflow-standalone --tail=20
        break
    else
        echo "initializing... ($i/12)"
        sleep 3
    fi
done

echo ""
echo "container status:"
docker ps | grep airflow-standalone || echo "container not running"

echo ""
echo "airflow official deployment completed!"
echo ""
echo "access information:"
echo "  - Web UI: http://localhost:8081"
echo "  - username: admin"
echo "  - password: admin"
echo ""
echo "data persistence:"
echo "  - database and config: Docker volume airflow-data"
echo "  - dag files: ./dags/"
echo "  - log files: ./logs/"
echo ""
echo "manage commands:"
echo "  - check logs: docker logs airflow-standalone -f"
echo "  - stop services: docker stop airflow-standalone"
echo "  - delete services: docker rm airflow-standalone"
echo ""
echo "dag files location: ./dags/"
echo "log files location: ./logs/"