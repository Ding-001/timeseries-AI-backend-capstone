#!/bin/bash

# DeepSeek R1 + QLoRA + RAG + Insights 完整系统部署脚本
# 一键安装和配置整个系统

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo -e "${PURPLE}[STEP]${NC} $1"
}

# 检查依赖
check_dependencies() {
    log_step "检查系统依赖..."
    
    # 检查 Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        exit 1
    fi
    
    # 检查 Docker Compose
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        exit 1
    fi
    
    # 检查 Python
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 未安装，请先安装 Python 3.8+"
        exit 1
    fi
    
    # 检查 Git
    if ! command -v git &> /dev/null; then
        log_error "Git 未安装，请先安装 Git"
        exit 1
    fi
    
    log_success "所有依赖检查通过"
}

# 检查硬件资源
check_resources() {
    log_step "检查硬件资源..."
    
    # 检查内存
    total_mem=$(free -g | awk 'NR==2{printf "%.0f", $2}')
    if [ "$total_mem" -lt 16 ]; then
        log_warning "系统内存 ${total_mem}GB 可能不足，推荐 16GB+ 以获得最佳性能"
    else
        log_success "内存充足: ${total_mem}GB"
    fi
    
    # 检查磁盘空间
    available_space=$(df -BG . | tail -1 | awk '{print $4}' | sed 's/G//')
    if [ "$available_space" -lt 20 ]; then
        log_warning "可用磁盘空间 ${available_space}GB 可能不足，推荐 20GB+ 用于模型和数据存储"
    else
        log_success "磁盘空间充足: ${available_space}GB"
    fi
    
    # 检查 GPU（可选）
    if command -v nvidia-smi &> /dev/null; then
        gpu_info=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits | head -1)
        log_success "检测到 GPU: $gpu_info"
        
        # 检查 NVIDIA Docker Runtime
        if docker info 2>/dev/null | grep -q nvidia; then
            log_success "NVIDIA Docker Runtime 已配置"
        else
            log_warning "NVIDIA Docker Runtime 未配置，GPU 加速将不可用"
        fi
    else
        log_warning "未检测到 NVIDIA GPU，将使用 CPU 模式（速度较慢）"
    fi
}

# 创建环境配置
setup_environment() {
    log_step "设置环境配置..."
    
    # 复制环境变量模板
    if [ ! -f .env ]; then
        cp .env.example .env
        log_success "已创建 .env 配置文件"
        
        # 根据硬件调整配置
        if command -v nvidia-smi &> /dev/null; then
            sed -i 's/QUANTIZATION=Q4_K_M/QUANTIZATION=Q5_K_M/' .env
            log_info "检测到 GPU，已调整为 Q5_K_M 量化"
        fi
    else
        log_info ".env 文件已存在，跳过创建"
    fi
    
    # 创建必要目录
    mkdir -p logs models rag/chromadb training/datasets
    log_success "已创建必要目录"
}

# Docker 服务部署
deploy_services() {
    log_step "部署 Docker 服务..."
    
    # 构建镜像
    log_info "构建 Docker 镜像..."
    docker-compose build --parallel
    
    # 启动基础服务
    log_info "启动基础服务 (Ollama + ChromaDB)..."
    docker-compose up -d ollama chromadb
    
    # 等待服务启动
    log_info "等待服务启动..."
    sleep 10
    
    # 检查服务状态
    if docker-compose ps | grep -q "ollama.*Up"; then
        log_success "Ollama 服务启动成功"
    else
        log_error "Ollama 服务启动失败"
        exit 1
    fi
    
    if docker-compose ps | grep -q "chromadb.*Up"; then
        log_success "ChromaDB 服务启动成功"
    else
        log_error "ChromaDB 服务启动失败"
        exit 1
    fi
}

# 下载和配置模型
setup_models() {
    log_step "下载和配置 DeepSeek R1 模型..."
    
    # 检查模型是否已存在
    if docker exec deepseek-ollama ollama list | grep -q "deepseek-r1-distill-qwen-7b"; then
        log_info "DeepSeek R1 模型已存在，跳过下载"
    else
        log_info "下载 DeepSeek R1 模型（可能需要较长时间）..."
        
        # 显示下载进度的方式下载模型
        docker exec deepseek-ollama ollama pull deepseek-r1-distill-qwen-7b
        
        if [ $? -eq 0 ]; then
            log_success "DeepSeek R1 模型下载完成"
        else
            log_error "模型下载失败"
            exit 1
        fi
    fi
}

# 初始化 RAG 知识库
setup_knowledge_base() {
    log_step "初始化 RAG 知识库..."
    
    # 安装 Python 依赖
    log_info "安装 Python 依赖..."
    python3 -m pip install -r requirements.txt
    
    # 运行知识摄入
    log_info "摄入知识库数据..."
    python3 -m rag.tools.knowledge_ingestion
    
    if [ $? -eq 0 ]; then
        log_success "知识库初始化完成"
    else
        log_warning "知识库初始化警告，但可以继续"
    fi
}

