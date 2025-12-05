# =============================================================================
# RingAI API Worker Dockerfile
# Production-grade image for 500+ concurrent calls
# =============================================================================

FROM python:3.11-slim-bookworm AS base

# Prevent Python from writing bytecode and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Audio processing
    libsndfile1 \
    ffmpeg \
    # Build tools (for some Python packages)
    gcc \
    g++ \
    # PostgreSQL client
    libpq5 \
    # Networking
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd --gid 1000 ringai && \
    useradd --uid 1000 --gid 1000 --create-home ringai

WORKDIR /app

# =============================================================================
# BUILDER STAGE - Install Python dependencies
# =============================================================================
FROM base AS builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
COPY requirements.txt requirements-scale.txt* ./

# Core requirements
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Scale-specific requirements (PostgreSQL, Redis, Prometheus)
RUN pip install \
    asyncpg>=0.29.0 \
    psycopg2-binary>=2.9.9 \
    redis>=5.0.0 \
    prometheus-client>=0.19.0 \
    httpx>=0.26.0 \
    uvloop>=0.19.0 \
    psutil>=5.9.0

# =============================================================================
# PRODUCTION STAGE
# =============================================================================
FROM base AS production

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --chown=ringai:ringai . /app

# Create directories for Prometheus multiprocess mode
RUN mkdir -p /tmp/prometheus && chown ringai:ringai /tmp/prometheus

# Switch to non-root user
USER ringai

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run with uvicorn and uvloop for maximum performance
CMD ["python", "-m", "uvicorn", "api.server:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "1", \
     "--loop", "uvloop", \
     "--limit-concurrency", "150", \
     "--timeout-keep-alive", "30", \
     "--ws-ping-interval", "20", \
     "--ws-ping-timeout", "20"]
