#!/usr/bin/env bash
# ==============================================================
# IBO-TS — One-Command Native Linux/VPS Setup Script (No Docker)
# Usage: bash setup.sh
# ==============================================================
set -e
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'

FORCE_HTTP=false
for arg in "$@"; do
    [[ "$arg" == "--http" ]] && FORCE_HTTP=true
done

echo -e "${BLUE}"
echo "  ██╗██████╗  ██████╗       ████████╗███████╗"
echo "  ██║██╔══██╗██╔═══██╗         ██╔══╝██╔════╝"
echo "  ██║██████╔╝██║   ██║         ██║   ███████╗"
echo "  ██║██╔══██╗██║   ██║         ██║   ╚════██║"
echo "  ██║██████╔╝╚██████╔╝         ██║   ███████║"
echo "  ╚═╝╚═════╝  ╚═════╝          ╚═╝   ╚══════╝"
echo -e "${NC}"
echo -e "${GREEN}  IBO-TS Platform — Automated Native Linux Setup (Docker-Free)${NC}"
echo "  ============================================================"

# ── 1. Check Python & System Tools ───────────────────────────
echo -e "\n${YELLOW}[1/6] Checking Python & System Tools...${NC}"
if ! command -v python3 &>/dev/null; then
    echo "Python3 not found. Installing python3 and venv..."
    sudo apt-get update -qq && sudo apt-get install -y python3 python3-pip python3-venv nginx curl git
else
    echo -e "${GREEN}✓ Python3 installed: $(python3 --version)${NC}"
fi

# ── 2. Create data and log directories ────────────────────────
echo -e "\n${YELLOW}[2/6] Creating directories...${NC}"
mkdir -p data logs nginx/ssl backend/static/downloads scanner/data
touch data/.gitkeep
echo -e "${GREEN}✓ Directories ready${NC}"

# ── 3. Setup Python Virtual Environment ──────────────────────
echo -e "\n${YELLOW}[3/6] Setting up Python virtual environment...${NC}"
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate
# Idempotent: only install missing packages
pip install -q -r backend/requirements.txt 2>&1 | grep -E "Successfully|already satisfied" || true
if [ -f scanner/requirements.txt ]; then
    pip install -q -r scanner/requirements.txt 2>&1 | grep -E "Successfully|already satisfied" || true
fi
echo -e "${GREEN}✓ Python dependencies installed${NC}"

# ── 3b. Generate self-signed SSL cert if none exists ─────────
echo -e "\n${YELLOW}[3b/6] Ensuring SSL certificate exists...${NC}"
if [ ! -f nginx/ssl/ibo-ts.com.crt ] || [ ! -f nginx/ssl/ibo-ts.com.key ]; then
    mkdir -p nginx/ssl
    openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
        -keyout nginx/ssl/ibo-ts.com.key \
        -out nginx/ssl/ibo-ts.com.crt \
        -subj "/C=IR/ST=Tehran/L=Tehran/O=IBO-TS/CN=ibo-ts.com" 2>/dev/null || true
    echo -e "${GREEN}✓ Self-signed SSL certificate generated${NC}"
else
    echo -e "${GREEN}✓ SSL certificate already exists${NC}"
fi

# ── 4. Setup backend and scanner .env ─────────────────────────
echo -e "\n${YELLOW}[4/6] Configuring environments...${NC}"
if [ ! -f backend/.env ]; then
    cp backend/.env.example backend/.env
    SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32)
    VAULT_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32)
    ADMIN_LOGS_USER=$(python3 -c "import secrets; print(secrets.token_hex(16))" 2>/dev/null || openssl rand -hex 16)
    ADMIN_LOGS_PASS=$(python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32)

    if [[ "$OSTYPE" == "darwin"* ]]; then
        sed -i '' "s/CHANGE_ME_USE_python3.*AUTH_SECRET_KEY/$SECRET_KEY/" backend/.env
        sed -i '' "s/CHANGE_ME_USE_python3.*VAULT_MASTER_KEY/$VAULT_KEY/" backend/.env
    else
        sed -i "s|AUTH_SECRET_KEY=CHANGE_ME.*|AUTH_SECRET_KEY=${SECRET_KEY}|" backend/.env
        sed -i "s|VAULT_MASTER_KEY=CHANGE_ME.*|VAULT_MASTER_KEY=${VAULT_KEY}|" backend/.env
    fi
    # Append admin-logs credentials (not present in .env.example)
    echo "" >> backend/.env
    echo "# ─── Admin Live Logs dashboard credentials (auto-generated) ─" >> backend/.env
    echo "ADMIN_LOGS_USER=${ADMIN_LOGS_USER}" >> backend/.env
    echo "ADMIN_LOGS_PASS=${ADMIN_LOGS_PASS}" >> backend/.env
    echo -e "${GREEN}✓ backend/.env created with auto-generated secrets${NC}"
