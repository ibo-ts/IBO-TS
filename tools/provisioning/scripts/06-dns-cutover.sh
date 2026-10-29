#!/bin/bash
# ==============================================================
# IBO-TS VPS Provisioning — Step 6: DNS Cutover & Final Verification
# Run as root after 05-panel.sh — ONLY when the VPS is fully healthy.
#
# Required environment:
#   CF_API_TOKEN   Cloudflare API token with Zone:DNS:Edit and
#                  Account:Cloudflare Tunnel:Read
#   CF_ZONE_ID     Zone ID for ibo-ts.com
#   CF_ACCOUNT_ID  Cloudflare account ID
# Optional:
#   TUNNEL_NAME    Tunnel name (default: ibo-ts-vps)
#   CUTOVER=1      Skip the interactive confirmation (non-interactive runs)
# ==============================================================
set -euo pipefail

LOG_FILE="/var/log/ibo-ts-provision-06.log"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "=== [$(date)] Starting DNS Cutover & Final Verification ==="

DOMAIN="ibo-ts.com"
TUNNEL_NAME="${TUNNEL_NAME:-ibo-ts-vps}"
API="https://api.cloudflare.com/client/v4"

: "${CF_API_TOKEN:?CF_API_TOKEN is required}"
: "${CF_ZONE_ID:?CF_ZONE_ID is required}"
: "${CF_ACCOUNT_ID:?CF_ACCOUNT_ID is required}"

cf_api() {
    local method="$1" path="$2" data="${3:-}"
    if [ -n "$data" ]; then
        curl -fsS -X "$method" "$API$path" \
            -H "Authorization: Bearer $CF_API_TOKEN" \
            -H "Content-Type: application/json" \
            --data "$data"
    else
        curl -fsS -X "$method" "$API$path" \
            -H "Authorization: Bearer $CF_API_TOKEN"
    fi
}

# ─── Pre-flight checks ──────────────────────────────────────
echo "── Pre-flight checks ──"

fail=0
check() {
    if eval "$2" >/dev/null 2>&1; then
        echo "✓ $1"
    else
        echo "✗ $1"
        fail=1
    fi
}

check "Backend healthy" "curl -fsS --max-time 5 http://localhost:3001/api/v1/signals/engine-status"
check "Scanner healthy" "curl -fsS --max-time 5 http://localhost:5500/api/status"
check "Nginx healthy" "curl -fsS --max-time 5 http://localhost/ -H 'Host: ibo-ts.com'"
check "Panel healthy" "curl -fsS --max-time 5 http://localhost:8080/healthz"
check "DB integrity" "docker exec ibo-ts-backend python3 -c 'import sqlite3;assert sqlite3.connect(\"/app/data/vault.db\").execute(\"PRAGMA integrity_check\").fetchone()[0]==\"ok\"'"
check "Latest backup < 24h" "find /opt/ibo-ts/backups -name '*.age' -mtime -1 | grep -q ."
check "TUNNEL_TOKEN set" "grep -q '^TUNNEL_TOKEN=.' /opt/ibo-ts/.env"
check "Cloudflared container running" "docker ps --filter name=ibo-ts-cloudflared --filter status=running --format '{{.Names}}' | grep -q ibo-ts-cloudflared"

if [ "$fail" -ne 0 ]; then
    echo ""
    echo "❌ PRE-FLIGHT CHECKS FAILED — DNS cutover ABORTED"
    echo "Fix the failures above, then re-run this script."
    exit 1
fi
echo "✅ All pre-flight checks passed"

