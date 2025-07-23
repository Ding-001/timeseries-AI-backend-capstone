FROM apache/superset:latest

# 切换到root用户以安装依赖
USER root

# 安装PostgreSQL驱动和其他必要的包
RUN pip install psycopg2-binary flask-cors

# 创建必要的目录
RUN mkdir -p /app/pythonpath

# 切换回superset用户
USER superset

# 设置工作目录
WORKDIR /app

# 复制配置文件
COPY superset_config.py /app/pythonpath/
COPY init_superset.sh /app/

# 给脚本执行权限
USER root
RUN chmod +x /app/init_superset.sh
USER superset

# 暴露端口
EXPOSE 8088

# 启动命令
CMD ["/bin/bash", "-c", "/app/init_superset.sh && superset run -h 0.0.0.0 -p 8088 --with-threads --reload --debugger"]