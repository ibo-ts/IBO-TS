#!/bin/bash
# ==============================================================
# IBO-TS VPS Provisioning — Master Orchestrator
# Runs all steps in sequence with verification between each
# Usage: sudo ./run-all.sh [step]
#   step = base|code|services|monitoring|panel|dns|all (default: all)
# ==============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="/var/log"
STEP="${1:-all}"

banner() {
    echo ""
    echo "╔══════════════════════════════════════════════════════════════╗"
    printf "║ %-60s ║\n" "$1"
    echo "╚══════════════════════════════════════════════════════════════╝"
}

require_root() {
    if [ "$(id -u)" -ne 0 ]; then
        echo "❌ Must run as root (sudo $0 $*)"
        exit 1
    fi
}

run_step() {
    local name="$1"
    local script="$2"
    local user="${3:-root}"
    banner "STEP: $name"
    if [ ! -x "$script" ]; then
        chmod +x "$script"
    fi
    if [ "$user" = "ibo-ts" ]; then
        sudo -u ibo-ts -H GIT_TOKEN="${GIT_TOKEN:-}" bash "$script"
    else
        bash "$script"
    fi
    echo "✓ $name complete"
}

case "$STEP" in
    base)
        require_root
        run_step "Base Setup (user, SSH, firewall, docker)" "$SCRIPT_DIR/01-base-setup.sh"
        ;;
    code)
        require_root
        : "${GIT_TOKEN:?GIT_TOKEN is required for a private repository clone}"
        run_step "Code Deployment (clone, env, build)" "$SCRIPT_DIR/02-deploy-code.sh" ibo-ts
        ;;
    services)
        require_root
        run_step "Systemd Services (stack, backups, webhook)" "$SCRIPT_DIR/03-services-systemd.sh"
        ;;
    monitoring)
        require_root
        run_step "Monitoring Stack (Prometheus, Grafana, Loki)" "$SCRIPT_DIR/04-monitoring.sh"
        ;;
    panel)
        require_root
        run_step "Management Panel (FastAPI admin UI)" "$SCRIPT_DIR/05-panel.sh"
        ;;
    dns)
        require_root
        : "${CF_API_TOKEN:?CF_API_TOKEN is required}"
        : "${CF_ZONE_ID:?CF_ZONE_ID is required}"
        : "${CF_ACCOUNT_ID:?CF_ACCOUNT_ID is required}"
        run_step "DNS Cutover (Cloudflare → VPS tunnel)" "$SCRIPT_DIR/06-dns-cutover.sh"
        ;;
    all)
        require_root
        run_step "Base Setup" "$SCRIPT_DIR/01-base-setup.sh"
        : "${GIT_TOKEN:?GIT_TOKEN is required for a private repository clone}"
        run_step "Code Deployment" "$SCRIPT_DIR/02-deploy-code.sh" ibo-ts
        run_step "Systemd Services" "$SCRIPT_DIR/03-services-systemd.sh"
        run_step "Monitoring Stack" "$SCRIPT_DIR/04-monitoring.sh"
        run_step "Management Panel" "$SCRIPT_DIR/05-panel.sh"

        banner "STARTING STACK"
        systemctl start ibo-ts-stack.service
        systemctl start ibo-ts-monitoring.service
        systemctl start ibo-ts-panel.service
        sleep 20

        banner "HEALTH CHECK"
        /opt/ibo-ts/tools/health-check.sh || true

        echo ""
        echo "═══════════════════════════════════════════════════════════════"
        echo "✅ PROVISIONING COMPLETE"
        echo "═══════════════════════════════════════════════════════════════"
        echo "Next steps:"
        echo "  1. Set TUNNEL_TOKEN in /opt/ibo-ts/.env"
        echo "  2. cd /opt/ibo-ts && docker compose --profile tunnel up -d cloudflared"
        echo "  3. Run: sudo $0 dns   (after tunnel is connected; needs CF_API_TOKEN, CF_ZONE_ID, CF_ACCOUNT_ID)"
        echo "  4. Access panel: http://localhost:8080 (creds in /opt/ibo-ts/.env)"
        ;;
    *)
        echo "Usage: $0 [base|code|services|monitoring|panel|dns|all]"
        exit 1
        ;;
esac
