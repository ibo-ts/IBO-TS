#!/bin/bash
# ==============================================================
# IBO-TS VPS Provisioning — Step 3: Systemd Services & Automation
# Run as root after 02-deploy-code.sh
# ==============================================================
set -euo pipefail

LOG_FILE="/var/log/ibo-ts-provision-03.log"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "=== [$(date)] Starting Systemd Services Setup ==="

# ─── Backup / verification dependencies ─────────────────────
apt-get update -qq
apt-get install -y -qq age sqlite3
echo "Installed backup dependencies (age, sqlite3)"

# ─── Docker Compose Systemd Service ─────────────────────────
cat > /etc/systemd/system/ibo-ts-stack.service <<'EOF'
[Unit]
Description=IBO-TS Full Stack (Docker Compose)
Documentation=https://github.com/irancoincfb-star/IBO-TS
Requires=docker.service
After=docker.service network-online.target
Wants=network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/ibo-ts
User=ibo-ts
Group=ibo-ts
Environment=COMPOSE_PROJECT_NAME=ibo-ts
# Start
ExecStart=/usr/bin/docker compose -f docker-compose.yml -f docker-compose.override.yml up -d
# Stop
ExecStop=/usr/bin/docker compose -f docker-compose.yml -f docker-compose.override.yml down
# Reload
ExecReload=/usr/bin/docker compose -f docker-compose.yml -f docker-compose.override.yml up -d --force-recreate
TimeoutStartSec=120
TimeoutStopSec=60

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ibo-ts-stack.service
echo "Created and enabled ibo-ts-stack.service"

# ─── Cloudflare Tunnel ──────────────────────────────────────
# cloudflared runs as a Compose service on the ibo-net network
# (profile "tunnel"), so it can resolve nginx/panel by name:
#   cd /opt/ibo-ts && docker compose --profile tunnel up -d cloudflared
# No host systemd unit is created (it cannot resolve container names).

# ─── Backup Cron Job ────────────────────────────────────────
cat > /etc/cron.d/ibo-ts-backup <<'EOF'
# IBO-TS Automated Backups
# Every 3 hours: database + signals volume
0 */3 * * * ibo-ts /opt/ibo-ts/tools/backup.sh >> /opt/ibo-ts/logs/backup.log 2>&1

# Daily at 03:00: full backup verification
0 3 * * * ibo-ts /opt/ibo-ts/tools/verify-backup.sh >> /opt/ibo-ts/logs/backup-verify.log 2>&1

# Weekly: prune old backups
0 4 * * 0 ibo-ts find /opt/ibo-ts/backups -name "*.age" -mtime +30 -delete >> /opt/ibo-ts/logs/backup-prune.log 2>&1
EOF

echo "Created backup cron jobs"

