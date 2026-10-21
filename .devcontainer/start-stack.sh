#!/usr/bin/env bash
# Runs automatically on every Codespace start (devcontainer postStartCommand).
set -u
cd "$(dirname "$0")/.."

# Host python (used by logo-fetch / asset scripts run via remote-cmd + keep-alive).
# Idempotent; best-effort so a transient apt issue never blocks boot.
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'import PIL' 2>/dev/null; then
    echo "[start-stack] Installing python3 + Pillow..."
    apt-get update -qq >/dev/null 2>&1 || true
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3 python3-pil >/dev/null 2>&1 || true
fi

# Keep the live Codespace working tree in sync with the repository on every start.
if [ -d .git ]; then
    if git fetch --quiet origin main 2>/dev/null; then
        git stash push --include-untracked --quiet -m "autosync" 2>/dev/null || true
        git merge --ff-only --quiet origin/main 2>/dev/null || git reset --hard --quiet origin/main || true
    else
        echo "[start-stack] git sync skipped (offline)."
    fi
fi

# ── Restore production state from the live-state branch (single-commit
#    state.tar.gz force-pushed every 180s by Render). Newer-wins heuristic:
#    if the snapshot is newer than the local DB (cold-standby failover), it
#    replaces local state; if the local dev DB is newer, it is kept.
STATE_RESTORE_DIR=""
restore_live_state() {
    git fetch --quiet origin live-state 2>/dev/null || { echo "[start-stack] live-state fetch skipped (offline)"; return 0; }
    git show FETCH_HEAD:state.tar.gz > /tmp/state.tar.gz 2>/dev/null || return 0
    tar -tzf /tmp/state.tar.gz >/dev/null 2>&1 || { echo "[start-stack] live-state archive unready/unreadable — skip"; return 0; }
    local snap_epoch local_epoch
    snap_epoch=$(git show -s --format=%ct FETCH_HEAD 2>/dev/null || echo 0)
    if [ -f data/vault.db ]; then
        local_epoch=$(stat -c %Y data/vault.db)
        if [ "$local_epoch" -ge "$snap_epoch" ]; then
            echo "[start-stack] local DB newer than live-state snapshot — keeping local"
            return 0
        fi
        echo "[start-stack] live-state snapshot newer — restoring production state"
    else
        echo "[start-stack] no local DB — restoring production state"
    fi
    rm -rf /tmp/ibo-restore
    mkdir -p /tmp/ibo-restore data scanner_data
    if ! tar -xzf /tmp/state.tar.gz -C /tmp/ibo-restore; then
        echo "[start-stack] live-state extract FAILED — keeping local state"
        return 0
    fi
    [ -f /tmp/ibo-restore/data/vault.db ] && cp -f /tmp/ibo-restore/data/vault.db data/vault.db
    [ -d /tmp/ibo-restore/scanner_data ] && cp -rf /tmp/ibo-restore/scanner_data/. scanner_data/ 2>/dev/null || true
    STATE_RESTORE_DIR="/tmp/ibo-restore/scanner_data"
    echo "[start-stack] state restored (vault.db + scanner files)"
}
restore_live_state

# Tunnel token comes from a Codespaces secret (env var), never stored in git.
# Preserve every other key in root .env (backup tokens etc. live there too).
if [ -n "${TUNNEL_TOKEN:-}" ]; then
    touch .env
    if grep -q '^TUNNEL_TOKEN=' .env; then
        sed -i "s|^TUNNEL_TOKEN=.*|TUNNEL_TOKEN=${TUNNEL_TOKEN}|" .env
    else
        printf 'TUNNEL_TOKEN=%s\n' "$TUNNEL_TOKEN" >> .env
    fi
fi

# ── Per-component state: record the tree as deployed BEFORE containers come
#    up, so the deployer (started by this very up) sees zero diff instead of
#    duplicating the boot deploy. Only a component whose files change later
#    gets rebuilt/restarted — never the whole stack.
. tools/libdeploy.sh
ibohash_sync

# Wait for the docker-in-docker daemon to become ready (max ~2 min).
for _ in $(seq 1 60); do
    docker info >/dev/null 2>&1 && break
    sleep 2
done
if ! docker info >/dev/null 2>&1; then
    echo "[start-stack] Docker daemon not available; skipping."
    exit 0
fi

# ── Recreate containers whose single-file bind mounts changed on disk ──────
# git replaces files with a new inode, but a file bind-mount stays pinned to
# the inode the container was created with — so `compose up -d` alone would
# keep serving the stale copy (this previously left nginx serving the old
# 301-to-HTTPS config). Compare checksums and force-recreate when needed.
mkdir -p .cfgstate
recreate_if_changed() {
    local service="$1" container="$2" file="$3"
    [ -f "$file" ] || return 0
    local cur prev
    cur="$(md5sum "$file" | cut -d' ' -f1)"
    prev="$(cat ".cfgstate/$container.md5" 2>/dev/null || true)"
    if [ "$cur" != "$prev" ]; then
        if docker ps -a --format '{{.Names}}' | grep -qx "$container"; then
            echo "[start-stack] $file changed — recreating $container..."
            docker compose up -d --force-recreate "$service" || true
        fi
        printf '%s\n' "$cur" > ".cfgstate/$container.md5"
    fi
}
recreate_if_changed nginx ibo-ts-nginx nginx/nginx.conf
recreate_if_changed scanner ibo-ts-scanner scanner/smart_analyzer_config.json

if [ ! -f backend/.env ] || [ ! -f scanner/.env ]; then
    echo "[start-stack] First run — full setup..."
    bash setup.sh --http
else
    echo "[start-stack] Starting containers..."
    docker compose up -d --build
fi

if [ -n "${TUNNEL_TOKEN:-}" ]; then
    echo "[start-stack] Starting Cloudflare tunnel..."
    docker compose --profile tunnel up -d
fi

# Scanner journal lives in the named volume (mounted at /app/data in the
# scanner container) — push the restored files in after the stack is running.
if [ -n "$STATE_RESTORE_DIR" ] && [ -d "$STATE_RESTORE_DIR" ]; then
    for _ in $(seq 1 30); do
        docker ps --format '{{.Names}}' | grep -qx ibo-ts-scanner && break
        sleep 2
    done
    if docker ps --format '{{.Names}}' | grep -qx ibo-ts-scanner; then
        tar -C "$STATE_RESTORE_DIR" -cf - . 2>/dev/null \
            | docker exec -i ibo-ts-scanner tar -xf - -C /app/data 2>/dev/null \
            && echo "[start-stack] scanner journal injected into volume" \
            || echo "[start-stack] WARNING: scanner journal injection failed"
    fi
fi

echo "[start-stack] Ready. Surgical control: tools/ctl.sh status|restart <svc>|test|backup"
