#!/usr/bin/env bash
# ==============================================================
# IBO-TS — Native Process Stopper
# ==============================================================
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -f "$ROOT_DIR/logs/backend.pid" ]; then
    PID=$(cat "$ROOT_DIR/logs/backend.pid")
    echo "Stopping Backend (PID: $PID)..."
    kill $PID 2>/dev/null || true
    rm -f "$ROOT_DIR/logs/backend.pid"
fi

if [ -f "$ROOT_DIR/logs/scanner.pid" ]; then
    PID=$(cat "$ROOT_DIR/logs/scanner.pid")
    echo "Stopping Scanner (PID: $PID)..."
    kill $PID 2>/dev/null || true
    rm -f "$ROOT_DIR/logs/scanner.pid"
fi

# Fallback: kill by port
fuser -k 3001/tcp 2>/dev/null || true
fuser -k 5500/tcp 2>/dev/null || true

echo "✓ All IBO-TS native services stopped."

