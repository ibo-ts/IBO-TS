#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

mkdir -p logs data scanner_data backend/data .codespace_runtime

echo "[codespace-setup] Installing Python dependencies..."
python3 -m pip install --no-cache-dir -r backend/requirements.txt -r scanner/requirements.txt

if ! command -v cloudflared >/dev/null 2>&1; then
  echo "[codespace-setup] Installing cloudflared..."
  ARCH="$(dpkg --print-architecture || echo amd64)"
  curl -fsSL "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-${ARCH}.deb" -o /tmp/cloudflared.deb
  sudo dpkg -i /tmp/cloudflared.deb || dpkg -i /tmp/cloudflared.deb
  rm -f /tmp/cloudflared.deb
fi

echo "[codespace-setup] Done. cloudflared: $(cloudflared --version || true)"
