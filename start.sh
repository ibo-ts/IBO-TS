#!/usr/bin/env bash
# ==============================================================
# IBO-TS — Native Process Launcher (No Docker required)
# ==============================================================
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

# 1. Activate or create virtual environment
if [ -d "$ROOT_DIR/.venv" ]; then
    source "$ROOT_DIR/.venv/bin/activate"
elif [ -d "$ROOT_DIR/backend/.venv" ]; then
    source "$ROOT_DIR/backend/.venv/bin/activate"
else
    echo "Creating Python virtual environment..."
    python3 -m venv "$ROOT_DIR/.venv"
    source "$ROOT_DIR/.venv/bin/activate"
    pip install -U pip wheel
    pip install -r backend/requirements.txt
    if [ -f scanner/requirements.txt ]; then
        pip install -r scanner/requirements.txt
    fi
fi

# Reconcile dependencies on every start. A pre-existing virtual environment
# must not leave newly declared runtime packages absent.
pip install -r "$ROOT_DIR/backend/requirements.txt"
if [ -f "$ROOT_DIR/scanner/requirements.txt" ]; then
    pip install -r "$ROOT_DIR/scanner/requirements.txt"
fi

mkdir -p "$ROOT_DIR/data" "$ROOT_DIR/logs" "$ROOT_DIR/scanner_data"
export SCANNER_DATA_DIR="$ROOT_DIR/scanner_data"

# ── Duplicate-process guard ───────────────────────────────────────────────────
# Prevent multiple backend/scanner instances accumulating in memory on the VPS.
_check_running() {
    local label="$1"; local pattern="$2"; local pidfile="$3"
    if pgrep -f "$pattern" > /dev/null 2>&1; then
        echo "⚠️  $label is already running (pgrep match: $pattern)."
        echo "    Run ./stop.sh first, or use: pkill -f '$pattern'"
        exit 1
    fi
    # Also guard against stale PID file pointing to a live process
    if [ -f "$pidfile" ]; then
        local old_pid
        old_pid=$(cat "$pidfile" 2>/dev/null || echo "")
        if [ -n "$old_pid" ] && kill -0 "$old_pid" 2>/dev/null; then
            echo "⚠️  $label PID $old_pid (from $pidfile) is still alive."
            echo "    Run ./stop.sh first."
            exit 1
        fi
        rm -f "$pidfile"
    fi
}
_check_running "Backend"  "python3.*backend/main.py"    "$ROOT_DIR/logs/backend.pid"
_check_running "Scanner"  "python3.*smart_server.py"    "$ROOT_DIR/logs/scanner.pid"
# ─────────────────────────────────────────────────────────────────────────────

echo "Starting IBO-TS Backend on port 3001..."
cd "$ROOT_DIR/backend"
nohup python3 main.py > "$ROOT_DIR/logs/backend.log" 2>&1 &
BACKEND_PID=$!
echo $BACKEND_PID > "$ROOT_DIR/logs/backend.pid"
echo "✓ Backend started (PID: $BACKEND_PID)"

echo "Starting IBO-TS Scanner on port 5500..."
cd "$ROOT_DIR/scanner"
nohup python3 smart_server.py > "$ROOT_DIR/logs/scanner.log" 2>&1 &
SCANNER_PID=$!
echo $SCANNER_PID > "$ROOT_DIR/logs/scanner.pid"
echo "✓ Scanner started (PID: $SCANNER_PID)"

echo "=============================================="
echo "IBO-TS running natively (without Docker)!"
echo "Backend: http://127.0.0.1:3001"
echo "Scanner: http://127.0.0.1:5500"
echo "Logs:    $ROOT_DIR/logs/"
echo "=============================================="

