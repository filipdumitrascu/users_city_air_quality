FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY microservices/user_profile_service/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy common library
COPY common/ /app/common/

# Copy application code
COPY microservices/user_profile_service/src/ ./src/

# Set Python path
ENV PYTHONPATH=/app:/app/src:/app/common

# Run the consumer
CMD ["python", "src/consumer.py"]
