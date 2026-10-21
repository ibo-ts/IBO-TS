#!/usr/bin/env bash
# Unified container entrypoint: restores persisted state, renders nginx.conf
# for $PORT, then supervises backend + scanner + nginx (+ cloudflared + snapshots).
set -u
PORT="${PORT:-10000}"
STOPFILE="/tmp/.entrypoint_shutdown"
rm -f "$STOPFILE"   # a reused container must never inherit the shutdown flag

echo "[entrypoint] boot PORT=$PORT"

RESTORE_RC=0
if [ "${RESTORE_ON_BOOT:-1}" = "1" ] && [ -n "${GH_STATE_TOKEN:-}" ]; then
    echo "[entrypoint] restoring persisted state from branch live-state ..."
    python /app/snapshot.py restore
    RESTORE_RC=$?
    if [ "$RESTORE_RC" -eq 1 ]; then
        echo "[entrypoint] CRITICAL: restore failed — snapshot push loop will stay DISABLED" \
             "to protect the last good remote state" >&2
    fi
fi

sed -i "s/__PORT__/${PORT}/g" /etc/nginx/nginx.conf || true

supervise() {
    local name="$1"
    shift
    (
        while [ ! -f "$STOPFILE" ]; do
            "$@" 2>&1 | sed -u "s/^/[$name] /"
            [ -f "$STOPFILE" ] && break
            echo "[entrypoint] $name exited; restarting in 3s"
            sleep 3
        done
    ) &
}

on_shutdown() {
    echo "[entrypoint] graceful shutdown requested (SIGTERM/SIGINT)"
    touch "$STOPFILE"
    pkill -TERM -f "python main.py" 2>/dev/null || true
    pkill -TERM -f "smart_server.py" 2>/dev/null || true
    pkill -TERM -f "snapshot.py loop" 2>/dev/null || true
    pkill -TERM -f "cloudflared tunnel" 2>/dev/null || true
    nginx -s quit 2>/dev/null || true
    sleep 2
    if [ -n "${GH_STATE_TOKEN:-}" ] && [ "${SNAPSHOT_SECONDS:-180}" != "0" ]; then
        echo "[entrypoint] final state flush before exit"
        python /app/snapshot.py once 2>&1 | sed -u "s/^/[snapshot] /" || true
    fi
    echo "[entrypoint] shutdown complete"
    exit 0
}
trap on_shutdown TERM INT

supervise backend bash -c 'cd /app/backend && exec python main.py'
supervise scanner env HOST=0.0.0.0 PORT=5500 bash -c 'cd /app/scanner_data && exec python /app/scanner/smart_server.py'
supervise nginx bash -c 'exec nginx -g "daemon off;"'

if [ -n "${TUNNEL_TOKEN:-}" ]; then
    supervise cloudflared cloudflared tunnel --no-autoupdate run --token "$TUNNEL_TOKEN"
fi

if [ -n "${GH_STATE_TOKEN:-}" ] && [ "${SNAPSHOT_SECONDS:-180}" != "0" ] && [ "$RESTORE_RC" -ne 1 ]; then
    supervise snapshot python /app/snapshot.py loop
fi

echo "[entrypoint] all services started (restore_rc=$RESTORE_RC)"
wait
