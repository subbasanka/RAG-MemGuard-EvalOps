# --- Builder stage ---
FROM python:3.11-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-editable

COPY . .

# Pre-download ML models into the image to avoid cold-start delays
RUN uv run python -c "\
from fastembed import TextEmbedding; \
TextEmbedding(model_name='sentence-transformers/all-MiniLM-L6-v2'); \
"
RUN uv run python -c "\
from fastembed import SparseTextEmbedding; \
SparseTextEmbedding(model_name='Qdrant/bm25'); \
"

# --- Runtime stage ---
FROM python:3.11-slim

WORKDIR /app

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src
COPY --from=builder /app/config.yaml /app/config.yaml
COPY --from=builder /app/pyproject.toml /app/pyproject.toml

COPY --from=builder /root/.cache/fastembed /home/appuser/.cache/fastembed

RUN chown -R appuser:appgroup /app /home/appuser/.cache

ENV PATH="/app/.venv/bin:$PATH"
ENV PORT=8000
ENV PYTHONUNBUFFERED=1
ENV FASTEMBED_CACHE_PATH=/home/appuser/.cache/fastembed

USER appuser

EXPOSE ${PORT}

CMD ["sh", "-c", "uvicorn src.server:app --host 0.0.0.0 --port ${PORT}"]
