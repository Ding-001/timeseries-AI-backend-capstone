#!/bin/bash

# Superset Dashboard 导出脚本
# 使用方法：./export_dashboards.sh

echo "正在导出 Superset Dashboard..."

# 检查容器是否运行
if ! docker ps | grep -q superset_app; then
    echo "错误: Superset 容器未运行，请先启动: docker-compose up superset"
    exit 1
fi

# 导出所有 dashboards
echo "导出 Dashboard 配置..."
docker exec superset_app superset export-dashboards -f /app/superset_home/dashboards.zip

# 检查是否成功
if [ -f "./data/dashboards.zip" ]; then
    echo "导出成功！文件保存在: ./data/dashboards.zip"
    echo "现在可以提交到 git，同事可以使用 ./import_dashboards.sh 导入"
else
    echo "导出可能失败，或者没有 Dashboard 需要导出"
fi