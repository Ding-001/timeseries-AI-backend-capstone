#!/bin/bash

# Airflow极简自动化启动脚本
# 适用于资源受限环境

set -e

echo "🚀 启动轻量级Airflow (SQLite + 单容器)..."

# 检查Docker
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker未运行，请先启动Docker"
    exit 1
fi

# 进入airflow目录
cd "$(dirname "$0")"

# 设置环境变量
export AIRFLOW_UID=$(id -u)
export AIRFLOW_PROJ_DIR=$PWD

echo "📋 环境信息:"
echo "  - 配置: 轻量级单容器模式"
echo "  - 数据库: SQLite"
echo "  - 执行器: SequentialExecutor"
echo "  - AIRFLOW_UID: $AIRFLOW_UID"

# 清理之前的部署
echo "🧹 清理之前的部署..."
docker-compose -f docker-compose-simple.yml down -v 2>/dev/null || true

# 创建必要目录
echo "📁 创建目录..."
mkdir -p dags logs plugins scripts
chmod 755 dags logs plugins scripts 2>/dev/null || true

# 启动服务
echo "🔧 启动Airflow服务..."
docker-compose -f docker-compose-simple.yml up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
echo "   这可能需要1-2分钟进行数据库初始化..."

for i in {1..20}; do
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:8081 | grep -q "200"; then
        echo "✅ Airflow已就绪！"
        break
    elif [ $i -eq 20 ]; then
        echo "⚠️ 启动超时，检查容器状态..."
        docker-compose -f docker-compose-simple.yml logs --tail=20
        break
    else
        echo "   等待中... ($i/20)"
        sleep 15
    fi
done

# 显示最终状态
echo ""
echo "🔍 服务状态:"
docker-compose -f docker-compose-simple.yml ps

echo ""
echo "✅ Airflow轻量级部署完成！"
echo ""
echo "🌐 访问信息:"
echo "  - Web UI: http://localhost:8081"
echo "  - 用户名: admin"
echo "  - 密码: admin123"
echo ""
echo "📝 管理命令:"
echo "  - 查看日志: docker-compose -f docker-compose-simple.yml logs -f"
echo "  - 停止服务: docker-compose -f docker-compose-simple.yml down"
echo "  - 重启服务: docker-compose -f docker-compose-simple.yml restart"
echo ""
echo "🎯 下次启动: ./start-simple.sh"