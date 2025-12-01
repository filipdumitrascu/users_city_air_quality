FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY microservices/client_message_handler/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy common library
COPY common/ /app/common/

# Copy application code
COPY microservices/client_message_handler/src/ ./src/

# Set Python path
ENV PYTHONPATH=/app:/app/src:/app/common

# Expose port
EXPOSE 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1

# Run the application
CMD ["python", "-m", "uvicorn", "src.gateway:app", "--host", "0.0.0.0", "--port", "8001"]
