# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system deps for OpenCV & EasyOCR
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libsm6 libxext6 libxrender-dev && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy semua kode
COPY . .

# Expose port FastAPI
EXPOSE 8000

# Default command: bisa diganti di compose
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]