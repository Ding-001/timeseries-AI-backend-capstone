#!/bin/bash

# TFT预测系统Shadow部署脚本
# 用于在生产环境中进行影子部署和测试

set -euo pipefail

# 配置变量
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DEPLOY_ENV="${DEPLOY_ENV:-shadow}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="/var/log/tft_shadow_deploy_${TIMESTAMP}.log"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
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

# 错误处理
error_exit() {
    log_error "$1"
    exit 1
}

# 检查root权限
check_root() {
    if [[ $EUID -eq 0 ]]; then
        error_exit "请不要以root用户运行此脚本"
    fi
}

# 检查依赖
check_dependencies() {
    log_info "检查系统依赖..."
    
    local deps=("python3" "pip3" "psql" "git" "rsync")
    for dep in "${deps[@]}"; do
        if ! command -v "$dep" &> /dev/null; then
            error_exit "依赖 $dep 未找到，请先安装"
        fi
    done
    
    log_success "依赖检查通过"
}

# 检查环境变量
check_environment() {
    log_info "检查环境变量..."
    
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
            error_exit "环境变量 $var 未设置"
        fi
    done
    
    log_success "环境变量检查通过"
}

# 创建部署目录
setup_deploy_directory() {
    log_info "设置部署目录..."
    
    local deploy_path="${SHADOW_DEPLOY_PATH}/tft_forecast_shadow_${TIMESTAMP}"
    
    # 创建目录
    mkdir -p "$deploy_path"
    mkdir -p "$deploy_path/logs"
    mkdir -p "$deploy_path/backups"
    mkdir -p "$deploy_path/monitoring_data"
    
    # 设置权限
    chmod 755 "$deploy_path"
    
    # 导出部署路径
    export CURRENT_DEPLOY_PATH="$deploy_path"
    
    log_success "部署目录创建: $deploy_path"
}

# 复制项目文件
deploy_code() {
    log_info "部署代码..."
    
    # 复制项目文件（排除不必要的文件）
    rsync -av --exclude='.git' \
              --exclude='__pycache__' \
              --exclude='*.pyc' \
              --exclude='.pytest_cache' \
              --exclude='logs/*' \
              --exclude='monitoring_data/*' \
              --exclude='temp/*' \
              "$PROJECT_ROOT/" "$CURRENT_DEPLOY_PATH/"
    
    # 设置执行权限
    chmod +x "$CURRENT_DEPLOY_PATH/deployment/"*.sh
    find "$CURRENT_DEPLOY_PATH" -name "*.py" -exec chmod 644 {} \;
    
    log_success "代码部署完成"
}

# 创建Python虚拟环境
setup_python_environment() {
    log_info "设置Python环境..."
    
    local venv_path="$CURRENT_DEPLOY_PATH/venv"
    
    # 创建虚拟环境
    python3 -m venv "$venv_path"
    
    # 激活虚拟环境
    source "$venv_path/bin/activate"
    
    # 升级pip
    pip install --upgrade pip
    
    # 安装依赖
    pip install -r "$CURRENT_DEPLOY_PATH/requirements.txt"
    
    # 验证关键包
    python -c "import torch; print(f'PyTorch: {torch.__version__}')" || error_exit "PyTorch安装失败"
    python -c "import pytorch_forecasting; print('PyTorch Forecasting: OK')" || error_exit "PyTorch Forecasting安装失败"
    python -c "import psycopg2; print('PostgreSQL: OK')" || error_exit "psycopg2安装失败"
    
    deactivate
    
    log_success "Python环境配置完成"
}

