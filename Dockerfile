# Lightweight Python image without browser
FROM python:3.11-slim AS base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install only essential system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    curl \
    ca-certificates \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Development stage
FROM base AS development

WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install -r requirements.txt

# Note: Playwright browsers will be installed at runtime or via separate command
# This avoids Docker build issues and reduces image size

# Copy application code
COPY . .

# Set PYTHONPATH
ENV PYTHONPATH=/app

# Expose port
EXPOSE 8000

# Default command (can be overridden in docker-compose)
CMD ["uvicorn", "scraper.api.server:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Production stage
FROM base AS production

WORKDIR /app

# Create non-root user
RUN groupadd -r scraper && useradd -r -g scraper scraper

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Note: Playwright browsers will be installed at runtime or via separate command
# This avoids Docker build issues and reduces image size

# Copy application code
COPY --chown=scraper:scraper . .

# Set PYTHONPATH
ENV PYTHONPATH=/app

# Switch to non-root user
USER scraper

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command
CMD ["uvicorn", "scraper.api.server:app", "--host", "0.0.0.0", "--port", "8000"]