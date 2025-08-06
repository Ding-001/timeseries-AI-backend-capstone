#!/bin/bash
# TFT Kafka消费者启动脚本

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# 设置工作目录为脚本所在目录
cd "$SCRIPT_DIR"

# 创建日志目录
mkdir -p logs

# 激活虚拟环境（如果存在）
if [ -d "venv_tft" ]; then
    source venv_tft/bin/activate
    echo "✅ 虚拟环境已激活"
else
    echo "⚠️ 未找到虚拟环境，使用系统Python"
fi

# 安装依赖（如果需要）
if [ ! -f ".kafka_deps_installed" ]; then
    echo "📦 安装Kafka依赖..."
    pip install kafka-python==2.0.2
    touch .kafka_deps_installed
fi

# 启动消费者
echo "🚀 启动TFT Kafka消费者..."
echo "📝 日志文件: logs/kafka_consumer.log"
echo "🛑 停止消费者: Ctrl+C 或 kill \$\$"

# 后台运行
nohup python3 start_kafka_consumer.py > logs/kafka_consumer.log 2>&1 &
CONSUMER_PID=$!

echo "✅ TFT Kafka消费者已启动 (PID: $CONSUMER_PID)"
echo "📊 查看日志: tail -f logs/kafka_consumer.log"
echo "🛑 停止消费者: kill $CONSUMER_PID"

# 保存PID到文件
echo $CONSUMER_PID > logs/kafka_consumer.pid