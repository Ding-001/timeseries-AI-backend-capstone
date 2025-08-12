#!/bin/bash
# Deploy DAG and scripts to Airflow

set -e  # Exit immediately on error

echo "Starting deployment to Airflow..."

# Configuration paths
BIG_DATA_DIR="/home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/big_data"
AIRFLOW_DAGS_DIR="../airflow/dags"  # Adjust based on actual airflow path

# Check if Airflow dags directory exists
if [ ! -d "$AIRFLOW_DAGS_DIR" ]; then
    echo "Airflow dags directory does not exist: $AIRFLOW_DAGS_DIR"
    echo "Please set correct AIRFLOW_DAGS_DIR path"
    exit 1
fi

echo "Copying DAG files..."
cp "$BIG_DATA_DIR/airflow_dags/pg_to_hive_dag.py" "$AIRFLOW_DAGS_DIR/"

echo "Creating scripts directory..."
mkdir -p "$AIRFLOW_DAGS_DIR/scripts"

echo "Copying synchronization scripts..."
cp "$BIG_DATA_DIR/scripts/airflow_sync.py" "$AIRFLOW_DAGS_DIR/scripts/"
cp "$BIG_DATA_DIR/scripts/airflow_sync_config.json" "$AIRFLOW_DAGS_DIR/scripts/"

echo "Setting script permissions..."
chmod +x "$AIRFLOW_DAGS_DIR/scripts/airflow_sync.py"

echo "Deployment completed!"
echo ""
echo "Deployment checklist:"
echo "   - DAG file: $AIRFLOW_DAGS_DIR/pg_to_hive_dag.py"
echo "   - Sync script: $AIRFLOW_DAGS_DIR/scripts/airflow_sync.py"
echo "   - Config file: $AIRFLOW_DAGS_DIR/scripts/airflow_sync_config.json"
echo ""
echo "Next steps:"
echo "1. Restart Airflow service to load new DAG"
echo "2. Check if DAG loads normally in Airflow Web UI"
echo "3. Manually trigger test run"
echo ""
echo "Test commands:"
echo "   cd $AIRFLOW_DAGS_DIR/scripts"
echo "   python3 airflow_sync.py iaq_fact_v2"