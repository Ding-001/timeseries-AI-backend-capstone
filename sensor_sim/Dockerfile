FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制传感器模拟器代码
COPY . .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 设置环境变量
ENV PYTHONPATH=/app

# 设置启动脚本可执行
RUN chmod +x docker_entrypoint.py

# 启动脚本
CMD ["python", "docker_entrypoint.py"]