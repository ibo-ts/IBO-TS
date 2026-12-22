#!/usr/bin/env bash
# ==============================================================
# IBO-TS — Graceful Service Shutdown
# ==============================================================
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

_stop_service() {
    local label="$1"
    local pidfile="$2"
    local pattern="$3"

    if [ -f "$pidfile" ]; then
        local pid
        pid=$(cat "$pidfile" 2>/dev/null || echo "")
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            echo "Stopping $label (PID: $pid)..."
            kill -TERM "$pid" 2>/dev/null
            local count=0
            while kill -0 "$pid" 2>/dev/null && [ $count -lt 30 ]; do
                sleep 1
                count=$((count + 1))
            done
            if kill -0 "$pid" 2>/dev/null; then
                echo "  Force killing $label (PID: $pid)..."
                kill -KILL "$pid" 2>/dev/null
            fi
            echo "✓ $label stopped"
        else
            echo "$label not running (stale PID file)"
        fi
        rm -f "$pidfile"
    else
        # Fallback: try to find by pattern
        local pids
        pids=$(pgrep -f "$pattern" 2>/dev/null || true)
        if [ -n "$pids" ]; then
            echo "Stopping $label (PIDs: $pids)..."
            kill -TERM $pids 2>/dev/null
            sleep 2
            pids=$(pgrep -f "$pattern" 2>/dev/null || true)
            if [ -n "$pids" ]; then
                kill -KILL $pids 2>/dev/null
            fi
            echo "✓ $label stopped"
        else
            echo "$label not running"
        fi
    fi
}

_stop_service "Backend"        "$ROOT_DIR/logs/backend.pid"         "python3.*backend/main.py"
_stop_service "Drive Archiver" "$ROOT_DIR/logs/drive_archiver.pid"   "python3.*drive_archiver.py"
_stop_service "Scanner"        "$ROOT_DIR/logs/scanner.pid"         "python3.*smart_server.py"
_stop_service "SEO Supervisor" "$ROOT_DIR/logs/seo_supervisor.pid"  "python3.*seo_supervisor_main.py"

echo "=============================================="
echo "All IBO-TS services stopped"
echo "=============================================="
