# ============================================================
# EKIS Backend — FastAPI + Uvicorn
#
# NOTE: This image downloads the sentence-transformers model
# (~90MB) on first startup, not at build time, to keep the
# image build fast. The model is cached in the container.
# For production, pre-bake the model using a separate
# model-download step.
# ============================================================

FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy and install requirements
COPY requirements.docker.txt ./requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini .

# Data directories (overridden by Docker volumes)
RUN mkdir -p /data/uploads /data/processed /data/vector_store

# Non-root user
RUN useradd --create-home --shell /bin/bash ekis && \
    chown -R ekis:ekis /app /data
USER ekis

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=5 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
