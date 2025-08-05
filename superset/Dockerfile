FROM apache/superset:3.1.0

# 切换到root用户以创建目录和设置权限
USER root

# 安装预测分析所需的包
RUN pip install prophet

# 创建必要的目录
RUN mkdir -p /app/pythonpath

# 复制配置文件
COPY superset_config.py /app/pythonpath/
COPY init_superset.sh /app/

# 给脚本执行权限
RUN chmod +x /app/init_superset.sh

# 切换回superset用户
USER superset

# 设置工作目录
WORKDIR /app

# 暴露端口
EXPOSE 8088

# 设置环境变量禁用OpenBLAS多线程
ENV OPENBLAS_NUM_THREADS=1

# 启动命令
CMD ["/bin/bash", "-c", "/app/init_superset.sh && superset run -h 0.0.0.0 -p 8088"]