# 配置Shadow环境
configure_shadow_environment() {
    log_info "配置Shadow环境..."
    
    # 创建环境配置文件
    cat > "$CURRENT_DEPLOY_PATH/.env" << EOF
# Shadow环境配置
TFT_ENV=shadow
DEPLOY_TIMESTAMP=${TIMESTAMP}

# 数据库配置
DB_HOST=${SHADOW_DB_HOST}
DB_PORT=${SHADOW_DB_PORT}
DB_NAME=${SHADOW_DB_NAME}
DB_USER=${SHADOW_DB_USER}
DB_PASSWORD=${SHADOW_DB_PASSWORD}

# 路径配置
MODEL_PATH=${CURRENT_DEPLOY_PATH}/checkpoints/best_model.ckpt
LOG_PATH=${CURRENT_DEPLOY_PATH}/logs

# 监控配置
ENABLE_MONITORING=true
MONITORING_DATA_PATH=${CURRENT_DEPLOY_PATH}/monitoring_data

# 预测配置
PREDICTION_TABLE_SUFFIX=_shadow
ENABLE_DB_WRITE=false  # Shadow模式默认不写入数据库
EOF
    
    # 设置安全权限
    chmod 600 "$CURRENT_DEPLOY_PATH/.env"
    
    # 更新配置文件
    sed -i "s|\"host\": \"localhost\"|\"host\": \"${SHADOW_DB_HOST}\"|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    sed -i "s|\"port\": 5433|\"port\": ${SHADOW_DB_PORT}|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    sed -i "s|\"database\": \"app\"|\"database\": \"${SHADOW_DB_NAME}\"|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    sed -i "s|\"user\": \"postgres\"|\"user\": \"${SHADOW_DB_USER}\"|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    sed -i "s|\"password\": \"changethis\"|\"password\": \"${SHADOW_DB_PASSWORD}\"|g" "$CURRENT_DEPLOY_PATH/config/prediction_pipeline_config.json"
    
    log_success "Shadow环境配置完成"
}

