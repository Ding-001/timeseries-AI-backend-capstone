#!/bin/bash

echo "🤖 Setting up English Open Source Model"
echo "=================================="

# 检查Ollama是否已安装
if ! command -v ollama &> /dev/null; then
    echo "📥 Installing Ollama..."
    curl -fsSL https://ollama.ai/install.sh | sh
    
    # 启动Ollama服务
    echo "🚀 Starting Ollama service..."
    ollama serve &
    sleep 5
else
    echo "✅ Ollama already installed"
fi

# 检查服务状态
if curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "✅ Ollama service is running"
else
    echo "🚀 Starting Ollama service..."
    ollama serve &
    sleep 5
fi

echo ""
echo "📋 Recommended models for your use case:"
echo "1. llama3.1:8b (Recommended - Best balance)"
echo "2. mistral:7b (Fast and efficient)"  
echo "3. qwen2.5:7b (Strong analytical capabilities)"
echo ""

read -p "Choose model (1-3) or enter custom model name: " choice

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
    *)
        MODEL="$choice"
        ;;
esac

echo "📥 Downloading model: $MODEL"
echo "This may take several minutes depending on your internet speed..."

ollama pull "$MODEL"

if [ $? -eq 0 ]; then
    echo "✅ Model $MODEL downloaded successfully!"
    
    # 更新配置文件
    echo "⚙️ Updating configuration..."
    
    # 创建环境变量文件
    cat > .env << EOF
MODEL_NAME=$MODEL
OLLAMA_HOST=http://localhost:11434
TEMPERATURE=0.3
MAX_TOKENS=2048
TOP_P=0.9
EOF
    
    echo "✅ Configuration updated!"
    echo ""
    echo "🎯 Ready to use!"
    echo "Model: $MODEL"
    echo "Host: http://localhost:11434"
    echo ""
    echo "🚀 You can now restart your LLM service to use the new model:"
    echo "   python -m app.main"
    
else
    echo "❌ Failed to download model. Please check your internet connection."
fi