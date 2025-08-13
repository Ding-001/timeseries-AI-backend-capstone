#!/bin/bash

echo "IAQ Wide Table ETL Manager"
echo "=========================="

# default parameters
MODE="incremental"
BATCH_SIZE=10000
SHOW_STATS=false

# parse command line parameters
while [[ $# -gt 0 ]]; do
    case $1 in
        --mode)
            MODE="$2"
            shift 2
            ;;
        --batch-size)
            BATCH_SIZE="$2"
            shift 2
            ;;
        --stats)
            SHOW_STATS=true
            shift
            ;;
        --full)
            MODE="full"
            shift
            ;;
        --incremental)
            MODE="incremental"
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  --mode [incremental|full]  ETL mode (default: incremental)"
            echo "  --batch-size SIZE          batch size (default: 10000)"
            echo "  --stats                    show wide table statistics"
            echo "  --full                     full sync mode"
            echo "  --incremental              incremental sync mode"
            echo "  -h, --help                 show help information"
            echo ""
            echo "Examples:"
            echo "  $0 --incremental          # incremental sync"
            echo "  $0 --full                 # full sync"
            echo "  $0 --stats                # show statistics"
            exit 0
            ;;
        *)
            echo "Unknown parameter: $1"
            echo "Use -h or --help to view help information"
            exit 1
            ;;
    esac
done

# check Docker service status
echo "Checking Docker service status..."
if ! docker-compose ps | grep -q "backend.*healthy"; then
    echo "Backend service is not running or unhealthy, please start the basic services first:"
    echo "docker-compose up -d db backend"
    exit 1
fi

if ! docker-compose ps | grep -q "db.*healthy"; then
    echo "Database service is not running or unhealthy, please start the database first:"
    echo "docker-compose up -d db"
    exit 1
fi

echo "Docker service status is normal"

# start ETL service (if not running)
if ! docker-compose ps | grep -q "iaq-etl"; then
    echo "Starting ETL service..."
    docker-compose --profile etl up -d iaq-etl
    echo "Waiting for ETL service to start..."
    sleep 5
fi

# build ETL command
ETL_COMMAND="python etl_wide_v2.py"

if [ "$SHOW_STATS" = true ]; then
    ETL_COMMAND="$ETL_COMMAND --stats"
    echo "Getting wide table statistics..."
else
    ETL_COMMAND="$ETL_COMMAND --mode $MODE --batch-size $BATCH_SIZE"
    echo "Starting ETL processing..."
    echo "Mode: $MODE"
    echo "Batch size: $BATCH_SIZE"
fi

# execute ETL command
echo "Executing command: $ETL_COMMAND"
echo "================================"

docker-compose exec iaq-etl $ETL_COMMAND

EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "================================"
    echo "ETL processing completed successfully!"
else
    echo "================================"
    echo "ETL processing failed, exit code: $EXIT_CODE"
fi

echo ""
echo "Other useful commands:"
echo "View ETL logs: docker-compose logs iaq-etl"
echo "Enter ETL container: docker-compose exec iaq-etl bash"
echo "Stop ETL service: docker-compose stop iaq-etl"

exit $EXIT_CODE