# 验证数据库连接
test_database_connection() {
    log_info "测试数据库连接..."
    
    # 测试连接
    PGPASSWORD="$SHADOW_DB_PASSWORD" psql -h "$SHADOW_DB_HOST" -p "$SHADOW_DB_PORT" -U "$SHADOW_DB_USER" -d "$SHADOW_DB_NAME" -c "SELECT version();" > /dev/null || error_exit "数据库连接失败"
    
    # 检查必要的表
    local tables=("iaq_wide_v2")
    for table in "${tables[@]}"; do
        local count=$(PGPASSWORD="$SHADOW_DB_PASSWORD" psql -h "$SHADOW_DB_HOST" -p "$SHADOW_DB_PORT" -U "$SHADOW_DB_USER" -d "$SHADOW_DB_NAME" -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='$table';")
        if [[ "$count" -eq 0 ]]; then
            error_exit "表 $table 不存在"
        fi
    done
    
    log_success "数据库连接测试通过"
}

# 运行预部署测试
run_predeploy_tests() {
    log_info "运行预部署测试..."
    
    cd "$CURRENT_DEPLOY_PATH"
    source venv/bin/activate
    
    # 测试数据加载
    log_info "测试数据加载..."
    python -c "
from data.data_loader import IAQDataLoader
loader = IAQDataLoader()
info = loader.get_data_info()
print(f'数据记录数: {info[\"total_records\"]}')
assert info['total_records'] > 0, '数据记录为空'
print('数据加载测试通过')
" || error_exit "数据加载测试失败"
    
    # 测试模型加载
    log_info "测试模型加载..."
    python -c "
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
print('模型加载测试通过')
" || error_exit "模型加载测试失败"
    
    # 测试预测功能（不保存到数据库）
    log_info "测试预测功能..."
    python -c "
import os
os.environ['ENABLE_DB_WRITE'] = 'false'
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
data = predictor.prepare_prediction_data()
predictions = predictor.make_predictions(data)
print(f'生成预测记录数: {len(predictions)}')
assert len(predictions) > 0, '预测结果为空'
print('预测功能测试通过')
" || error_exit "预测功能测试失败"
    
    deactivate
    
    log_success "预部署测试通过"
}

# 运行系统监控测试
test_monitoring() {
    log_info "测试监控系统..."
    
    cd "$CURRENT_DEPLOY_PATH"
    source venv/bin/activate
    
    # 测试系统监控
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
print(f'系统健康状态: {health.overall_healthy}')
print('监控系统测试通过')
" || error_exit "监控系统测试失败"
    
    deactivate
    
    log_success "监控系统测试通过"
}

# 生成部署报告
generate_deploy_report() {
    log_info "生成部署报告..."
    
    local report_file="$CURRENT_DEPLOY_PATH/deployment_report_${TIMESTAMP}.md"
    
    cat > "$report_file" << EOF
# TFT Shadow部署报告

## 部署信息
- **部署时间**: $(date)
- **部署环境**: $DEPLOY_ENV
- **部署路径**: $CURRENT_DEPLOY_PATH
- **部署版本**: $(cd "$PROJECT_ROOT" && git rev-parse HEAD 2>/dev/null || echo "N/A")

## 环境配置
- **数据库主机**: $SHADOW_DB_HOST:$SHADOW_DB_PORT
- **数据库名称**: $SHADOW_DB_NAME
- **Python版本**: $(python3 --version)

## 测试结果
- [x] 数据库连接测试
- [x] 数据加载测试  
- [x] 模型加载测试
- [x] 预测功能测试
- [x] 监控系统测试

## 部署文件
\`\`\`
$(find "$CURRENT_DEPLOY_PATH" -type f -name "*.py" | wc -l) Python文件
$(find "$CURRENT_DEPLOY_PATH" -type f -name "*.json" | wc -l) 配置文件
$(du -sh "$CURRENT_DEPLOY_PATH" | cut -f1) 总大小
\`\`\`

## 启动命令
\`\`\`bash
# 激活环境
cd $CURRENT_DEPLOY_PATH
source venv/bin/activate

# 运行预测
python -m prediction.predictor

# 运行监控
python -m monitoring.ops_toolkit report
\`\`\`

## 验证步骤
1. 检查部署目录权限
2. 验证虚拟环境完整性
3. 测试所有核心功能
4. 检查日志输出

## 注意事项
- 当前为Shadow部署，默认不写入生产数据库
- 所有预测结果仅用于测试验证
- 正式切换前需要进行充分的性能测试

部署完成时间: $(date)
EOF
    
    log_success "部署报告生成: $report_file"
}

# 创建管理脚本
create_management_scripts() {
    log_info "创建管理脚本..."
    
    # 启动脚本
    cat > "$CURRENT_DEPLOY_PATH/start_shadow.sh" << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
export $(cat .env | grep -v '^#' | xargs)
echo "启动TFT Shadow环境..."
python -m prediction.predictor
EOF
    
    # 停止脚本
    cat > "$CURRENT_DEPLOY_PATH/stop_shadow.sh" << 'EOF'
#!/bin/bash
echo "停止TFT Shadow环境..."
pkill -f "prediction.predictor" || true
echo "Shadow环境已停止"
EOF
    
    # 测试脚本
    cat > "$CURRENT_DEPLOY_PATH/test_shadow.sh" << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
export $(cat .env | grep -v '^#' | xargs)
echo "运行Shadow环境测试..."

echo "1. 测试系统健康..."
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
print(f'系统健康: {\"正常\" if result[\"overall_healthy\"] else \"异常\"}')
"

echo "2. 运行预测测试..."
python -c "
from prediction.predictor import TFTPredictor
predictor = TFTPredictor()
data = predictor.prepare_prediction_data()
predictions = predictor.make_predictions(data)
print(f'预测记录数: {len(predictions)}')
"

echo "Shadow环境测试完成"
EOF
    
    # 设置执行权限
    chmod +x "$CURRENT_DEPLOY_PATH"/*.sh
    
    log_success "管理脚本创建完成"
}

# 创建回滚脚本
create_rollback_script() {
    log_info "创建回滚脚本..."
    
    cat > "$CURRENT_DEPLOY_PATH/rollback.sh" << EOF
#!/bin/bash
echo "回滚TFT Shadow部署..."

# 停止服务
./stop_shadow.sh

# 清理部署目录
read -p "确认删除Shadow部署目录 $CURRENT_DEPLOY_PATH? (y/N): " -n 1 -r
echo
if [[ \$REPLY =~ ^[Yy]$ ]]; then
    rm -rf "$CURRENT_DEPLOY_PATH"
    echo "Shadow部署已回滚"
else
    echo "回滚取消"
fi
EOF
    
    chmod +x "$CURRENT_DEPLOY_PATH/rollback.sh"
    
    log_success "回滚脚本创建完成"
}

# 主部署流程
main() {
    log_info "开始TFT Shadow部署..."
    log_info "部署环境: $DEPLOY_ENV"
    log_info "时间戳: $TIMESTAMP"
    
    # 执行部署步骤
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
    
    log_success "TFT Shadow部署完成!"
    log_info "部署路径: $CURRENT_DEPLOY_PATH"
    log_info "部署日志: $LOG_FILE"
    
    echo
    echo "下一步操作:"
    echo "1. 查看部署报告: cat $CURRENT_DEPLOY_PATH/deployment_report_${TIMESTAMP}.md"
    echo "2. 启动Shadow环境: $CURRENT_DEPLOY_PATH/start_shadow.sh"
    echo "3. 运行测试: $CURRENT_DEPLOY_PATH/test_shadow.sh"
    echo "4. 如需回滚: $CURRENT_DEPLOY_PATH/rollback.sh"
}

# 脚本入口
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi