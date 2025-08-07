#!/bin/bash
"""
IAQ LLM 公网服务启动脚本
同时启动本地API服务和Cloudflare隧道
"""

set -e

echo "🌍 IAQ LLM 公网服务启动"
echo "============================"

# 检查cloudflared
if ! command -v cloudflared &> /dev/null; then
    echo "❌ 错误: 找不到cloudflared命令"
    echo "请先安装: sudo dpkg -i cloudflared-linux-amd64.deb"
    exit 1
fi

# 获取脚本目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 检查端口占用
PORT=8090
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  警告: 端口 $PORT 已被占用"
    echo "正在尝试终止占用进程..."
    PID=$(lsof -Pi :$PORT -sTCP:LISTEN -t)
    if [ -n "$PID" ]; then
        kill $PID 2>/dev/null || true
        sleep 2
    fi
fi

# 激活conda环境
echo "🔧 激活conda环境: iaq_llm"
eval "$(conda shell.bash hook)"
conda activate iaq_llm

# 进入serve目录
cd serve

echo "🚀 启动LLM API服务..."
# 后台启动API服务
python server.py &
API_PID=$!

# 等待API启动
echo "⏳ 等待API服务启动..."
sleep 10

# 检查API是否成功启动
if curl -s http://localhost:8090/health > /dev/null; then
    echo "✅ API服务启动成功"
else
    echo "❌ API服务启动失败"
    kill $API_PID 2>/dev/null || true
    exit 1
fi

echo ""
echo "🌐 启动Cloudflare隧道..."
echo "注意: 隧道启动后将显示公网地址"
echo "团队成员使用该地址 + /v1 作为OpenAI base_url"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo ""

# 启动Cloudflare隧道（前台运行）
cloudflared tunnel --url http://localhost:8090

# 清理：如果隧道停止，也停止API服务
echo ""
echo "🛑 停止API服务..."
kill $API_PID 2>/dev/null || true
echo "✅ 所有服务已停止"