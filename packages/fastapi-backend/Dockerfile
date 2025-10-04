# Multi-stage Docker build for ChimiaDAO FastAPI Backend
# Optimized for production deployment with UV package manager

# Stage 1: Base image with Python and UV
FROM python:3.12-slim-bullseye AS base

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install UV package manager
RUN pip install uv

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONPATH="/app"

# Stage 2: Dependencies installation
FROM base AS dependencies

# Copy project files for dependency resolution
COPY pyproject.toml uv.lock README.md ./

# Install dependencies into virtual environment
RUN uv sync --frozen --no-dev

# Stage 3: Development stage
FROM dependencies AS development

# Install development dependencies
RUN uv sync --frozen

# Copy application source code
COPY . .

# Create non-root user for security
RUN groupadd -r chimia && useradd -r -g chimia chimia
RUN chown -R chimia:chimia /app
USER chimia

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1

# Development command with hot reload
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Stage 4: Production stage
FROM dependencies AS production

# Copy application source code
COPY . .

# Create non-root user for security
RUN groupadd -r chimia && useradd -r -g chimia chimia
RUN chown -R chimia:chimia /app
USER chimia

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1

# Production command with multiple workers
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

# Default stage is development
FROM development