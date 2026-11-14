#!/bin/bash
# ==============================================================
# IBO-TS VPS Provisioning — Step 2: Code Deployment & Config
# Run as ibo-ts user (NOT root) after 01-base-setup.sh
# Requires: GIT_TOKEN (GitHub PAT with read access to the repository)
# ==============================================================
set -euo pipefail

: "${GIT_TOKEN:?GIT_TOKEN is required (GitHub PAT with repo read access)}"

LOG_FILE="/opt/ibo-ts/logs/provision-02.log"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "=== [$(date)] Starting IBO-TS Code Deployment ==="

# ─── Variables ──────────────────────────────────────────────
REPO_URL="https://x-access-token:${GIT_TOKEN}@github.com/irancoincfb-star/IBO-TS.git"
REPO_DIR="/opt/ibo-ts"
BRANCH="main"

# ─── Clone / Update Repository ──────────────────────────────
mkdir -p "$REPO_DIR" && cd "$REPO_DIR"
if [ -d ".git" ]; then
    echo "Repository exists, pulling latest..."
    git fetch origin
    git reset --hard "origin/$BRANCH"
    git clean -fd
else
    echo "Cloning repository..."
    git clone --branch "$BRANCH" --depth 1 "$REPO_URL" .
fi

echo "Repository at commit: $(git rev-parse --short HEAD)"

# ─── Environment Files ──────────────────────────────────────
echo "Creating environment files from templates..."

# Root .env (for docker-compose, tunnel token)
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from template — MUST EDIT with real values"
else
    echo ".env exists, skipping"
fi

# Backend .env
if [ ! -f backend/.env ]; then
    cp backend/.env.example backend/.env
    echo "Created backend/.env from template — MUST EDIT with real values"
else
    echo "backend/.env exists, skipping"
fi

# Scanner .env
if [ ! -f scanner/.env ]; then
    cp scanner/.env.example scanner/.env
    echo "Created scanner/.env from template"
else
    echo "scanner/.env exists, skipping"
fi

# ─── Generate Secrets (if not already set) ──────────────────
generate_secret() {
    openssl rand -hex 32
}

# Check and set secrets in backend/.env
set_secret() {
    local file="$1"
    local key="$2"
    local current=$(grep "^${key}=" "$file" 2>/dev/null | cut -d= -f2- || echo "")
    if [ -z "$current" ] || [ "$current" = "CHANGE_ME"* ]; then
        local secret=$(generate_secret)
        sed -i "s|^${key}=.*|${key}=${secret}|" "$file"
        echo "Generated $key"
    else
        echo "$key already set"
    fi
}

set_secret backend/.env AUTH_SECRET_KEY
set_secret backend/.env VAULT_MASTER_KEY

# Admin password (if CHANGE_ME)
if grep -q 'ADMIN_PASSWORD=CHANGE_ME' backend/.env; then
    ADMIN_PASS=$(openssl rand -base64 24 | tr -d '/+=')
    sed -i "s|ADMIN_PASSWORD=CHANGE_ME.*|ADMIN_PASSWORD=${ADMIN_PASS}|" backend/.env
    echo "Generated ADMIN_PASSWORD: $ADMIN_PASS"
    echo "SAVE THIS PASSWORD SECURELY!"
fi

# ─── TLS ─────────────────────────────────────────────────────
# TLS terminates at the Cloudflare edge (Cloudflare Tunnel). The origin
# nginx stays HTTP-only on port 80; no host certbot / certificates needed.
echo "TLS terminated at Cloudflare edge — skipping origin certificates"

# ─── Docker Compose Override for VPS ────────────────────────
cat > docker-compose.override.yml <<'EOF'
# VPS-specific overrides (auto-generated, do not edit directly)
services:
  backend:
    env_file:
      - ./backend/.env
    environment:
      - ALLOWED_ORIGINS=https://ibo-ts.com,https://www.ibo-ts.com,https://landing.ibo-ts.com,https://app.ibo-ts.com
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "5"

  scanner:
    env_file:
      - ./scanner/.env
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "5"

  nginx:
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/security_headers.conf:/etc/nginx/security_headers.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - ./backend/static:/var/www/static:ro
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "5"

  cloudflared:
    profiles: ["tunnel"]
    environment:
      - TUNNEL_TOKEN=${TUNNEL_TOKEN:-}
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "5"

  deployer:
    environment:
      - COMPOSE_PROJECT_NAME=ibo-ts
      - DEPLOY_POLL_SECONDS=30
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "5"
EOF

echo "Created docker-compose.override.yml"

# ─── Nginx Configuration ────────────────────────────────────
# The repository ships nginx/nginx.conf as an HTTP-only origin config
# (TLS terminates at the Cloudflare edge). Do not overwrite it here.
[ -f nginx/nginx.conf ] || { echo "ERROR: nginx/nginx.conf missing from repository"; exit 1; }
echo "Using repository nginx/nginx.conf (HTTP-only origin)"

# ─── Build Docker Images ────────────────────────────────────
echo "Building Docker images..."
docker compose build --parallel

# ─── Verify Build ───────────────────────────────────────────
echo ""
echo "=== BUILD VERIFICATION ==="
docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}" | grep ibo-ts

echo ""
echo "=== [$(date)] Code Deployment COMPLETE ==="
echo "Next steps:"
echo "1. Edit .env, backend/.env, scanner/.env with real secrets"
echo "2. Set TUNNEL_TOKEN in .env for cloudflared"
echo "3. Run: docker compose up -d"
echo "4. Verify health: curl http://localhost/api/v1/signals/engine-status"
echo "5. DNS: point ibo-ts.com/www/scanner/monitor at the Cloudflare tunnel (run 06-dns-cutover.sh)"
