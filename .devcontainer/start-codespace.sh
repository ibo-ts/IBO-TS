#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

export PATH="$HOME/.local/bin:/usr/local/python/current/bin:$PATH"
mkdir -p logs data scanner_data backend/data .codespace_runtime

# Ensure cloudflared exists even if container was rebuilt without running setup.sh
if ! command -v cloudflared >/dev/null 2>&1; then
  ARCH="$(dpkg --print-architecture || echo amd64)"
  curl -fsSL "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-${ARCH}.deb" -o /tmp/cloudflared.deb
  sudo dpkg -i /tmp/cloudflared.deb || dpkg -i /tmp/cloudflared.deb
  rm -f /tmp/cloudflared.deb
fi

# Start Scanner (port 5500) if not already running
if ! pgrep -f "smart_server.py" >/dev/null 2>&1; then
  (
    cd "$REPO_ROOT/scanner"
    nohup python3 smart_server.py </dev/null > "$REPO_ROOT/logs/codespace_scanner.log" 2>&1 &
  )
  echo "[codespace-start] Started scanner on :5500"
else
  echo "[codespace-start] Scanner already running"
fi

# Start FastAPI Backend (port 3001) if not already running
if ! pgrep -f "uvicorn api.app:app" >/dev/null 2>&1; then
  (
    cd "$REPO_ROOT/backend"
    nohup python3 -m uvicorn api.app:app --host 0.0.0.0 --port 3001 </dev/null > "$REPO_ROOT/logs/codespace_backend.log" 2>&1 &
  )
  echo "[codespace-start] Started backend on :3001"
else
  echo "[codespace-start] Backend already running"
fi

# Resolve Cloudflare Tunnel token from Codespaces Secret env or runtime file
TUNNEL_TOK="${CF_TUNNEL_TOKEN:-}"
if [ -z "$TUNNEL_TOK" ] && [ -f "$REPO_ROOT/.codespace_runtime/cf_tunnel.token" ]; then
  TUNNEL_TOK="$(tr -d '[:space:]' < "$REPO_ROOT/.codespace_runtime/cf_tunnel.token")"
fi

if [ -n "$TUNNEL_TOK" ]; then
  if ! pgrep -f "cloudflared tunnel" >/dev/null 2>&1; then
    nohup cloudflared tunnel --no-autoupdate run --token "$TUNNEL_TOK" </dev/null > "$REPO_ROOT/logs/codespace_cloudflared.log" 2>&1 &
    echo "[codespace-start] Started cloudflared tunnel"
  else
    echo "[codespace-start] cloudflared already running"
  fi
else
  echo "[codespace-start] WARNING: CF_TUNNEL_TOKEN not set; tunnel not started"
fi
