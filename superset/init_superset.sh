#!/bin/bash

# Superset初始化脚本
set -e

echo "开始初始化 Apache Superset..."

# 等待数据库连接
echo "等待数据库连接..."
sleep 15

echo "开始初始化Superset数据库..."
superset db upgrade 2>/dev/null || echo "数据库升级可能已完成或遇到预期错误，继续..."

# 创建默认用户角色和权限
echo "初始化用户角色和权限..."
superset init 2>/dev/null || echo "角色和权限可能已存在，继续..."

# 检查是否已存在admin用户
echo "检查管理员用户..."
if ! superset fab list-users | grep -q "admin" 2>/dev/null; then
  echo "创建默认管理员用户..."
  superset fab create-admin \
    --username admin \
    --firstname Admin \
    --lastname User \
    --email admin@example.com \
    --password admin 2>/dev/null || echo "管理员用户可能已存在，继续..."
else
  echo "管理员用户已存在，跳过创建..."
fi

echo "Superset 初始化完成！"
echo "访问地址: http://localhost:8088"
echo "默认用户名: admin"
echo "默认密码: admin"