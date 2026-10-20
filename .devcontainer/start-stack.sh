#!/usr/bin/env bash
# Runs automatically on every Codespace start (devcontainer postStartCommand).
set -u
cd "$(dirname "$0")/.."

# Keep the live Codespace working tree in sync with the repository on every start.
if [ -d .git ]; then
    git pull --ff-only --quiet 2>/dev/null || echo "[start-stack] git pull skipped (local changes or offline)."
fi

# Tunnel token comes from a Codespaces secret (env var), never stored in git.
if [ -n "${TUNNEL_TOKEN:-}" ]; then
    printf 'TUNNEL_TOKEN=%s\n' "$TUNNEL_TOKEN" > .env
fi

# Wait for the docker-in-docker daemon to become ready (max ~2 min).
for _ in $(seq 1 60); do
    docker info >/dev/null 2>&1 && break
    sleep 2
done
if ! docker info >/dev/null 2>&1; then
    echo "[start-stack] Docker daemon not available; skipping."
    exit 0
fi

if [ ! -f backend/.env ] || [ ! -f scanner/.env ]; then
    echo "[start-stack] First run — full setup..."
    bash setup.sh --http
else
    echo "[start-stack] Starting containers..."
    docker compose up -d --build
fi

if [ -n "${TUNNEL_TOKEN:-}" ]; then
    echo "[start-stack] Starting Cloudflare tunnel..."
    docker compose --profile tunnel up -d
fi
