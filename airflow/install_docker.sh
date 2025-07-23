#!/bin/bash

# Docker和Docker Compose安装脚本
# 适用于Ubuntu 20.04系统

set -e

echo "🐳 开始安装Docker和Docker Compose..."

# 更新包索引
echo "📦 更新包索引..."
sudo apt-get update

# 安装必要的包
echo "🔧 安装必要的依赖..."
sudo apt-get install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release

# 添加Docker的官方GPG密钥
echo "🔐 添加Docker GPG密钥..."
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# 设置Docker仓库
echo "📋 设置Docker仓库..."
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 更新包索引
echo "🔄 更新包索引..."
sudo apt-get update

# 安装Docker Engine
echo "🐳 安装Docker Engine..."
sudo apt-get install -y docker-ce docker-ce-cli containerd.io

# 启动Docker服务
echo "🚀 启动Docker服务..."
sudo systemctl start docker
sudo systemctl enable docker

# 添加当前用户到docker组
echo "👤 添加用户到docker组..."
sudo usermod -aG docker $USER

# 安装Docker Compose
echo "🔧 安装Docker Compose..."
sudo curl -L "https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 创建符号链接
sudo ln -sf /usr/local/bin/docker-compose /usr/bin/docker-compose

# 验证安装
echo "✅ 验证安装..."
docker --version
docker-compose --version

# 测试Docker
echo "🧪 测试Docker..."
sudo docker run hello-world

echo ""
echo "🎉 Docker和Docker Compose安装完成！"
echo ""
echo "⚠️  重要提醒:"
echo "   - 需要重新登录或运行 'newgrp docker' 使用户组生效"
echo "   - 或者使用 'sudo docker' 来运行Docker命令"
echo ""
echo "🔍 验证命令:"
echo "   docker --version"
echo "   docker-compose --version"
echo "   docker ps"
echo ""
echo "🚀 下一步:"
echo "   cd /data/capstone-project-25t2-9900-f16a-bread2/airflow"
echo "   ./start.sh"