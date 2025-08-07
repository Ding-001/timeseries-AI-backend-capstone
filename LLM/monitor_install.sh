#!/bin/bash
# 动态监控安装进度脚本

cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/LLM

# 激活conda环境并开始安装
echo "激活conda环境 iaq_llm..."
source /home/jeffery/anaconda3/bin/activate iaq_llm

echo "开始安装PyTorch (CUDA 11.3版本)..."
echo "文件大小约1.8GB，请耐心等待..."
echo "=================================="

# 在后台启动安装
nohup pip install torch==1.12.1+cu113 torchvision==0.13.1+cu113 torchaudio==0.12.1 --extra-index-url https://download.pytorch.org/whl/cu113 > pytorch_install.log 2>&1 &
INSTALL_PID=$!

# 动态显示日志
echo "安装进程ID: $INSTALL_PID"
echo "监控日志文件: pytorch_install.log"
echo "=================================="

while kill -0 $INSTALL_PID 2>/dev/null; do
    if [ -f "pytorch_install.log" ]; then
        clear
        echo "PyTorch 安装进度监控"
        echo "进程ID: $INSTALL_PID"
        echo "时间: $(date)"
        echo "=================================="
        tail -20 pytorch_install.log
        echo "=================================="
        echo "安装中... (按Ctrl+C停止监控但不停止安装)"
    fi
    sleep 2
done

echo ""
echo "PyTorch 安装完成!"
echo "查看完整日志: cat pytorch_install.log"