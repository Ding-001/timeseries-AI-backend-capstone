#!/bin/bash
# 部署启动脚本

echo "=== IAQ LLM API 部署 ==="

# 激活虚拟环境
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# 检查模型
if [ ! -d "../train/iaq_model" ]; then
    echo "警告: 未找到微调模型，将使用基础模型"
    echo "如需使用微调模型，请先运行: ./train.sh"
    echo ""
fi

# 启动API服务器
echo "启动API服务器..."
echo "本地地址: http://localhost:8090"
echo ""

# 在后台启动服务器
cd ../serve
nohup python server.py > api.log 2>&1 &
API_PID=$!
echo "API进程ID: $API_PID"

# 等待服务器启动
echo "等待服务器启动..."
sleep 5

# 测试API
echo "测试API..."
curl -s http://localhost:8090/health | python -m json.tool

# 启动ngrok（如果存在）
if [ -f "../scripts/ngrok" ]; then
    echo ""
    echo "启动ngrok隧道..."
    ../scripts/ngrok http 8090 &
    NGROK_PID=$!
    
    sleep 3
    echo ""
    echo "=== 部署完成 ==="
    echo "本地访问: http://localhost:8090"
    echo "获取公网地址: http://localhost:4040/api/tunnels"
    echo ""
    echo "停止服务:"
    echo "  kill $API_PID   # 停止API"
    echo "  kill $NGROK_PID # 停止ngrok"
else
    echo ""
    echo "=== 部署完成 ==="
    echo "本地访问: http://localhost:8090"
    echo ""
    echo "如需公网访问，请安装ngrok:"
    echo "  cd scripts && ./setup.sh"
    echo "  然后运行: ngrok http 8090"
    echo ""
    echo "停止服务: kill $API_PID"
fi

# 保存PID
echo $API_PID > api.pid
[ ! -z "$NGROK_PID" ] && echo $NGROK_PID > ngrok.pid