else
    # Ensure required credentials exist even when .env already present
    if ! grep -q "^ADMIN_LOGS_USER=" backend/.env; then
        ADMIN_LOGS_USER=$(python3 -c "import secrets; print(secrets.token_hex(16))" 2>/dev/null || openssl rand -hex 16)
        ADMIN_LOGS_PASS=$(python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32)
        echo "" >> backend/.env
        echo "# ─── Admin Live Logs dashboard credentials (auto-generated) ─" >> backend/.env
        echo "ADMIN_LOGS_USER=${ADMIN_LOGS_USER}" >> backend/.env
        echo "ADMIN_LOGS_PASS=${ADMIN_LOGS_PASS}" >> backend/.env
        echo -e "${GREEN}✓ Added missing ADMIN_LOGS_USER/PASS to backend/.env${NC}"
    else
        echo -e "${GREEN}✓ backend/.env already exists${NC}"
    fi
fi

if [ ! -f scanner/.env ]; then
    cp scanner/.env.example scanner/.env
    echo -e "${GREEN}✓ scanner/.env created${NC}"
else
    echo -e "${GREEN}✓ scanner/.env already exists${NC}"
fi

# ── 5. Systemd services configuration ────────────────────────
echo -e "\n${YELLOW}[5/6] Registering Systemd services...${NC}"
CURRENT_DIR=$(pwd)
SYSTEMD_ACTIVE=false
if [ -d "/etc/systemd/system" ] && [ "$EUID" -eq 0 ]; then
    sed "s|/var/www/ibo-ts|$CURRENT_DIR|g" scripts/systemd/ibots-backend.service > /etc/systemd/system/ibots-backend.service
    sed "s|/var/www/ibo-ts|$CURRENT_DIR|g" scripts/systemd/ibots-scanner.service > /etc/systemd/system/ibots-scanner.service
    sed "s|/var/www/ibo-ts|$CURRENT_DIR|g" scripts/systemd/ibots-drive-archiver.service > /etc/systemd/system/ibots-drive-archiver.service
    systemctl daemon-reload
    systemctl enable ibots-backend ibots-scanner ibots-drive-archiver
    systemctl restart ibots-backend ibots-scanner ibots-drive-archiver
    SYSTEMD_ACTIVE=true
    echo -e "${GREEN}✓ Systemd services active and enabled on boot${NC}"
else
    echo -e "${YELLOW}ℹ Non-root run: Use ./start.sh to launch services natively.${NC}"
fi

# ── 6. Start services ─────────────────────────────────────────
if [ "$SYSTEMD_ACTIVE" = false ]; then
    echo -e "\n${YELLOW}[6/6] Launching services natively via start.sh...${NC}"
    bash start.sh
else
    echo -e "\n${GREEN}[6/6] Services managed and active via systemd.${NC}"
fi

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ✅ IBO-TS Native Platform Started Successfully!${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo ""
echo "  🌐  Website / API:  http://127.0.0.1:3001"
echo "  📖  API Docs:      http://127.0.0.1:3001/docs"
echo "  🔍  Scanner API:   http://127.0.0.1:5500"
echo ""
echo "  📋  View logs:     tail -f logs/backend.log"
echo "  🛑  Stop:          bash stop.sh"
echo "  🔄  Restart:       bash stop.sh && bash start.sh"
echo ""
