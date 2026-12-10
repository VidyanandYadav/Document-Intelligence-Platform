# ============================================================
# EKIS Frontend — Streamlit
# ============================================================

FROM python:3.11-slim

WORKDIR /app

# Install only what Streamlit needs at runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Install Streamlit and requests (the only frontend dependencies)
RUN pip install --no-cache-dir streamlit==1.68.0 requests==2.34.2

# Copy frontend source
COPY app.py .
COPY pages/ ./pages/
COPY utils/ ./utils/

# Streamlit configuration
RUN mkdir -p /app/.streamlit
COPY .streamlit/config.toml .streamlit/config.toml 2>/dev/null || true

# Run as non-root
RUN useradd --create-home --shell /bin/bash ekis
USER ekis

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["streamlit", "run", "app.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true", \
     "--browser.gatherUsageStats=false"]
