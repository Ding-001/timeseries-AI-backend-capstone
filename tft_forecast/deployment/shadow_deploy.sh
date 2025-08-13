#!/bin/bash

# TFT Prediction System Shadow Deployment Script
# Used for shadow deployment and testing in production environment

set -euo pipefail

# Configuration variables
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DEPLOY_ENV="${DEPLOY_ENV:-shadow}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="/var/log/tft_shadow_deploy_${TIMESTAMP}.log"

# Color definitions
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log_info() {
    log "${BLUE}[INFO]${NC} $1"
}

log_warn() {
    log "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    log "${RED}[ERROR]${NC} $1"
}

log_success() {
    log "${GREEN}[SUCCESS]${NC} $1"
}

# Error handling
error_exit() {
    log_error "$1"
    exit 1
}

# Check root permissions
check_root() {
    if [[ $EUID -eq 0 ]]; then
        error_exit "Please do not run this script as root"
    fi
}

# Check dependencies
check_dependencies() {
    log_info "Checking system dependencies..."
    
    local deps=("python3" "pip3" "psql" "git" "rsync")
    for dep in "${deps[@]}"; do
        if ! command -v "$dep" &> /dev/null; then
            error_exit "Dependency $dep not found, please install first"
        fi
    done
    
    log_success "Dependency check passed"
}

# Check environment variables
check_environment() {
    log_info "Checking environment variables..."
    
    local required_vars=(
        "SHADOW_DB_HOST"
        "SHADOW_DB_PORT" 
        "SHADOW_DB_NAME"
        "SHADOW_DB_USER"
        "SHADOW_DB_PASSWORD"
        "SHADOW_DEPLOY_PATH"
    )
    
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var:-}" ]]; then
            error_exit "Environment variable $var is not set"
        fi
    done
    
    log_success "Environment variable check passed"
}

# Create deployment directory
setup_deploy_directory() {
    log_info "Setting up deployment directory..."
    
    local deploy_path="${SHADOW_DEPLOY_PATH}/tft_forecast_shadow_${TIMESTAMP}"
    
    # Create directories
    mkdir -p "$deploy_path"
    mkdir -p "$deploy_path/logs"
    mkdir -p "$deploy_path/backups"
    mkdir -p "$deploy_path/monitoring_data"
    
    # Set permissions
    chmod 755 "$deploy_path"
    
    # Export deployment path
    export CURRENT_DEPLOY_PATH="$deploy_path"
    
    log_success "Deployment directory created: $deploy_path"
}

# Copy project files
deploy_code() {
    log_info "Deploying code..."
    
    # Copy project files (exclude unnecessary files)
    rsync -av --exclude='.git' \
              --exclude='__pycache__' \
              --exclude='*.pyc' \
              --exclude='.pytest_cache' \
              --exclude='logs/*' \
              --exclude='monitoring_data/*' \
              --exclude='temp/*' \
              "$PROJECT_ROOT/" "$CURRENT_DEPLOY_PATH/"
    
    # Set execute permissions
    chmod +x "$CURRENT_DEPLOY_PATH/deployment/"*.sh
    find "$CURRENT_DEPLOY_PATH" -name "*.py" -exec chmod 644 {} \;
    
    log_success "Code deployment completed"
}

# Create Python virtual environment
setup_python_environment() {
    log_info "Setting up Python environment..."
    
    local venv_path="$CURRENT_DEPLOY_PATH/venv"
    
    # Create virtual environment
    python3 -m venv "$venv_path"
    
    # Activate virtual environment
    source "$venv_path/bin/activate"
    
    # Upgrade pip
    pip install --upgrade pip
    
    # Install dependencies
    pip install -r "$CURRENT_DEPLOY_PATH/requirements.txt"
    
    # Verify key packages
    python -c "import torch; print(f'PyTorch: {torch.__version__}')" || error_exit "PyTorch installation failed"
    python -c "import pytorch_forecasting; print('PyTorch Forecasting: OK')" || error_exit "PyTorch Forecasting installation failed"
    python -c "import psycopg2; print('PostgreSQL: OK')" || error_exit "psycopg2 installation failed"
    
    deactivate
    
    log_success "Python environment setup completed"
}

