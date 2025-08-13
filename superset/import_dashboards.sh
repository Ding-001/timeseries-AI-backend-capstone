#!/bin/bash

# Superset Dashboard import script
# Usage: ./import_dashboards.sh

echo "Importing Superset Dashboard..."

# check if container is running
if ! docker ps | grep -q superset_app; then
    echo "Error: Superset container is not running, please start it first: docker-compose up superset"
    exit 1
fi

# if there is an export file, import it
if [ -f "./data/dashboards.zip" ]; then
    echo "Found Dashboard export file, importing..."
    docker exec superset_app superset import-dashboards -p /app/superset_home/dashboards.zip
    echo "Import completed!"
else
    echo "No Dashboard export file found (./data/dashboards.zip)"
    echo "If this is a new environment, Dashboard needs to be created manually."
fi

echo "Visit http://localhost:8088 to view Superset"
echo "Username: admin, Password: admin"