# 生成训练数据
generate_training_data() {
    log_step "生成洞察导向训练数据..."
    
    if [ ! -f "training/datasets/insight_training_data.jsonl" ]; then
        log_info "生成训练数据（2000 样本）..."
        python3 training/generate_insight_data.py --samples 2000 --australian-focus
        
        if [ $? -eq 0 ]; then
            log_success "训练数据生成完成"
        else
            log_error "训练数据生成失败"
            exit 1
        fi
    else
        log_info "训练数据已存在，跳过生成"
    fi
}

# 启动主服务
start_main_service() {
    log_step "启动主 API 服务..."
    
    docker-compose up -d deepseek-api
    
    # 等待服务启动
    log_info "等待 API 服务启动..."
    sleep 15
    
    # 健康检查
    max_attempts=10
    attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if curl -f http://localhost:8001/health &> /dev/null; then
            log_success "API 服务启动成功"
            break
        else
            log_info "等待 API 服务启动... (尝试 $attempt/$max_attempts)"
            sleep 5
            ((attempt++))
        fi
    done
    
    if [ $attempt -gt $max_attempts ]; then
        log_error "API 服务启动超时"
        exit 1
    fi
}

# 运行系统测试
run_tests() {
    log_step "运行系统测试..."
    
    # 基础连接测试
    log_info "测试基础连接..."
    if curl -f http://localhost:8001/ &> /dev/null; then
        log_success "✓ 根端点可访问"
    else
        log_error "✗ 根端点测试失败"
    fi
    
    # 健康检查测试
    log_info "测试健康检查..."
    if curl -f http://localhost:8001/health &> /dev/null; then
        log_success "✓ 健康检查通过"
    else
        log_error "✗ 健康检查失败"
    fi
    
    # 模型列表测试
    log_info "测试模型接口..."
    if curl -f http://localhost:8001/models &> /dev/null; then
        log_success "✓ 模型接口正常"
    else
        log_error "✗ 模型接口测试失败"
    fi
    
    # 知识库统计测试
    log_info "测试知识库接口..."
    if curl -f http://localhost:8001/knowledge/stats &> /dev/null; then
        log_success "✓ 知识库接口正常"
    else
        log_warning "⚠ 知识库接口可能未完全就绪"
    fi
    
    log_success "系统测试完成"
}

# 显示部署结果
show_deployment_summary() {
    log_step "部署总结"
    
    echo ""
    echo "🎉 DeepSeek IAQ Insight Analyzer 部署完成！"
    echo ""
    echo "📊 服务地址："
    echo "  • 主 API 服务:     http://localhost:8001"
    echo "  • API 文档:        http://localhost:8001/docs"
    echo "  • 健康检查:        http://localhost:8001/health"
    echo "  • ChromaDB:       http://localhost:8002"
    echo ""
    echo "🔧 管理命令："
    echo "  • 查看服务状态:    docker-compose ps"
    echo "  • 查看日志:        docker-compose logs -f deepseek-api"
    echo "  • 停止服务:        docker-compose down"
    echo "  • 重启服务:        docker-compose restart"
    echo ""
    echo "🧠 开始使用："
    echo "  • 基础洞察分析:    POST http://localhost:8001/api/insights/deep-analysis"
    echo "  • 聊天接口:        POST http://localhost:8001/v1/chat/completions"
    echo "  • 模式发现:        POST http://localhost:8001/api/insights/pattern-discovery"
    echo ""
    echo "📚 QLoRA 微调："
    echo "  • 生成训练数据:    python3 training/generate_insight_data.py"
    echo "  • 开始训练:        docker-compose --profile training run deepseek-training"
    echo ""
    echo "💡 提示："
    echo "  • 首次使用可能需要几分钟预热模型"
    echo "  • 查看 README.md 获取详细使用说明"
    echo "  • 遇到问题请检查日志: docker-compose logs"
    echo ""
}

# 主函数
main() {
    echo ""
    echo "🚀 DeepSeek R1 + QLoRA + RAG + Insights 系统部署"
    echo "=================================================================="
    echo ""
    
    # 检查当前目录
    if [ ! -f "docker-compose.yml" ]; then
        log_error "请在 LLM 项目根目录下运行此脚本"
        exit 1
    fi
    
    # 参数解析
    SKIP_TESTS=false
    SKIP_TRAINING_DATA=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-tests)
                SKIP_TESTS=true
                shift
                ;;
            --skip-training-data)
                SKIP_TRAINING_DATA=true
                shift
                ;;
            --help)
                echo "用法: $0 [选项]"
                echo "选项:"
                echo "  --skip-tests           跳过系统测试"
                echo "  --skip-training-data   跳过训练数据生成"
                echo "  --help                 显示此帮助信息"
                exit 0
                ;;
            *)
                log_error "未知选项: $1"
                exit 1
                ;;
        esac
    done
    
    # 执行部署步骤
    check_dependencies
    check_resources
    setup_environment
    deploy_services
    setup_models
    setup_knowledge_base
    
    if [ "$SKIP_TRAINING_DATA" = false ]; then
        generate_training_data
    fi
    
    start_main_service
    
    if [ "$SKIP_TESTS" = false ]; then
        run_tests
    fi
    
    show_deployment_summary
    
    log_success "🎉 部署完成！系统已就绪。"
}

# 错误处理
trap 'log_error "部署过程中发生错误，请检查日志"; exit 1' ERR

# 运行主函数
main "$@"