# Configure shadow environment
configure_shadow_environment() {
    log_info "Configuring shadow environment..."
    
    # Create environment configuration file
    cat > "$CURRENT_DEPLOY_PATH/.env" << EOF
# Shadow environment configuration
TFT_ENV=shadow
DEPLOY_TIMESTAMP=${TIMESTAMP}

# Database configuration
DB_HOST=${SHADOW_DB_HOST}
DB_PORT=${SHADOW_DB_PORT}
DB_NAME=${SHADOW_DB_NAME}
DB_USER=${SHADOW_DB_USER}
DB_PASSWORD=${SHADOW_DB_PASSWORD}

# Path configuration
MODEL_PATH=${CURRENT_DEPLOY_PATH}/checkpoints/best_model.ckpt
LOG_PATH=${CURRENT_DEPLOY_PATH}/logs

# Monitoring configuration
ENABLE_MONITORING=true
MONITORING_DATA_PATH=${CURRENT_DEPLOY_PATH}/monitoring_data

# Prediction configuration
PREDICTION_TABLE_SUFFIX=_shadow
ENABLE_DB_WRITE=false  # In shadow mode, do not write to DB by default
EOF
    
    # Set secure permissions
    chmod 600 "$CURRENT_DEPLOY_PATH/.env"
    
    # Update configuration file
    sed -i "s|\"host\": \"localhost\"|\"host\": \"${SHADOW_DB_HOST}\"|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    sed -i "s|\"port\": 5433|\"port\": ${SHADOW_DB_PORT}|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    sed -i "s|\"database\": \"app\"|\"database\": \"${SHADOW_DB_NAME}\"|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    sed -i "s|\"user\": \"postgres\"|\"user\": \"${SHADOW_DB_USER}\"|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    sed -i "s|\"password\": \"changethis\"|\"password\": \"${SHADOW_DB_PASSWORD}\"|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    
    log_success "Shadow environment configuration completed"
}

