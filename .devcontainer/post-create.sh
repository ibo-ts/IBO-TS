#!/usr/bin/env bash
# ==============================================================================
# IBO-TS GitHub Codespace — Automated Provisioning & Keepalive Setup
# ==============================================================================
set -euo pipefail

echo "[CODESPACE PROVISION] Starting automated environment setup..."

# 1. Install system packages
sudo apt-get update -y
sudo apt-get install -y tmux curl jq htop procps openssh-server

# 2. Install Kilo CLI globally
echo "[CODESPACE PROVISION] Installing Kilo CLI..."
npm install -g @kilocode/cli || npm install -g kilo || curl -fsSL https://kilocode.ai/install.sh | bash || true

# 3. Install Python dependencies
pip install --upgrade pip
pip install httpx rich pydantic python-dotenv colorama

# 4. Create directory structure for codespace worker
mkdir -p .codespace_runtime/logs
mkdir -p .codespace_runtime/directives

# 5. Launch Keepalive & Kilo Mega-Orchestrator inside persistent TMUX session
echo "[CODESPACE PROVISION] Launching IBO-TS Kilo Mega-Orchestrator in TMUX..."
tmux has-session -t ibo_kilo_agent 2>/dev/null || \
tmux new-session -d -s ibo_kilo_agent "python3 backend/core/codespace_orchestrator/codespace_worker.py 2>&1 | tee -a .codespace_runtime/logs/worker.log"

echo "[CODESPACE PROVISION] Successfully provisioned! TMUX session 'ibo_kilo_agent' is running."

