#!/bin/bash

# Superset Dashboard 导入脚本
# 使用方法：./import_dashboards.sh

echo "正在导入 Superset Dashboard..."

# 检查容器是否运行
if ! docker ps | grep -q superset_app; then
    echo "错误: Superset 容器未运行，请先启动: docker-compose up superset"
    exit 1
fi

# 如果有导出文件，则导入
if [ -f "./data/dashboards.zip" ]; then
    echo "发现 Dashboard 导出文件，正在导入..."
    docker exec superset_app superset import-dashboards -p /app/superset_home/dashboards.zip
    echo "导入完成！"
else
    echo "未发现 Dashboard 导出文件 (./data/dashboards.zip)"
    echo "如果这是新环境，Dashboard 需要手动创建。"
fi

echo "访问 http://localhost:8088 查看 Superset"
echo "用户名: admin, 密码: admin"