# Verify database connection
test_database_connection() {
    log_info "Testing database connection..."
    
    # Test connection
    PGPASSWORD="$SHADOW_DB_PASSWORD" psql -h "$SHADOW_DB_HOST" -p "$SHADOW_DB_PORT" -U "$SHADOW_DB_USER" -d "$SHADOW_DB_NAME" -c "SELECT version();" > /dev/null || error_exit "Database connection failed"
    
    # Check required tables
    local tables=("iaq_wide_v2")
    for table in "${tables[@]}"; do
        local count=$(PGPASSWORD="$SHADOW_DB_PASSWORD" psql -h "$SHADOW_DB_HOST" -p "$SHADOW_DB_PORT" -U "$SHADOW_DB_USER" -d "$SHADOW_DB_NAME" -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='$table';")
        if [[ "$count" -eq 0 ]]; then
            error_exit "Table $table does not exist"
        fi
    done
    
    log_success "Database connection test passed"
}

# Run pre-deployment tests
run_predeploy_tests() {
    log_info "Running pre-deployment tests..."
    
    cd "$CURRENT_DEPLOY_PATH"
    source venv/bin/activate
    
    # Test data loading
    log_info "Testing data loading..."
    python -c "
from data.data_loader import IAQDataLoader
loader = IAQDataLoader()
info = loader.get_data_info()
print(f'Data record count: {info[\"total_records\"]}')
assert info['total_records'] > 0, 'Data records are empty'
print('Data loading test passed')
" || error_exit "Data loading test failed"
    
    # Test model loading
    log_info "Testing model loading..."
    python -c "
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
print('Model loading test passed')
" || error_exit "Model loading test failed"
    
    # Test prediction (without saving to DB)
    log_info "Testing prediction functionality..."
    python -c "
import os
os.environ['ENABLE_DB_WRITE'] = 'false'
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
data = predictor.prepare_prediction_data()
predictions = predictor.make_predictions(data)
print(f'Generated prediction records: {len(predictions)}')
assert len(predictions) > 0, 'Empty prediction results'
print('Prediction test passed')
" || error_exit "Prediction functionality test failed"
    
    deactivate
    
    log_success "Pre-deployment tests passed"
}

# Run system monitoring tests
test_monitoring() {
    log_info "Testing monitoring system..."
    
    cd "$CURRENT_DEPLOY_PATH"
    source venv/bin/activate
    
    # Test system monitoring
    python -c "
from monitoring.system_monitor import SystemMonitor
db_config = {
    'host': '$SHADOW_DB_HOST',
    'port': $SHADOW_DB_PORT,
    'database': '$SHADOW_DB_NAME',
    'user': '$SHADOW_DB_USER',
    'password': '$SHADOW_DB_PASSWORD'
}
monitor = SystemMonitor(db_config)
health = monitor.check_system_health()
print(f'System health status: {health.overall_healthy}')
print('Monitoring system test passed')
" || error_exit "Monitoring system test failed"
    
    deactivate
    
    log_success "Monitoring system test passed"
}

# Generate deployment report
generate_deploy_report() {
    log_info "Generating deployment report..."
    
    local report_file="$CURRENT_DEPLOY_PATH/deployment_report_${TIMESTAMP}.md"
    
    cat > "$report_file" << EOF
# TFT Shadow Deployment Report

## Deployment Information
- **Deployment Time**: $(date)
- **Deployment Environment**: $DEPLOY_ENV
- **Deployment Path**: $CURRENT_DEPLOY_PATH
- **Deployment Version**: $(cd "$PROJECT_ROOT" && git rev-parse HEAD 2>/dev/null || echo "N/A")

## Environment Configuration
- **Database Host**: $SHADOW_DB_HOST:$SHADOW_DB_PORT
- **Database Name**: $SHADOW_DB_NAME
- **Python Version**: $(python3 --version)

## Test Results
- [x] Database Connection Test
- [x] Data Loading Test  
- [x] Model Loading Test
- [x] Prediction Functionality Test
- [x] Monitoring System Test

## Deployment Files
\`\`\`
$(find "$CURRENT_DEPLOY_PATH" -type f -name "*.py" | wc -l) Python files
$(find "$CURRENT_DEPLOY_PATH" -type f -name "*.json" | wc -l) Configuration files
$(du -sh "$CURRENT_DEPLOY_PATH" | cut -f1) Total size
\`\`\`

## Start Command
\`\`\`bash
# Activate environment
cd $CURRENT_DEPLOY_PATH
source venv/bin/activate

# Run prediction
python -m prediction.predictor

# Run monitoring
python -m monitoring.ops_toolkit report
\`\`\`

## Verification Steps
1. Check deployment directory permissions
2. Verify virtual environment integrity
3. Test all core functionalities
4. Check log output

## Notes
- Current deployment is Shadow, defaulting to not writing to production database
- All prediction results are for testing purposes only
- Sufficient performance testing is required before formal switch

Deployment completed at: $(date)
EOF
    
    log_success "Deployment report generated: $report_file"
}

# Create management scripts
create_management_scripts() {
    log_info "Creating management scripts..."
    
    # Start script
    cat > "$CURRENT_DEPLOY_PATH/start_shadow.sh" << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
export $(cat .env | grep -v '^#' | xargs)
echo "Starting TFT Shadow environment..."
python -m prediction.predictor
EOF
    
    # Stop script
    cat > "$CURRENT_DEPLOY_PATH/stop_shadow.sh" << 'EOF'
#!/bin/bash
echo "Stopping TFT Shadow environment..."
pkill -f "prediction.predictor" || true
echo "Shadow environment stopped"
EOF
    
    # Test script
    cat > "$CURRENT_DEPLOY_PATH/test_shadow.sh" << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
export $(cat .env | grep -v '^#' | xargs)
echo "Running Shadow environment tests..."

echo "1. Testing system health..."
python -c "
from monitoring.ops_toolkit import OpsToolkit
db_config = {
    'host': '$SHADOW_DB_HOST',
    'port': $SHADOW_DB_PORT,
    'database': '$SHADOW_DB_NAME', 
    'user': '$SHADOW_DB_USER',
    'password': '$SHADOW_DB_PASSWORD'
}
ops = OpsToolkit(db_config)
result = ops.health_check()
print(f'System health: {\"Normal\" if result[\"overall_healthy\"] else \"Abnormal\"}')
"

echo "2. Running prediction test..."
python -c "
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
data = predictor.prepare_prediction_data()
predictions = predictor.make_predictions(data)
print(f'Prediction record count: {len(predictions)}')
"

echo "Shadow environment tests completed"
EOF
    
    # Set execute permissions
    chmod +x "$CURRENT_DEPLOY_PATH"/*.sh
    
    log_success "Management scripts created"
}

# Create rollback script
create_rollback_script() {
    log_info "Creating rollback script..."
    
    cat > "$CURRENT_DEPLOY_PATH/rollback.sh" << EOF
#!/bin/bash
echo "Rolling back TFT Shadow deployment..."

# Stop services
./stop_shadow.sh

# Clean up deployment directory
read -p "Confirm deletion of Shadow deployment directory $CURRENT_DEPLOY_PATH? (y/N): " -n 1 -r
echo
if [[ \$REPLY =~ ^[Yy]$ ]]; then
    rm -rf "$CURRENT_DEPLOY_PATH"
    echo "Shadow deployment rolled back"
else
    echo "Rollback cancelled"
fi
EOF
    
    chmod +x "$CURRENT_DEPLOY_PATH/rollback.sh"
    
    log_success "Rollback script created"
}

# Main deployment process
main() {
    log_info "Starting TFT Shadow deployment..."
    log_info "Deployment environment: $DEPLOY_ENV"
    log_info "Timestamp: $TIMESTAMP"
    
    # Execute deployment steps
    check_root
    check_dependencies
    check_environment
    setup_deploy_directory
    deploy_code
    setup_python_environment
    configure_shadow_environment
    test_database_connection
    run_predeploy_tests
    test_monitoring
    create_management_scripts
    create_rollback_script
    generate_deploy_report
    
    log_success "TFT Shadow deployment completed!"
    log_info "Deployment path: $CURRENT_DEPLOY_PATH"
    log_info "Deployment log: $LOG_FILE"
    
    echo
    echo "Next steps:"
    echo "1. View deployment report: cat $CURRENT_DEPLOY_PATH/deployment_report_${TIMESTAMP}.md"
    echo "2. Start Shadow environment: $CURRENT_DEPLOY_PATH/start_shadow.sh"
    echo "3. Run tests: $CURRENT_DEPLOY_PATH/test_shadow.sh"
    echo "4. If rollback needed: $CURRENT_DEPLOY_PATH/rollback.sh"
}

# Script entry point
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi