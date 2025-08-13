FROM apache/superset:3.1.0

# switch to root user to create directories and set permissions
USER root

# install packages required for predictive analysis
RUN pip install prophet

# create necessary directories
RUN mkdir -p /app/pythonpath

# copy configuration files
COPY superset_config.py /app/pythonpath/
COPY init_superset.sh /app/

# give script execution permissions
RUN chmod +x /app/init_superset.sh

# switch back to superset user
USER superset

# set working directory
WORKDIR /app

# expose port
EXPOSE 8088

# set environment variable to disable OpenBLAS multi-threading
ENV OPENBLAS_NUM_THREADS=1

# start command
CMD ["/bin/bash", "-c", "/app/init_superset.sh && superset run -h 0.0.0.0 -p 8088"]