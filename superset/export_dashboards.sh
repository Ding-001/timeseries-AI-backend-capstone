#!/bin/bash

# Superset Dashboard export script
# Usage: ./export_dashboards.sh

echo "Exporting Superset Dashboard..."

# check if container is running
if ! docker ps | grep -q superset_app; then
    echo "Error: Superset container is not running, please start it first: docker-compose up superset"
    exit 1
fi

# export all dashboards
echo "Exporting Dashboard configuration..."
docker exec superset_app superset export-dashboards -f /app/superset_home/dashboards.zip

# check if successful
if [ -f "./data/dashboards.zip" ]; then
    echo "Export successful! File saved in: ./data/dashboards.zip"
    echo "Now you can submit to git, and use ./import_dashboards.sh to import"
else
    echo "Export may have failed, or there are no dashboards to export"
fi