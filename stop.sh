#!/usr/bin/env bash
# ==============================================================
# IBO-TS — Native Process Stopper
# ==============================================================
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -f "$ROOT_DIR/logs/backend.pid" ]; then
    PID=$(cat "$ROOT_DIR/logs/backend.pid")
    echo "Stopping Backend (PID: $PID)..."
    kill "$PID" 2>/dev/null || true
    rm -f "$ROOT_DIR/logs/backend.pid"
fi

if [ -f "$ROOT_DIR/logs/scanner.pid" ]; then
    PID=$(cat "$ROOT_DIR/logs/scanner.pid")
    echo "Stopping Scanner (PID: $PID)..."
    kill "$PID" 2>/dev/null || true
    rm -f "$ROOT_DIR/logs/scanner.pid"
fi

# Pattern-based kill: catches any stray/orphan duplicates that escaped PID tracking
echo "Terminating any remaining backend/scanner processes..."
pkill -f "python3.*backend/main.py"   2>/dev/null || true
pkill -f "python3.*smart_server.py"   2>/dev/null || true

# Wait up to 5 s for graceful exit, then force-kill
sleep 2
pkill -9 -f "python3.*backend/main.py"   2>/dev/null || true
pkill -9 -f "python3.*smart_server.py"   2>/dev/null || true

# Fallback: release ports
fuser -k 3001/tcp 2>/dev/null || true
fuser -k 5500/tcp 2>/dev/null || true

echo "✓ All IBO-TS native services stopped."

