FROM python:3.11-slim

WORKDIR /app

# install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# copy sensor simulator code
COPY . .

# install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# set environment variables
ENV PYTHONPATH=/app

# set entrypoint script to be executable
RUN chmod +x docker_entrypoint.py

# run entrypoint script
CMD ["python", "docker_entrypoint.py"]