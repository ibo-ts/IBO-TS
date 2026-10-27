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

# ── Scanner gating (production requirement) ───────────────────────────────
# The restored state dir may contain an older config (e.g. strictness 60 /
# grade BALANCED) that overrides the repo defaults because the scanner runs
# with cwd=/app/scanner_data. Normalize the *active* config on every boot so
# signals are not over-filtered, while still allowing live tuning until the
# next restart. Override with SCANNER_STRICTNESS_PERCENT / SCANNER_REQUIRED_GRADE.
SCANNER_CFG="${SMART_ANALYZER_CONFIG_FILE:-/app/scanner_data/smart_analyzer_config.json}"
export SMART_ANALYZER_CONFIG_FILE="$SCANNER_CFG"
mkdir -p "$(dirname "$SCANNER_CFG")" 2>/dev/null || true
if [ "${SCANNER_FORCE_GATING:-1}" = "1" ]; then
    python - "$SCANNER_CFG" <<'PY'
import json, os, sys

path = sys.argv[1]
cfg = {}
if os.path.exists(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            cfg = json.load(fh) or {}
    except Exception as exc:
        print(f"[entrypoint] scanner config unreadable ({exc}); recreating")
        cfg = {}

cfg["strictness_percent"] = max(0, min(100, int(os.getenv("SCANNER_STRICTNESS_PERCENT", "1"))))
cfg["required_grade_contains"] = os.getenv("SCANNER_REQUIRED_GRADE", "").strip()

tmp = path + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(cfg, fh, ensure_ascii=False, indent=2)
    fh.flush()
    os.fsync(fh.fileno())
os.replace(tmp, path)
print(f"[entrypoint] scanner gating enforced: strictness={cfg['strictness_percent']} "
      f"grade={cfg['required_grade_contains']!r} path={path}")
PY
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
