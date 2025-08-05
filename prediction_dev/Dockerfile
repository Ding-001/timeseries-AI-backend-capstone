FROM python:3.10

WORKDIR /app

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Copy code and requirements
COPY . .

# Create directories
RUN mkdir -p checkpoints models/production_v1 models/production_v2

# Default command
CMD ["bash"]