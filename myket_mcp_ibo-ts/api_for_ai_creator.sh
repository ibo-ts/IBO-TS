#!/usr/bin/env bash
# ==============================================================================
# IBO-TS Myket MCP — AI Orchestrator API Key Generator & Auto-Revocation Script
# ==============================================================================
# Usage:
#   bash api_for_ai_creator.sh
#
# Automatically destroys previous active key and mints a fresh secure AI token.
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_CMD="python3"

if ! command -v "$PYTHON_CMD" &>/dev/null; then
    PYTHON_CMD="python"
fi

if ! command -v "$PYTHON_CMD" &>/dev/null; then
    echo "[ERROR] Python is not found in PATH." >&2
    exit 1
fi

"$PYTHON_CMD" "$SCRIPT_DIR/api_for_ai_creator.py"