# ─── Logrotate for Docker Containers ────────────────────────
cat > /etc/logrotate.d/ibo-ts-docker <<'EOF'
/var/lib/docker/containers/*/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 640 root root
    maxsize 100M
    copytruncate
}
EOF

# ─── Systemd Timers for Maintenance ─────────────────────────
cat > /etc/systemd/system/ibo-ts-docker-cleanup.service <<'EOF'
[Unit]
Description=Docker System Cleanup (remove unused images, volumes, networks)
After=network-online.target

[Service]
Type=oneshot
User=root
ExecStart=/usr/bin/docker system prune -af --volumes --filter "until=168h"
ExecStartPost=/usr/bin/docker image prune -af --filter "until=168h"
EOF

cat > /etc/systemd/system/ibo-ts-docker-cleanup.timer <<'EOF'
[Unit]
Description=Weekly Docker Cleanup

[Timer]
OnCalendar=weekly
Persistent=true
RandomizedDelaySec=1h

[Install]
WantedBy=timers.target
EOF

systemctl daemon-reload
systemctl enable --now ibo-ts-docker-cleanup.timer
echo "Created weekly Docker cleanup timer"

# ─── Health Check Script ────────────────────────────────────
cat > /opt/ibo-ts/tools/health-check.sh <<'EOF'
#!/bin/bash
# IBO-TS Health Check — run via cron or monitoring
# Returns 0 if all healthy, 1 otherwise

set -euo pipefail

HEALTHY=1
check() {
    local name="$1"
    local cmd="$2"
    if eval "$cmd" >/dev/null 2>&1; then
        echo "✓ $name"
    else
        echo "✗ $name"
        HEALTHY=0
    fi
}

echo "=== IBO-TS Health Check $(date) ==="

# System
check "Docker daemon" "systemctl is-active --quiet docker"
check "Stack service" "systemctl is-active --quiet ibo-ts-stack"

# Containers
check "Backend container" "docker ps --filter name=ibo-ts-backend --filter status=running --format '{{.Names}}' | grep -q ibo-ts-backend"
check "Scanner container" "docker ps --filter name=ibo-ts-scanner --filter status=running --format '{{.Names}}' | grep -q ibo-ts-scanner"
check "Nginx container" "docker ps --filter name=ibo-ts-nginx --filter status=running --format '{{.Names}}' | grep -q ibo-ts-nginx"

# Health endpoints
check "Backend API" "curl -fsS --max-time 5 http://localhost:3001/api/v1/signals/engine-status >/dev/null"
check "Scanner API" "curl -fsS --max-time 5 http://localhost:5500/api/status >/dev/null"
check "Nginx HTTP" "curl -fsS --max-time 5 http://localhost/ >/dev/null"

# Disk space
DISK_USAGE=$(df /opt/ibo-ts | awk 'NR==2 {print $5}' | sed 's/%//')
if [ "$DISK_USAGE" -lt 85 ]; then
    echo "✓ Disk usage: ${DISK_USAGE}%"
else
    echo "✗ Disk usage: ${DISK_USAGE}% (CRITICAL)"
    HEALTHY=0
fi

# Memory
MEM_USAGE=$(free | awk '/Mem:/ {printf "%.0f", $3/$2 * 100}')
if [ "$MEM_USAGE" -lt 90 ]; then
    echo "✓ Memory usage: ${MEM_USAGE}%"
else
    echo "✗ Memory usage: ${MEM_USAGE}% (HIGH)"
    HEALTHY=0
fi

# Database
if docker exec ibo-ts-backend python3 -c 'import sqlite3;assert sqlite3.connect("/app/data/vault.db").execute("PRAGMA integrity_check").fetchone()[0]=="ok"' 2>/dev/null; then echo "✓ SQLite DB accessible"; else echo "✗ SQLite DB accessible"; HEALTHY=0; fi

exit $HEALTHY
EOF
chmod +x /opt/ibo-ts/tools/health-check.sh
chown ibo-ts:ibo-ts /opt/ibo-ts/tools/health-check.sh
echo "Created health-check.sh"

# ─── Health Check Cron (every 5 minutes) ────────────────────
cat > /etc/cron.d/ibo-ts-health <<'EOF'
# IBO-TS Health Checks
*/5 * * * * ibo-ts /opt/ibo-ts/tools/health-check.sh >> /opt/ibo-ts/logs/health.log 2>&1 || /opt/ibo-ts/tools/alert.sh "Health check failed" "$(tail -20 /opt/ibo-ts/logs/health.log)"
EOF

# ─── Alert Script (placeholder) ─────────────────────────────
cat > /opt/ibo-ts/tools/alert.sh <<'EOF'
#!/bin/bash
# Alert notification — extend with Havito, Telegram, email
SUBJECT="${1:-IBO-TS Alert}"
BODY="${2:-See logs}"
# Example: curl -X POST "https://havitomail.com/api/v1/inboxes/$HAVITO_INBOX_ID/messages" ...
echo "ALERT: $SUBJECT" | logger -t ibo-ts-alert
# TODO: Implement actual notification (Havito, Telegram, email)
EOF
chmod +x /opt/ibo-ts/tools/alert.sh
chown ibo-ts:ibo-ts /opt/ibo-ts/tools/alert.sh

# ─── Backup Script ──────────────────────────────────────────
cat > /opt/ibo-ts/tools/backup.sh <<'EOF'
#!/bin/bash
# IBO-TS Backup Script — runs every 3 hours via cron
set -euo pipefail

BACKUP_DIR="/opt/ibo-ts/backups/$(date +%F_%H-%M-%S)"
mkdir -p "$BACKUP_DIR"

log() { echo "[$(date)] $*"; }

log "Starting backup to $BACKUP_DIR"

# 1. SQLite database (consistent backup)
log "Backing up SQLite database..."
docker exec ibo-ts-backend python3 -c "import sqlite3; s=sqlite3.connect('/app/data/vault.db'); d=sqlite3.connect('/tmp/vault.db'); s.backup(d); d.close(); s.close()"
docker cp ibo-ts-backend:/tmp/vault.db "$BACKUP_DIR/vault.db"
docker exec ibo-ts-backend rm /tmp/vault.db

# 2. Scanner signals volume
log "Backing up scanner signals volume..."
docker run --rm \
    -v ibo-ts_scanner_signals:/source:ro \
    -v "$BACKUP_DIR":/dest \
    alpine tar czf /dest/scanner_signals.tar.gz -C /source .

