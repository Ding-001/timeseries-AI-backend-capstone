#!/bin/bash
echo "🚇 启动ngrok隧道..."

# 启动Ollama隧道
ngrok http 11434 --region=ap --subdomain=your-ollama-tunnel &
OLLAMA_PID=$!

# 启动FastAPI隧道  
ngrok http 8000 --region=ap --subdomain=your-api-tunnel &
API_PID=$!

echo "✅ 隧道已启动"
echo "Ollama PID: $OLLAMA_PID"
echo "API PID: $API_PID"

# 等待隧道建立
sleep 5

# 获取公网URL
echo "🌍 获取公网URL..."
curl -s http://localhost:4040/api/tunnels | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    for tunnel in data['tunnels']:
        print(f"{tunnel['name']}: {tunnel['public_url']}")
except:
    print('请访问 http://localhost:4040 查看隧道状态')
"

echo "按Ctrl+C停止隧道"
wait
