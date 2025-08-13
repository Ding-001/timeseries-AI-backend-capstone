FROM python:3.10

WORKDIR /app

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better Docker cache
COPY requirements_prediction.txt .

# Install Python dependencies with correct versions
RUN pip install --upgrade pip && \
    pip install torch==1.12.1 -f https://download.pytorch.org/whl/cpu/torch_stable.html && \
    pip install numpy==1.23.5 && \
    pip install pandas==1.4.4 && \
    pip install scipy==1.8.0 && \
    pip install scikit-learn==1.1.3 && \
    pip install pytorch-forecasting==0.10.3 && \
    pip install psycopg2-binary==2.9.7 && \
    pip install python-dotenv pyyaml python-dateutil && \
    pip install sqlalchemy==1.4.48 && \
    pip install matplotlib==3.5.3

# Copy the rest of the application
COPY . .

# Copy room mapping configuration
COPY config/room_mapping.csv /app/config/room_mapping.csv

# Create directories
RUN mkdir -p checkpoints models/production_v1 models/production_v2 logs

# Default command - keep container running
CMD ["tail", "-f", "/dev/null"]