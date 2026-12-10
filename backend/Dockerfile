# ============================================================
# EKIS Backend — FastAPI + Uvicorn
# ============================================================
# Multi-stage build:
#   Stage 1 (builder): install dependencies into a venv
#   Stage 2 (runtime): copy only the venv and app code
#
# This keeps the final image small by excluding build tools
# (gcc, pip cache, etc.) from the runtime layer.
# ============================================================

# --- Stage 1: Builder ---
FROM python:3.11-slim AS builder

WORKDIR /build

# PyMySQL is pure Python — no native MySQL libraries needed to compile
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (layer caching — only re-runs if requirements.txt changes)
COPY requirements.docker.txt ./requirements.txt

# Create a virtual environment and install all packages into it
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt


# --- Stage 2: Runtime ---
FROM python:3.11-slim AS runtime

WORKDIR /app

# PyMySQL is pure Python — no native MySQL client library needed at runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy the pre-built virtual environment from the builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini .

# Create data directories (will be overridden by Docker volumes in production)
RUN mkdir -p /data/uploads /data/processed /data/vector_store

# Run as a non-root user for security
RUN useradd --create-home --shell /bin/bash ekis
USER ekis

# Expose the FastAPI port
EXPOSE 8000

# Health check — Docker will mark the container unhealthy if this fails
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Start the server
# --host 0.0.0.0: listen on all interfaces inside the container
# --workers 1: single worker is sufficient for development
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
