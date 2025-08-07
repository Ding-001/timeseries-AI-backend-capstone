#!/bin/bash
# 环境安装脚本

echo "=== IAQ LLM 环境安装 ==="

# 检查Python版本
python_version=$(python3 --version 2>&1 | grep -Po '(?<=Python )\d+\.\d+')
echo "Python版本: $python_version"

# 创建虚拟环境
echo "创建虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 升级pip
echo "升级pip..."
pip install --upgrade pip

# 安装依赖
echo "安装依赖包..."
pip install -r ../requirements.txt

# 检查CUDA
echo "检查CUDA环境..."
python -c "import torch; print(f'PyTorch版本: {torch.__version__}'); print(f'CUDA可用: {torch.cuda.is_available()}'); print(f'CUDA版本: {torch.version.cuda if torch.cuda.is_available() else \"N/A\"}')"

# 下载ngrok（如果需要）
if [ ! -f "ngrok" ]; then
    echo "下载ngrok..."
    wget -q https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.tgz
    tar -xzf ngrok-v3-stable-linux-amd64.tgz
    rm ngrok-v3-stable-linux-amd64.tgz
    chmod +x ngrok
    echo "ngrok下载完成"
fi

echo "=== 环境安装完成 ==="
echo "使用以下命令激活环境："
echo "  source venv/bin/activate"