# ─── Discover the tunnel ────────────────────────────────────
echo ""
echo "── Tunnel lookup ──"
TUNNEL_JSON=$(cf_api GET "/accounts/$CF_ACCOUNT_ID/cfd_tunnel?is_deleted=false&name=$TUNNEL_NAME")
TUNNEL_ID=$(printf '%s' "$TUNNEL_JSON" | python3 -c '
import json, sys
d = json.load(sys.stdin)
for t in d.get("result", []):
    if t.get("name") == sys.argv[1]:
        print(t["id"]); break
' "$TUNNEL_NAME")

if [ -z "$TUNNEL_ID" ]; then
    echo "❌ Tunnel '$TUNNEL_NAME' not found in account $CF_ACCOUNT_ID"
    exit 1
fi
TARGET="$TUNNEL_ID.cfargotunnel.com"
echo "Tunnel: $TUNNEL_NAME ($TUNNEL_ID)"
echo "Target: $TARGET"

STATUS=$(cf_api GET "/accounts/$CF_ACCOUNT_ID/cfd_tunnel/$TUNNEL_ID" | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["status"])')
CONNS=$(cf_api GET "/accounts/$CF_ACCOUNT_ID/cfd_tunnel/$TUNNEL_ID" | python3 -c 'import json,sys; print(len(json.load(sys.stdin)["result"].get("connections") or []))')
echo "Tunnel status: $STATUS, active connections: $CONNS"
if [ "$STATUS" != "healthy" ] || [ "$CONNS" -lt 1 ]; then
    echo "❌ Tunnel is not healthy — DNS cutover ABORTED (would blackhole the site)"
    exit 1
fi

# ─── Confirm ────────────────────────────────────────────────
echo ""
echo "── DNS Cutover ──"
echo "This will point $DOMAIN, www.$DOMAIN, scanner.$DOMAIN and monitor.$DOMAIN"
echo "at the VPS tunnel ($TARGET). Existing CNAME targets are saved for rollback."
if [ "${CUTOVER:-0}" != "1" ]; then
    read -r -p "Type 'CUTOVER' to proceed: " CONFIRM
    if [ "$CONFIRM" != "CUTOVER" ]; then
        echo "Aborted by operator."
        exit 0
    fi
fi

# ─── Snapshot current DNS + apply ───────────────────────────
RECORDS_JSON=$(cf_api GET "/zones/$CF_ZONE_ID/dns_records?per_page=100")
ROLLBACK_FILE="/opt/ibo-ts/backups/dns-rollback-$(date +%Y%m%d-%H%M%S).json"
printf '%s' "$RECORDS_JSON" | python3 -c '
import json, sys
d = json.load(sys.stdin)
keep = {"ibo-ts.com", "www.ibo-ts.com", "scanner.ibo-ts.com", "monitor.ibo-ts.com"}
out = [r for r in d.get("result", []) if r["name"] in keep]
print(json.dumps(out, indent=2))
' > "$ROLLBACK_FILE"
chmod 600 "$ROLLBACK_FILE"
echo "Rollback snapshot: $ROLLBACK_FILE"

apply_record() {
    local name="$1" record_id="$2"
    local res
    if [ -n "$record_id" ]; then
        res=$(cf_api PATCH "/zones/$CF_ZONE_ID/dns_records/$record_id" \
            "{\"content\":\"$TARGET\",\"proxied\":true}")
    else
        res=$(cf_api POST "/zones/$CF_ZONE_ID/dns_records" \
            "{\"type\":\"CNAME\",\"name\":\"$name\",\"content\":\"$TARGET\",\"proxied\":true}")
    fi
    printf '%s' "$res" | python3 -c '
import json, sys
d = json.load(sys.stdin)
print("OK" if d.get("success") else f"ERROR: {d.get(\"errors\")}")
'
}

for NAME in "$DOMAIN" "www.$DOMAIN" "scanner.$DOMAIN" "monitor.$DOMAIN"; do
    RID=$(printf '%s' "$RECORDS_JSON" | python3 -c '
import json, sys
d = json.load(sys.stdin)
for r in d.get("result", []):
    if r["name"] == sys.argv[1] and r["type"] == "CNAME":
        print(r["id"]); break
' "$NAME")
    printf '%-28s ' "$NAME"
    apply_record "$NAME" "$RID"
done

# ─── Post-cutover verification ──────────────────────────────
echo ""
echo "── Post-cutover verification (waiting 45s for propagation) ──"
sleep 45

ok=0
for i in $(seq 1 10); do
    code=$(curl -s -m 15 -o /dev/null -w '%{http_code}' "https://$DOMAIN/" || true)
    echo "attempt $i: https://$DOMAIN/ → $code"
    if [ "$code" = "200" ]; then ok=1; break; fi
    sleep 15
done

echo ""
echo "── Public endpoint verification ──"
for url in \
    "https://$DOMAIN/" \
    "https://$DOMAIN/api/v1/signals/engine-status" \
    "https://$DOMAIN/api/v1/subscriptions/plans" \
    "https://monitor.$DOMAIN/healthz" ; do
    code=$(curl -s -m 20 -o /dev/null -w '%{http_code}' "$url" || true)
    printf '%-55s %s\n' "$url" "$code"
    [ "$code" = "200" ] || ok=0
done

echo ""
if [ "$ok" = "1" ]; then
    echo "=== [$(date)] DNS Cutover & Verification COMPLETE ==="
else
    echo "⚠ Cutover applied but some endpoints are not 200 yet."
    echo "  Rollback snapshot: $ROLLBACK_FILE"
fi
echo "Rollback: re-apply the CNAME contents from $ROLLBACK_FILE via the Cloudflare API/dashboard."
