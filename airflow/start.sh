#!/bin/bash

# Airflow自动化部署启动脚本
# 作用：完全自动化启动Airflow服务，无需手动干预

set -e

echo "🚀 开始自动化部署Airflow..."

# 检查Docker是否运行
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker未运行，请先启动Docker"
    exit 1
fi

# 检查Docker Compose是否安装
if ! command -v docker-compose > /dev/null 2>&1; then
    echo "❌ Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 进入airflow目录
cd "$(dirname "$0")"

# 设置必要的环境变量
export AIRFLOW_UID=$(id -u)
export AIRFLOW_PROJ_DIR=$PWD

echo "📋 环境信息:"
echo "  - AIRFLOW_UID: $AIRFLOW_UID"
echo "  - AIRFLOW_PROJ_DIR: $AIRFLOW_PROJ_DIR"

# 清理之前的部署（如果存在）
echo "🧹 清理之前的部署..."
docker-compose down -v 2>/dev/null || true

# 创建必要的目录和设置权限
echo "📁 创建必要目录..."
mkdir -p dags logs plugins config scripts
chmod 755 dags logs plugins config scripts 2>/dev/null || true

# 一步到位：初始化并启动所有服务
echo "🔧 自动化初始化并启动Airflow..."
docker-compose up -d

# 智能等待服务就绪
echo "⏳ 等待服务自动初始化完成..."
for i in {1..20}; do
    # 检查服务状态而不是Web UI响应
    WEBSERVER_STATUS=$(docker-compose ps airflow-webserver | grep -c "Up" || echo "0")
    SCHEDULER_STATUS=$(docker-compose ps airflow-scheduler | grep -c "Up" || echo "0")
    
    if [ "$WEBSERVER_STATUS" -gt 0 ] && [ "$SCHEDULER_STATUS" -gt 0 ]; then
        echo "✅ 核心服务已启动，检查Web UI..."
        # 再检查Web UI
        for j in {1..6}; do
            if curl -s -o /dev/null -w "%{http_code}" http://localhost:8081 | grep -q "200"; then
                echo "✅ Airflow Web UI已就绪！"
                break 2
            else
                echo "   Web UI初始化中... ($j/6)"
                sleep 5
            fi
        done
        break
    elif [ $i -eq 20 ]; then
        echo "⚠️ 服务启动超时，请检查日志..."
        echo "🔍 当前服务状态:"
        docker-compose ps
        echo ""
        echo "📋 可以手动检查日志："
        echo "  docker-compose logs airflow-webserver"
        echo "  docker-compose logs airflow-scheduler"
        break
    else
        echo "   等待服务启动... ($i/20)"
        sleep 6
    fi
done

# 检查服务状态
echo "🔍 最终服务状态:"
docker-compose ps

# 显示访问信息
echo ""
echo "✅ Airflow自动化部署完成！"
echo ""
echo "🌐 访问信息:"
echo "  - Web UI: http://localhost:8081"
echo "  - 用户名: admin"
echo "  - 密码: admin123"
echo ""
echo "📝 常用命令:"
echo "  - 查看日志: docker-compose logs -f [服务名]"
echo "  - 停止服务: docker-compose down"
echo "  - 重启服务: docker-compose restart"
echo "  - 查看状态: docker-compose ps"
echo ""
echo "📚 DAG文件位置: ./dags/"
echo "📋 日志文件位置: ./logs/"
echo ""
echo "🎯 下次启动只需运行: ./start.sh"