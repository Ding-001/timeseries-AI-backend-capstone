#!/bin/bash
# 停止服务脚本

echo "停止IAQ LLM服务..."

# 停止API服务
if [ -f "api.pid" ]; then
    API_PID=$(cat api.pid)
    if ps -p $API_PID > /dev/null; then
        kill $API_PID
        echo "API服务已停止 (PID: $API_PID)"
    fi
    rm api.pid
fi

# 停止ngrok
if [ -f "ngrok.pid" ]; then
    NGROK_PID=$(cat ngrok.pid)
    if ps -p $NGROK_PID > /dev/null; then
        kill $NGROK_PID
        echo "ngrok已停止 (PID: $NGROK_PID)"
    fi
    rm ngrok.pid
fi

# 清理其他可能的进程
pkill -f "python server.py"
pkill -f "ngrok http 8090"

echo "所有服务已停止"