# Unified single-container image for free/no-card hosts (Render, etc.)
# Runs the whole stack (nginx + backend + scanner + cloudflared) in one container.
# Build from the repository root:
#   docker build -f deploy/unified/Dockerfile -t ibo-unified .
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    SCANNER_DATA_DIR=/app/scanner_data \
    SYMBOL_LOGO_DIR=/app/symbols \
    PORT=10000 \
    APP_PORT=3001 \
    DATABASE_URL=sqlite+aiosqlite:////app/data/vault.db \
    SCANNER_INTERNAL_URL=http://127.0.0.1:5500

RUN apt-get update && apt-get install -y --no-install-recommends \
        nginx curl ca-certificates tar gzip \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL -o /usr/local/bin/cloudflared \
        https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 \
    && chmod +x /usr/local/bin/cloudflared

WORKDIR /app

# Backend
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt
COPY backend /app/backend

# Scanner
COPY scanner/requirements.txt /app/scanner/requirements.txt
RUN pip install --no-cache-dir -r /app/scanner/requirements.txt
COPY scanner /app/scanner

# Unified runtime pieces
COPY deploy/unified/nginx.conf /etc/nginx/nginx.conf
COPY deploy/unified/entrypoint.sh /app/entrypoint.sh
COPY deploy/unified/snapshot.py /app/snapshot.py
RUN chmod +x /app/entrypoint.sh

# H3: /app/backend/data must be a SYMLINK to /app/data (a real dir here would
# silently swallow relative-path writes outside the snapshot's DB location).
RUN mkdir -p /app/data /app/scanner_data \
    && ln -sfn /app/backend/static/assets/symbols /app/symbols \
    && rm -rf /app/backend/data \
    && ln -s /app/data /app/backend/data

EXPOSE 10000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD curl -fsS "http://127.0.0.1:${PORT}/api/v1/signals/engine-status" >/dev/null || exit 1

CMD ["/app/entrypoint.sh"]
