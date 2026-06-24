# Use official Python runtime as base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file first (for better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy project files
COPY . .

# Create directories for data and logs
RUN mkdir -p /app/data /app/logs

# Create a non-root user to run the bot
RUN adduser --disabled-password --gecos "" botuser && \
    chown -R botuser:botuser /app

# Switch to non-root user
USER botuser

# ❌ REMOVE THIS LINE - Railway doesn't support VOLUME
# VOLUME ["/app/data"]

# Command to run the bot
CMD ["python", "bot.py"]
