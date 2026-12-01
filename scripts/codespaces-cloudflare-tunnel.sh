#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -z "${CLOUDFLARE_TUNNEL_TOKEN:-}" ]]; then
  echo "ERROR: Set CLOUDFLARE_TUNNEL_TOKEN as a Codespaces secret before starting the tunnel." >&2
  exit 1
fi

if ! command -v cloudflared >/dev/null 2>&1; then
  echo "ERROR: cloudflared is not installed in this Codespace." >&2
  echo "Install the official cloudflared binary, then run this script again." >&2
  exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "ERROR: curl is required for the local readiness check." >&2
  exit 1
fi

APP_LOG="${TMPDIR:-/tmp}/ibo-ts-safe-app.log"
bash scripts/codespaces-safe-start.sh >"$APP_LOG" 2>&1 &
APP_PID=$!

cleanup() {
  kill "$APP_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Waiting for the IBO-TS safe-mode app on 127.0.0.1:3001..."
ready=0
for _ in $(seq 1 45); do
  if ! kill -0 "$APP_PID" 2>/dev/null; then
    echo "ERROR: App process exited. Recent log output:" >&2
    tail -n 80 "$APP_LOG" >&2 || true
    exit 1
  fi
  if curl --silent --fail http://127.0.0.1:3001/ >/dev/null; then
    ready=1
    break
  fi
  sleep 2
done

if [[ "$ready" -ne 1 ]]; then
  echo "ERROR: App did not become ready. Recent log output:" >&2
  tail -n 80 "$APP_LOG" >&2 || true
  exit 1
fi

echo "App is ready. Starting the named Cloudflare Tunnel."
echo "Configure BOTH public hostnames in the Cloudflare Tunnel dashboard to route to http://localhost:3001."
echo "This exposes the SAFE, read-only Codespaces instance only; it does not enable payments or trading."
exec cloudflared tunnel --no-autoupdate run --token "$CLOUDFLARE_TUNNEL_TOKEN"
