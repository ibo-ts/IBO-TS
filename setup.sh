#!/usr/bin/env bash
# ==============================================================
# IBO-TS — One-Command Linux/VPS Setup Script
# Usage: bash setup.sh
# ==============================================================
set -e
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'

# Optional flag: --http skips SSL prompt (useful in Codespaces / non-interactive runs)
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
echo -e "${GREEN}  IBO-TS Platform — Automated Linux Setup${NC}"
echo "  =============================================="

# ── 1. Check Docker ──────────────────────────────────────────
echo -e "\n${YELLOW}[1/6] Checking Docker...${NC}"
if ! command -v docker &>/dev/null; then
    echo "Docker not found. Installing..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker "$USER"
    echo -e "${GREEN}✓ Docker installed${NC}"
else
    echo -e "${GREEN}✓ Docker already installed: $(docker --version)${NC}"
fi

if ! command -v docker &>/dev/null || ! docker compose version &>/dev/null; then
    echo "Installing docker-compose plugin..."
    sudo apt-get update -qq && sudo apt-get install -y docker-compose-plugin
fi
echo -e "${GREEN}✓ Docker Compose: $(docker compose version)${NC}"

# ── 2. Create data directories ───────────────────────────────
echo -e "\n${YELLOW}[2/6] Creating directories...${NC}"
mkdir -p data nginx/ssl backend/static/downloads scanner/data
touch data/.gitkeep
echo -e "${GREEN}✓ Directories ready${NC}"

# ── 3. Setup backend .env ────────────────────────────────────
echo -e "\n${YELLOW}[3/6] Configuring backend environment...${NC}"
if [ ! -f backend/.env ]; then
    cp backend/.env.example backend/.env
    # Auto-generate secrets
    SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32)
    VAULT_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))" 2>/dev/null || openssl rand -hex 32)
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        sed -i '' "s/CHANGE_ME_USE_python3.*AUTH_SECRET_KEY/$SECRET_KEY/" backend/.env
        sed -i '' "s/CHANGE_ME_USE_python3.*VAULT_MASTER_KEY/$VAULT_KEY/" backend/.env
    else
        sed -i "s|AUTH_SECRET_KEY=CHANGE_ME.*|AUTH_SECRET_KEY=${SECRET_KEY}|" backend/.env
        sed -i "s|VAULT_MASTER_KEY=CHANGE_ME.*|VAULT_MASTER_KEY=${VAULT_KEY}|" backend/.env
    fi
    echo -e "${GREEN}✓ backend/.env created with auto-generated secrets${NC}"
    echo -e "${YELLOW}⚠  Edit backend/.env to set SMTP, GOOGLE_CLIENT_ID, and ADMIN_PASSWORD${NC}"
else
    echo -e "${GREEN}✓ backend/.env already exists${NC}"
fi

# ── 4. Setup scanner .env ────────────────────────────────────
echo -e "\n${YELLOW}[4/6] Configuring scanner environment...${NC}"
if [ ! -f scanner/.env ]; then
    cp scanner/.env.example scanner/.env
    echo -e "${GREEN}✓ scanner/.env created${NC}"
else
    echo -e "${GREEN}✓ scanner/.env already exists${NC}"
fi

# ── 5. SSL certificate check ────────────────────────────────
echo -e "\n${YELLOW}[5/6] Checking SSL certificates...${NC}"
if [ ! -f nginx/ssl/ibo-ts.com.crt ]; then
    echo -e "${YELLOW}SSL certs not found. Options:${NC}"
    echo "  A) Use Let's Encrypt (recommended for production):"
    echo "     sudo apt install certbot"
    echo "     sudo certbot certonly --standalone -d ibo-ts.com -d www.ibo-ts.com"
    echo "     sudo cp /etc/letsencrypt/live/ibo-ts.com/fullchain.pem nginx/ssl/ibo-ts.com.crt"
    echo "     sudo cp /etc/letsencrypt/live/ibo-ts.com/privkey.pem nginx/ssl/ibo-ts.com.key"
    echo ""
    echo "  B) Generate self-signed cert for testing:"
    if $FORCE_HTTP; then
        gen_ssl="n"
    else
        read -p "  Generate self-signed cert now? [y/N]: " gen_ssl
    fi
    if [[ "$gen_ssl" =~ ^[Yy]$ ]]; then
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout nginx/ssl/ibo-ts.com.key \
            -out nginx/ssl/ibo-ts.com.crt \
            -subj "/C=IR/ST=Tehran/O=IBO-TS/CN=ibo-ts.com" 2>/dev/null
        echo -e "${GREEN}✓ Self-signed SSL cert generated (for testing only)${NC}"
    else
        echo -e "${YELLOW}⚠  Skipping SSL. Nginx will start on HTTP only (port 80).${NC}"
        # Replace nginx config with HTTP-only version
        cat > nginx/nginx.conf << 'NGINXEOF'
worker_processes auto;
events { worker_connections 1024; }
http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;
    sendfile on;
    gzip on;
    gzip_types text/plain text/css application/json application/javascript;
    limit_req_zone $binary_remote_addr zone=api:10m rate=30r/m;
    limit_req_zone $binary_remote_addr zone=auth:10m rate=10r/m;
    server {
        listen 80;
        server_name _;
        location /static/ { alias /var/www/static/; expires 7d; }
        location ~ ^/(manifest\.json|sw\.js)$ {
            proxy_pass http://backend:3001;
            add_header Cache-Control "no-cache";
        }
        location /api/v1/auth/ { limit_req zone=auth burst=5 nodelay; proxy_pass http://backend:3001; proxy_set_header Host $host; proxy_set_header X-Real-IP $remote_addr; }
        location /api/ { limit_req zone=api burst=20 nodelay; proxy_pass http://backend:3001; proxy_set_header Host $host; proxy_set_header X-Real-IP $remote_addr; }
        location /ws/ { proxy_pass http://backend:3001; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_read_timeout 86400; }
        location / { proxy_pass http://backend:3001; proxy_set_header Host $host; proxy_set_header X-Real-IP $remote_addr; }
    }
}
NGINXEOF
    fi
else
    echo -e "${GREEN}✓ SSL certificates found${NC}"
fi

# ── 6. Build & Start ─────────────────────────────────────────
echo -e "\n${YELLOW}[6/6] Building and starting services...${NC}"
echo "This may take 2-5 minutes on first run..."
docker compose build --no-cache
docker compose up -d

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ✅ IBO-TS Platform Started Successfully!${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo ""
echo "  🌐  Website:       http://$(hostname -I | awk '{print $1}')"
echo "  📖  API Docs:      http://$(hostname -I | awk '{print $1}'):3001/docs"
echo "  🔍  Scanner UI:    http://$(hostname -I | awk '{print $1}'):5500"
echo ""
echo "  📋  View logs:     docker compose logs -f"
echo "  🛑  Stop:          docker compose down"
echo "  🔄  Restart:       docker compose restart"
echo ""
echo -e "${YELLOW}  ⚠  Next steps:${NC}"
echo "  1. Edit backend/.env — set SMTP_*, ADMIN_PASSWORD, GOOGLE_CLIENT_ID"
echo "  2. Set up SSL certs in nginx/ssl/ (use Let's Encrypt)"
echo "  3. Update ALLOWED_ORIGINS in backend/.env to your domain"
echo "  4. Revoke and regenerate any leaked secrets from the original ZIP"
echo ""