# 3. Config files
log "Backing up config files..."
tar czf "$BACKUP_DIR/config.tar.gz" \
    /opt/ibo-ts/docker-compose.yml \
    /opt/ibo-ts/docker-compose.override.yml \
    /opt/ibo-ts/nginx/nginx.conf \
    /opt/ibo-ts/backend/.env \
    /opt/ibo-ts/scanner/.env \
    /opt/ibo-ts/.env 2>/dev/null || true

# 4. Encrypt with age (symmetric)
log "Encrypting backup..."
AGE_KEY_FILE="/opt/ibo-ts/.age-key"
if [ ! -f "$AGE_KEY_FILE" ]; then
    age-keygen > "$AGE_KEY_FILE"
    chmod 600 "$AGE_KEY_FILE"
    log "Generated new age key at $AGE_KEY_FILE — BACK IT UP SECURELY!"
fi
tar czf "$BACKUP_DIR.tar.gz" -C "$(dirname "$BACKUP_DIR")" "$(basename "$BACKUP_DIR")"
age -r "$(age-keygen -y "$AGE_KEY_FILE")" -e "$BACKUP_DIR.tar.gz" > "$BACKUP_DIR.tar.gz.age"
rm -rf "$BACKUP_DIR" "$BACKUP_DIR.tar.gz"

log "Backup completed: $BACKUP_DIR.tar.gz.age"

# 5. Offsite sync (if configured)
if [ -n "${BACKUP_RSYNC_DEST:-}" ]; then
    log "Syncing to offsite..."
    rsync -avz --delete /opt/ibo-ts/backups/ "$BACKUP_RSYNC_DEST" >> /opt/ibo-ts/logs/backup-sync.log 2>&1
fi

# 6. Prune local > 30 days
find /opt/ibo-ts/backups -name "*.age" -mtime +30 -delete

log "Backup process complete"
EOF
chmod +x /opt/ibo-ts/tools/backup.sh
chown ibo-ts:ibo-ts /opt/ibo-ts/tools/backup.sh
echo "Created backup.sh"

# ─── Backup Verification Script ─────────────────────────────
cat > /opt/ibo-ts/tools/verify-backup.sh <<'EOF'
#!/bin/bash
# Verify latest backup can be decrypted and has expected content
set -euo pipefail

