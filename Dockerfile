# syntax=docker/dockerfile:1

FROM node:20-slim AS web-build
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web/ ./
RUN npm run build

FROM python:3.11-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app

COPY pyproject.toml README.md ./
COPY agent ./agent
COPY rag ./rag
COPY apps/api ./apps/api
COPY mcp_servers ./mcp_servers
COPY worker ./worker
COPY infra ./infra
COPY evals ./evals
COPY data ./data
COPY .mcp.json ./
COPY --from=web-build /web/dist ./apps/web/dist

RUN pip install . \
    && mkdir -p data/processed \
    && chown -R app:app /app

USER app
EXPOSE 8000

CMD ["sh", "-c", "uvicorn apps.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]