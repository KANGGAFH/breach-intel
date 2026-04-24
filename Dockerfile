# ─────────────────────────────────────────────────────────────────────────────
# Dockerfile — BreachIntel System
# Multi-stage build: lean production image
# ─────────────────────────────────────────────────────────────────────────────

FROM python:3.11-slim AS base

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libxml2-dev \
    libxslt-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ── Dependencies stage ────────────────────────────────────────────────────────
FROM base AS deps
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ── Final stage ───────────────────────────────────────────────────────────────
FROM deps AS final

COPY . .

# Create required directories
RUN mkdir -p data logs

# Train model on build (optional — can also mount pre-trained model)
# RUN python scripts/train_model.py

EXPOSE 5000

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:5000/api/v1/health').raise_for_status()"

CMD ["python", "run.py"]