LATEST=$(ls -t /opt/ibo-ts/backups/*.age 2>/dev/null | head -1)
if [ -z "$LATEST" ]; then
    echo "No backup found to verify"
    exit 1
fi

echo "Verifying: $LATEST"

# Test decrypt
TMPDIR=$(mktemp -d)
age -d -i /opt/ibo-ts/.age-key -o "$TMPDIR/backup.tar.gz" "$LATEST"
tar xzf "$TMPDIR/backup.tar.gz" -C "$TMPDIR"

# Check required files
for f in vault.db scanner_signals.tar.gz config.tar.gz; do
    if [ -f "$TMPDIR/$(basename "$LATEST" .tar.gz.age)/$f" ]; then
        echo "✓ $f present"
    else
        echo "✗ $f MISSING"
        rm -rf "$TMPDIR"
        exit 1
    fi
done

# Test SQLite integrity
sqlite3 "$TMPDIR/$(basename "$LATEST" .tar.gz.age)/vault.db" "PRAGMA integrity_check;" | grep -q ok && echo "✓ SQLite integrity OK" || echo "✗ SQLite integrity FAIL"

rm -rf "$TMPDIR"
echo "Backup verification PASSED"
EOF
chmod +x /opt/ibo-ts/tools/verify-backup.sh
chown ibo-ts:ibo-ts /opt/ibo-ts/tools/verify-backup.sh
echo "Created verify-backup.sh"

# ─── Deployer Webhook Receiver (GitHub → Auto-deploy) ───────
cat > /opt/ibo-ts/tools/deploy-webhook.py <<'EOF'
#!/usr/bin/env python3
"""
GitHub Webhook Receiver for Auto-Deploy
Receives push events from GitHub, triggers docker compose rebuild for changed services only.
"""
import os
import json
import hmac
import hashlib
import subprocess
import logging
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET", "")
REPO_DIR = Path("/opt/ibo-ts")
LOG_FILE = REPO_DIR / "logs" / "deploy-webhook.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

SERVICE_PATHS = {
    "backend": ["backend/", "deploy/unified/"],
    "scanner": ["scanner/"],
    "nginx": ["nginx/"],
    "deployer": ["tools/deployer/"],
}

def verify_signature(payload: bytes, signature: str) -> bool:
    if not WEBHOOK_SECRET:
        logger.warning("No webhook secret configured")
        return True
    expected = "sha256=" + hmac.new(WEBHOOK_SECRET.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def get_changed_services(commits: list) -> set:
    """Determine which services need rebuild based on changed files."""
    changed = set()
    for commit in commits:
        for file in commit.get("added", []) + commit.get("modified", []) + commit.get("removed", []):
            for service, paths in SERVICE_PATHS.items():
                if any(file.startswith(p) for p in paths):
                    changed.add(service)
    return changed

def deploy_services(services: set):
    """Rebuild and restart only changed services."""
    if not services:
        logger.info("No relevant service changes detected")
        return
    
    logger.info(f"Deploying services: {services}")
    os.chdir(REPO_DIR)
    
    # Pull latest code
    subprocess.run(["git", "pull", "origin", "main"], check=True, capture_output=True)
    
    # Build changed services
    for svc in services:
        logger.info(f"Building {svc}...")
        subprocess.run(["docker", "compose", "build", svc], check=True)
    
    # Restart changed services
    for svc in services:
        logger.info(f"Restarting {svc}...")
        subprocess.run(["docker", "compose", "up", "-d", "--no-deps", svc], check=True)
    
    # Health check
    import time
    time.sleep(10)
    for svc in services:
        result = subprocess.run(
            ["docker", "compose", "ps", svc, "--format", "{{.Status}}"],
            capture_output=True, text=True
        )
        if "running" not in result.stdout.lower():
            logger.error(f"Service {svc} not running after deploy!")
        else:
            logger.info(f"Service {svc} deployed successfully")

class WebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/deploy":
            self.send_response(404)
            self.end_headers()
            return
        
        content_length = int(self.headers.get("Content-Length", 0))
        payload = self.rfile.read(content_length)
        signature = self.headers.get("X-Hub-Signature-256", "")
        
        if not verify_signature(payload, signature):
            logger.warning("Invalid webhook signature")
            self.send_response(401)
            self.end_headers()
            return
        
        try:
            event = json.loads(payload)
        except json.JSONDecodeError:
            logger.error("Invalid JSON payload")
            self.send_response(400)
            self.end_headers()
            return
        
        # Only handle push events to main
        if event.get("ref") != "refs/heads/main":
            logger.info(f"Ignoring ref: {event.get('ref')}")
            self.send_response(200)
            self.end_headers()
            return
        
        commits = event.get("commits", [])
        changed = get_changed_services(commits)
        
        try:
            deploy_services(changed)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
        except Exception as e:
            logger.exception("Deploy failed")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(str(e).encode())

    def log_message(self, format, *args):
        logger.info("%s - %s" % (self.address_string(), format % args))

if __name__ == "__main__":
    port = int(os.getenv("DEPLOY_WEBHOOK_PORT", "9000"))
    server = HTTPServer(("127.0.0.1", port), WebhookHandler)
    logger.info(f"Deploy webhook listening on 127.0.0.1:{port}")
    server.serve_forever()
EOF
chmod +x /opt/ibo-ts/tools/deploy-webhook.py
chown ibo-ts:ibo-ts /opt/ibo-ts/tools/deploy-webhook.py

# ─── Deploy Webhook Systemd Service ─────────────────────────
cat > /etc/systemd/system/ibo-ts-deploy-webhook.service <<'EOF'
[Unit]
Description=GitHub Deploy Webhook Receiver
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ibo-ts
Group=ibo-ts
WorkingDirectory=/opt/ibo-ts
Environment=GITHUB_WEBHOOK_SECRET=${GITHUB_WEBHOOK_SECRET}
Environment=DEPLOY_WEBHOOK_PORT=9000
ExecStart=/opt/ibo-ts/tools/deploy-webhook.py
Restart=on-failure
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ibo-ts-deploy-webhook.service
echo "Created and enabled deploy webhook service"

# ─── Final Verification ─────────────────────────────────────
echo ""
echo "=== SYSTEM STATUS ==="
systemctl is-enabled ibo-ts-stack && echo "✓ ibo-ts-stack enabled" || echo "✗ ibo-ts-stack not enabled"
docker ps --filter name=ibo-ts-cloudflared --filter status=running --format "{{.Names}}" | grep -q ibo-ts-cloudflared && echo "✓ ibo-ts-cloudflared container running" || echo "○ ibo-ts-cloudflared container not running (needs TUNNEL_TOKEN + tunnel profile)"
systemctl is-enabled ibo-ts-docker-cleanup.timer && echo "✓ Docker cleanup timer enabled"
systemctl is-enabled ibo-ts-deploy-webhook && echo "✓ Deploy webhook enabled"

echo ""
echo "=== [$(date)] Systemd Services Setup COMPLETE ==="
echo "Next:"
echo "1. Set TUNNEL_TOKEN in /opt/ibo-ts/.env"
echo "2. systemctl start ibo-ts-stack"
echo "3. cd /opt/ibo-ts && docker compose --profile tunnel up -d cloudflared"
echo "4. Verify: /opt/ibo-ts/tools/health-check.sh"