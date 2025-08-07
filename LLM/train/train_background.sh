#!/bin/bash
# 后台训练脚本，带进度监控

cd /home/jeffery/Documents/project/9900/capstone-project-25t2-9900-f16a-bread2/LLM/train

# 激活环境并后台启动训练
echo "🚀 启动后台训练..."
source /home/jeffery/anaconda3/bin/activate iaq_llm
nohup python train_compatible.py > train_background.log 2>&1 &

# 记录进程ID
TRAIN_PID=$!
echo "📋 训练进程ID: $TRAIN_PID"
echo $TRAIN_PID > train.pid

echo "🔍 可以通过以下方式监控进度:"
echo "   查看日志: tail -f train_background.log"
echo "   查看进程: ps aux | grep $TRAIN_PID"
echo "   停止训练: kill $TRAIN_PID"
echo ""
echo "训练已在后台启动，日志保存到 train_background.log"