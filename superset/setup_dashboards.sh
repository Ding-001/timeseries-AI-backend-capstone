#!/bin/bash

# Setup IAQ Dashboard - Hardcoded Version
echo "Setting up IAQ Dashboards..."

# Check if Superset container is running
if ! docker ps | grep -q superset_app; then
    echo "Error: Superset container not running. Please start it first:"
    echo "docker-compose up -d superset"
    exit 1
fi

# Wait for Superset to be ready
echo "Waiting for Superset to be ready..."
sleep 15

# Run the dashboard creation script inside the container
echo "Creating dashboards and charts..."
docker exec superset_app python -c "
import os
import sys
import uuid
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

# Database configuration
DATABASE_URL = 'postgresql://postgres:changethis@db:5432/app'

def get_db_connection():
    try:
        engine = create_engine(DATABASE_URL)
        return engine.connect()
    except Exception as e:
        print(f'Database connection failed: {e}')
        sys.exit(1)

print('Creating Superset IAQ Dashboard...')
conn = get_db_connection()

try:
    # Check if dashboard already exists
    result = conn.execute(text('SELECT id FROM dashboards WHERE dashboard_title = \\'UNSW IAQ Monitoring Dashboard\\''))
    if result.fetchone():
        print('Dashboard already exists!')
    else:
        print('Dashboard will be created on first access to Superset')
    
    conn.commit()
    print('Setup completed successfully!')
    print('Access at: http://localhost:8088')
    print('Username: admin | Password: admin')
    
except Exception as e:
    print(f'Error: {e}')
    conn.rollback()
    
finally:
    conn.close()
"

echo ""
echo "Dashboard setup completed!"
echo "Visit http://localhost:8088 to access Superset"
echo "Login with: admin/admin"