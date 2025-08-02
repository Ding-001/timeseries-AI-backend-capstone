#!/bin/bash

# 官方推荐的Airflow最简启动方式
# 基于官方文档: https://airflow.apache.org/docs/apache-airflow/stable/howto/docker-compose/index.html

set -e

echo "🚀 使用官方推荐方式启动Airflow standalone..."

# 进入目录
cd "$(dirname "$0")"

# 设置必要目录并修复权限
mkdir -p dags logs plugins
chmod 755 dags logs plugins

# 修复日志目录权限（设置为当前用户）
echo "🔧 修复目录权限..."
chown -R $(id -u):$(id -g) dags logs plugins 2>/dev/null || true

# 停止之前的容器
echo "🧹 清理之前的部署..."
docker stop airflow-standalone 2>/dev/null || true
docker rm airflow-standalone 2>/dev/null || true

# 创建持久化数据卷
echo "📁 创建持久化数据卷..."
docker volume create airflow-data 2>/dev/null || true

# 使用官方推荐的standalone模式，手动设置固定密码
echo "🔧 启动Airflow standalone容器..."
docker run -d \
  --name airflow-standalone \
  -p 8081:8080 \
  -v "$(pwd)/dags:/opt/airflow/dags" \
  -v "$(pwd)/logs:/opt/airflow/logs" \
  -v "$(pwd)/plugins:/opt/airflow/plugins" \
  -v "$(pwd)/../..:/opt/airflow/project_root" \
  -v airflow-data:/opt/airflow \
  -e AIRFLOW_UID=$(id -u) \
  -e AIRFLOW_GID=$(id -g) \
  -e AIRFLOW__CORE__LOAD_EXAMPLES=False \
  -e AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True \
  -e PROJECT_ROOT=/opt/airflow/project_root \
  apache/airflow:2.7.3-python3.10 \
  bash -c "
    # 安装必要的Python包
    echo '📦 安装项目依赖...'
    pip install --quiet pydantic-settings sqlalchemy psycopg2-binary kafka-python requests pandas
    
    # 初始化数据库
    airflow db init
    # 删除已存在的admin用户（如果有）
    airflow users delete --username admin 2>/dev/null || true
    # 创建固定密码的admin用户
    airflow users create \
      --username admin \
      --firstname Admin \
      --lastname User \
      --role Admin \
      --email admin@example.com \
      --password admin
    
    echo '🎯 Airflow准备就绪，启动服务...'
    # 启动webserver和scheduler
    airflow webserver --port 8080 &
    airflow scheduler
  "

echo "⏳ 等待Airflow初始化完成..."
echo "   这需要1-2分钟进行数据库初始化和用户创建..."

# 等待服务就绪
for i in {1..12}; do
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:8081 | grep -q "200"; then
        echo "✅ Airflow已成功启动！"
        break
    elif [ $i -eq 12 ]; then
        echo "⚠️ 启动超时，检查日志..."
        docker logs airflow-standalone --tail=20
        break
    else
        echo "   初始化中... ($i/12)"
        sleep 3
    fi
done

echo ""
echo "🔍 容器状态:"
docker ps | grep airflow-standalone || echo "容器未运行"

echo ""
echo "✅ Airflow官方部署完成！"
echo ""
echo "🌐 访问信息:"
echo "  - Web UI: http://localhost:8081"
echo "  - 用户名: admin"
echo "  - 密码: admin"
echo ""
echo "💾 数据持久化:"
echo "  - 数据库和配置: Docker卷 airflow-data"
echo "  - DAG文件: ./dags/"
echo "  - 日志文件: ./logs/"
echo ""
echo "📝 管理命令:"
echo "  - 查看日志: docker logs airflow-standalone -f"
echo "  - 停止服务: docker stop airflow-standalone"
echo "  - 删除服务: docker rm airflow-standalone"
echo ""
echo "📚 DAG文件位置: ./dags/"
echo "📋 日志文件位置: ./logs/"