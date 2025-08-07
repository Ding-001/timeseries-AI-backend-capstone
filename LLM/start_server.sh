#!/bin/bash
"""
IAQ LLM 一键启动脚本
"""

set -e  # 遇到错误立即退出

echo "🚀 IAQ LLM Server 一键启动脚本"
echo "================================"

# 检查当前目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "📁 工作目录: $SCRIPT_DIR"

# 检查conda环境
if ! command -v conda &> /dev/null; then
    echo "❌ 错误: 找不到conda命令"
    echo "请确保已安装Anaconda/Miniconda并配置环境变量"
    exit 1
fi

# 激活环境
echo "🔧 激活conda环境: iaq_llm"
eval "$(conda shell.bash hook)"

if ! conda activate iaq_llm; then
    echo "❌ 错误: 无法激活conda环境 iaq_llm"
    echo "请确保环境已创建: conda create -n iaq_llm python=3.10"
    exit 1
fi

echo "✅ 环境已激活: $(which python)"

# 检查模型文件
MODEL_PATH="$SCRIPT_DIR/train/iaq_gptneo_model"
if [ ! -d "$MODEL_PATH" ]; then
    echo "❌ 错误: 找不到训练好的模型"
    echo "模型路径: $MODEL_PATH"
    echo "请先运行训练脚本生成模型"
    exit 1
fi

if [ ! -f "$MODEL_PATH/pytorch_model.bin" ]; then
    echo "❌ 错误: 模型权重文件不存在"
    echo "请检查训练是否成功完成"
    exit 1
fi

echo "✅ 模型文件检查通过"

# 检查端口占用
PORT=8090
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  警告: 端口 $PORT 已被占用"
    echo "正在尝试终止占用进程..."
    
    PID=$(lsof -Pi :$PORT -sTCP:LISTEN -t)
    if [ -n "$PID" ]; then
        echo "终止进程: $PID"
        kill $PID 2>/dev/null || true
        sleep 2
    fi
fi

# 启动服务器
echo "🌟 启动IAQ LLM API服务器..."
echo "监听地址: http://0.0.0.0:$PORT"
echo "文档地址: http://localhost:$PORT/docs"
echo ""
echo "按 Ctrl+C 停止服务器"
echo ""

cd "$SCRIPT_DIR/serve"

# 启动服务器
python server.py