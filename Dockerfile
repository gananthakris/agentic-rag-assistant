# --- 1. Build the React app ---------------------------------------------------
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npx tsc -b && npx vite build --outDir /web/dist

# --- 2. Python service with the embedding and reranking models baked in -------
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/app/models HF_HUB_DISABLE_TELEMETRY=1
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
COPY corpus ./corpus
COPY evals ./evals
RUN uv sync --frozen --no-dev
# Download models at build time so the service starts offline and fast.
RUN uv run python -c "from policy_assistant.index import PolicyIndex; ix = PolicyIndex(); ix.search('warm up', 'employee')"
COPY --from=web /web/dist ./src/policy_assistant/web

RUN useradd --create-home app && chown -R app /app/models /app/evals
USER app
ENV PATH="/app/.venv/bin:$PATH" PORT=8000
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/healthz')"
CMD ["sh", "-c", "policy-assistant serve --host 0.0.0.0 --port ${PORT}"]
