#!/bin/bash

# Airflow本地部署启动脚本
# 作用：一键启动Airflow服务

set -e

echo "🚀 开始部署Airflow..."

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

# 检查.env文件
if [ ! -f ".env" ]; then
    echo "❌ 缺少.env文件，请检查配置"
    exit 1
fi

# 设置必要的环境变量
export AIRFLOW_UID=$(id -u)
export AIRFLOW_PROJ_DIR=$PWD

echo "📋 环境信息:"
echo "  - AIRFLOW_UID: $AIRFLOW_UID"
echo "  - AIRFLOW_PROJ_DIR: $AIRFLOW_PROJ_DIR"

# 创建必要的目录和设置权限
echo "📁 创建必要目录..."
mkdir -p dags logs plugins config scripts
chmod 755 dags logs plugins config scripts

# 初始化Airflow
echo "🔧 初始化Airflow数据库..."
docker-compose up airflow-init

# 启动Airflow服务
echo "🚀 启动Airflow服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 30

# 检查服务状态
echo "🔍 检查服务状态..."
docker-compose ps

# 显示访问信息
echo ""
echo "✅ Airflow部署完成！"
echo ""
echo "🌐 访问信息:"
echo "  - Web UI: http://localhost:8082"
echo "  - 用户名: admin"
echo "  - 密码: admin123"
echo ""
echo "🗄️ 数据库信息:"
echo "  - PostgreSQL: localhost:5432"
echo "  - 用户名: airflow"
echo "  - 密码: airflow"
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

# 检查Web UI是否可访问
echo "🔍 检查Web UI可访问性..."
if curl -s -o /dev/null -w "%{http_code}" http://localhost:8082 | grep -q "200"; then
    echo "✅ Web UI已就绪: http://localhost:8082"
else
    echo "⚠️ Web UI可能还在启动中，请稍后访问: http://localhost:8082"
fi