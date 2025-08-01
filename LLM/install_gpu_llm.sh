#!/bin/bash

echo "🚀 Installing GPU-Accelerated LLM for Real Analysis"
echo "=================================================="

# 检查GPU
echo "📱 GPU Status:"
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv

# 检查CUDA
echo ""
echo "🔧 CUDA Version:"
nvcc --version 2>/dev/null || echo "CUDA not in PATH, but nvidia-smi shows CUDA 11.4"

echo ""
echo "📥 Installing Ollama..."

# 下载Ollama binary
if [ ! -f "/usr/local/bin/ollama" ]; then
    echo "Downloading Ollama binary..."
    wget -O ollama-linux-amd64 https://github.com/ollama/ollama/releases/latest/download/ollama-linux-amd64
    chmod +x ollama-linux-amd64
    echo "Please run: sudo mv ollama-linux-amd64 /usr/local/bin/ollama"
    echo "Or run locally: ./ollama-linux-amd64 serve"
else
    echo "✅ Ollama already installed"
fi

# 启动Ollama服务 (使用本地二进制如果没有sudo权限)
echo ""
echo "🚀 Starting Ollama service..."

if [ -f "/usr/local/bin/ollama" ]; then
    nohup ollama serve > ollama.log 2>&1 &
    OLLAMA_CMD="ollama"
elif [ -f "./ollama-linux-amd64" ]; then
    nohup ./ollama-linux-amd64 serve > ollama.log 2>&1 &
    OLLAMA_CMD="./ollama-linux-amd64"
else
    echo "❌ Please install Ollama first"
    exit 1
fi

sleep 5

# 验证服务
echo "🔍 Checking Ollama service..."
if curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "✅ Ollama service is running"
else
    echo "❌ Ollama service failed to start"
    echo "Check ollama.log for details"
    exit 1
fi

echo ""
echo "📋 Recommended models for RTX 3060 12GB:"
echo "1. llama3.1:8b    (4.7GB) - Best balance"
echo "2. mistral:7b     (4.1GB) - Fast and efficient"  
echo "3. qwen2.5:7b     (4.4GB) - Great for analysis"
echo "4. phi3:3.8b      (2.3GB) - Smaller, still good"
echo ""

read -p "Choose model (1-4): " choice

case $choice in
    1)
        MODEL="llama3.1:8b"
        ;;
    2)
        MODEL="mistral:7b"
        ;;
    3)
        MODEL="qwen2.5:7b"
        ;;
    4)
        MODEL="phi3:3.8b"
        ;;
    *)
        MODEL="llama3.1:8b"
        echo "Default: llama3.1:8b"
        ;;
esac

echo ""
echo "📥 Downloading $MODEL (this may take several minutes)..."
$OLLAMA_CMD pull $MODEL

if [ $? -eq 0 ]; then
    echo "✅ Model $MODEL downloaded successfully!"
    
    # 测试GPU加速
    echo ""
    echo "🧪 Testing GPU acceleration..."
    echo "Generating test response..."
    
    $OLLAMA_CMD run $MODEL "Hello, can you analyze data?" --verbose
    
    # 检查GPU使用率
    echo ""
    echo "📊 GPU Usage after model load:"
    nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv
    
    # 更新配置
    echo ""
    echo "⚙️ Updating configuration..."
    
    cat > .env << EOF
MODEL_NAME=$MODEL
OLLAMA_HOST=http://localhost:11434
TEMPERATURE=0.3
MAX_TOKENS=2048
TOP_P=0.9
EOF
    
    echo "✅ Configuration updated!"
    echo ""
    echo "🎯 GPU-Accelerated LLM Ready!"
    echo "Model: $MODEL"
    echo "Host: http://localhost:11434"
    echo "GPU: RTX 3060 12GB"
    echo ""
    echo "🚀 Restart your LLM service now:"
    echo "   pkill -f 'python -m app.main'"
    echo "   python -m app.main"
    
else
    echo "❌ Failed to download model"
    exit 1
fi