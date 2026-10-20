#!/usr/bin/env bash
# IBO-TS auto-deployer — polls origin/main and restarts ONLY what changed.
# Never rebuilds the whole stack: each component maps to one service.
set -uo pipefail

cd /repo || exit 1
POLL="${DEPLOY_POLL_SECONDS:-30}"
LOCK="${GIT_LOCK:-/repo/.deployer.lock}"

git config --global --add safe.directory /repo >/dev/null 2>&1 || true
git config --global advice.detachedHead false >/dev/null 2>&1 || true

# shellcheck source=../libdeploy.sh
. /repo/tools/libdeploy.sh

log() { echo "[deployer] $(date -u +%H:%M:%S) $*"; }

# ── one deploy pass inside the shared lock ─────────────────────
deploy_pass() {
    (
        flock -x 200

        local before after
        before="$(git rev-parse HEAD 2>/dev/null || echo none)"

        if git fetch --quiet origin main 2>/dev/null; then
            local remote
            remote="$(git rev-parse origin/main 2>/dev/null || echo none)"
            if [ "$before" != "$remote" ]; then
                log "git: $(echo "$before" | cut -c1-7) -> $(echo "$remote" | cut -c1-7) — syncing"
                git stash push --include-untracked --quiet -m "deployer" 2>/dev/null || true
                git reset --hard --quiet origin/main || { log "ERROR: reset failed"; exit 1; }
            fi
        else
            log "git fetch failed (offline?) — skipping sync"
        fi

        if ! ibohash_state_exists; then
            log "state empty — initializing (no deploy)"
            ibohash_sync
            exit 0
        fi

        local changed
        changed="$(ibohash_changed | tr '\n' ' ')"
        if [ -z "$changed" ]; then
            exit 0
        fi
        log "changed: $changed"

        local rebuild_backend=false rebuild_scanner=false
        local rec_backend=false rec_scanner=false rec_nginx=false rec_tunnel=false
        local up_compose=false rec_deployer=false

        local c
        for c in $changed; do
            case "$c" in
                backend)  rebuild_backend=true; rec_backend=true ;;
                scanner)  rebuild_scanner=true; rec_scanner=true ;;
                nginx)    rec_nginx=true ;;
                nginxssl) rec_nginx=true ;;
                rootenv)  rec_tunnel=true ;;
                compose)  up_compose=true ;;
                tools)    rec_deployer=true ;;
            esac
        done

        # Order: dependants last (nginx keeps serving via dynamic resolver).
        if $rebuild_backend; then
            log "deploy: BUILD+RECREATE backend"
            docker compose up -d --build --force-recreate backend || log "ERROR backend deploy"
        elif $rec_backend; then
            log "deploy: RECREATE backend (env)"
            docker compose up -d --force-recreate backend || log "ERROR backend recreate"
        fi

        if $rebuild_scanner; then
            log "deploy: BUILD+RECREATE scanner"
            docker compose up -d --build --force-recreate scanner || log "ERROR scanner deploy"
        elif $rec_scanner; then
            log "deploy: RECREATE scanner (env/config)"
            docker compose up -d --force-recreate scanner || log "ERROR scanner recreate"
        fi

        if $rec_nginx; then
            log "deploy: RECREATE nginx"
            docker compose up -d --force-recreate nginx || log "ERROR nginx recreate"
        fi

        if $up_compose; then
            log "deploy: APPLY docker-compose.yml"
            docker compose up -d || log "ERROR compose up"
        fi

        if $rec_tunnel && docker ps -a --format '{{.Names}}' | grep -qx ibo-ts-cloudflared; then
            log "deploy: RECREATE cloudflared (root .env changed)"
            docker compose --profile tunnel up -d --force-recreate cloudflared || log "ERROR cloudflared"
        fi

        ibohash_sync

        if $rec_deployer; then
            log "deploy: RECREATE deployer (self-update) — exiting for restart"
            docker compose up -d --build --force-recreate deployer >/dev/null 2>&1 || true
            exit 42
        fi
        exit 0
    ) 200>>"$LOCK"
}

log "watching origin/main every ${POLL}s (project: ${COMPOSE_PROJECT_NAME:-?})"
while true; do
    rc=0
    deploy_pass || rc=$?
    if [ "$rc" = "42" ]; then
        log "self-recreating — container will restart with new code"
        exit 0
    fi
    sleep "$POLL"
done
