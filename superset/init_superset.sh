#!/bin/bash

# Superset initialization script
set -e

echo "Starting to initialize Apache Superset..."

# wait for database connection
echo "Waiting for database connection..."
sleep 15

echo "Starting to initialize Superset database..."
superset db upgrade 2>/dev/null || echo "Database upgrade may have been completed or encountered expected errors, continue..."

# create default user roles and permissions
echo "Initializing user roles and permissions..."
superset init 2>/dev/null || echo "User roles and permissions may already exist, continue..."

# check if admin user exists
echo "Checking admin user..."
if ! superset fab list-users | grep -q "admin" 2>/dev/null; then
  echo "Creating default admin user..."
  superset fab create-admin \
    --username admin \
    --firstname Admin \
    --lastname User \
    --email admin@example.com \
    --password admin 2>/dev/null || echo "Admin user may already exist, continue..."
else
  echo "Admin user already exists, skipping creation..."
fi

echo "Superset initialization completed!"
echo "Access address: http://localhost:8088"
echo "Default username: admin"
echo "Default password: admin"