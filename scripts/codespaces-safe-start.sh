#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR/backend"

# Use an isolated, disposable SQLite database and ephemeral signing keys.
mkdir -p data
export APP_ENV=development
export APP_HOST=0.0.0.0
export APP_PORT=3001
export CODESPACES_SAFE_MODE=1
export EMBEDDED_SCANNER_ENABLED=0
export AUTOTRADE_ENABLED=0
export AUTOTRADE_KILL_SWITCH=1
export TELEGRAM_ENABLED=0
export TELEGRAM_AUTOMATION_ENABLED=0
export RENDER_SELF_PING_URL=""
export DATABASE_URL="sqlite+aiosqlite:///./data/codespaces_test.db"
export AUTH_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export VAULT_MASTER_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"

echo "Starting IBO-TS in Codespaces SAFE MODE."
echo "Background workers are disabled; trade, vault, central and bot API paths are blocked."
echo "This is a temporary test environment, not production hosting."
exec python -m uvicorn main:app --host 0.0.0.0 --port 3001
