#!/usr/bin/env bash
# Unified container entrypoint: restores persisted state, renders nginx.conf
# for $PORT, then supervises backend + scanner + nginx (+ cloudflared + snapshots).
set -u
PORT="${PORT:-10000}"

echo "[entrypoint] boot PORT=$PORT"

if [ "${RESTORE_ON_BOOT:-1}" = "1" ] && [ -n "${GH_STATE_TOKEN:-}" ]; then
    echo "[entrypoint] restoring persisted state from branch live-state ..."
    python /app/snapshot.py restore || echo "[entrypoint] restore failed (continuing with empty state)"
fi

sed -i "s/__PORT__/${PORT}/g" /etc/nginx/nginx.conf || true

supervise() {
    local name="$1"
    shift
    (
        while true; do
            "$@" 2>&1 | sed -u "s/^/[$name] /"
            echo "[entrypoint] $name exited; restarting in 3s"
            sleep 3
        done
    ) &
}

supervise backend bash -c 'cd /app/backend && exec python main.py'
supervise scanner env HOST=0.0.0.0 PORT=5500 bash -c 'cd /app/scanner_data && exec python /app/scanner/smart_server.py'
supervise nginx bash -c 'exec nginx -g "daemon off;"'

if [ -n "${TUNNEL_TOKEN:-}" ]; then
    supervise cloudflared cloudflared tunnel --no-autoupdate run --token "$TUNNEL_TOKEN"
fi

if [ -n "${GH_STATE_TOKEN:-}" ] && [ "${SNAPSHOT_SECONDS:-180}" != "0" ]; then
    supervise snapshot python /app/snapshot.py loop
fi

echo "[entrypoint] all services started"
wait
