#!/usr/bin/env bash
# ==============================================================
# IBO-TS ctl — surgical service control.
# Touching ONE part never cycles the rest of the platform:
#   nginx re-resolves backend/scanner via Docker DNS (no restarts needed)
#   backend/scanner restarts leave nginx + tunnel untouched
#   cloudflared restart only blips the public edge (530) briefly
# Usage:
#   tools/ctl.sh status
#   tools/ctl.sh restart|stop|start|off|on|rebuild <service>
#   tools/ctl.sh logs <service> [lines]
#   tools/ctl.sh up | down | test [level] | backup | deploy-now
# Services: backend scanner nginx cloudflared deployer symbolsync backup selftest
# ==============================================================
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

LOCK="${LOCK:-$PWD/.deployer.lock}"
VALID="backend scanner nginx cloudflared deployer symbolsync backup selftest"
cmd="${1:-status}"; arg="${2:-}"; arg2="${3:-}"

# Profiled one-shot services need their profile enabled for ANY compose op.
case " backup selftest " in *" $arg "*) export COMPOSE_PROFILES=tools ;; esac

locked() { flock -x "$LOCK" "$@"; }

svc_ok() {
    case " $VALID " in *" $arg "*) return 0 ;; esac
    echo "unknown service '$arg' — valid: $VALID"; exit 2
}

svc_exists() { docker ps -a --format '{{.Names}}' | grep -q "^ibo-ts-$arg$"; }

case "$cmd" in
    status)
        echo "── containers ──────────────────────────────"
        docker ps --filter 'name=ibo-ts' --format '  {{.Names}}  {{.Status}}'
        echo "── compose ─────────────────────────────────"
        docker compose ps --format '  {{.Service}}  {{.State}}  {{.Health}}' 2>/dev/null
        echo "── public edge ─────────────────────────────"
        printf '  site: %s\n' "$(curl -s -o /dev/null -m 8 -w '%{http_code}' https://ibo-ts.com/ || echo ERR)"
        printf '  api : %s\n' "$(curl -s -o /dev/null -m 8 -w '%{http_code}' https://ibo-ts.com/api/v1/subscriptions/plans || echo ERR)"
        printf '  scanner: %s\n' "$(curl -s -m 5 http://localhost:5500/api/status 2>/dev/null | head -c 120 || echo ERR)"
        ;;

    restart|rebuild)
        svc_ok; svc_exists || { echo "container ibo-ts-$arg does not exist"; exit 1; }
        if [ "$cmd" = "rebuild" ]; then
            echo "rebuilding + restarting ONLY '$arg' ..."
            locked docker compose up -d --build --force-recreate "$arg"
        else
            echo "restarting ONLY '$arg' ..."
            locked docker compose restart "$arg"
        fi
        sleep 3; docker ps --filter "name=ibo-ts-$arg" --format '  {{.Names}}  {{.Status}}'
        ;;

    stop|off)
        svc_ok; echo "stopping ONLY '$arg' (rest stays up) ..."
        locked docker compose stop "$arg"
        ;;

    start|on)
        svc_ok
        case " backup selftest " in *" $arg "*) export COMPOSE_PROFILES=tools ;; esac
        echo "starting ONLY '$arg' ..."
        locked docker compose start "$arg" 2>/dev/null || locked docker compose up -d "$arg"
        ;;

    down)
        echo "stopping the whole stack (profiles excluded) ..."
        locked docker compose --profile tunnel down
        ;;

    up)
        echo "bringing the stack up ..."
        locked docker compose --profile tunnel up -d
        ;;

    logs)
        svc_ok
        docker logs -f --tail "${arg2:-100}" "ibo-ts-$arg"
        ;;

    test)
        export COMPOSE_PROFILES=tools
        if [ -n "$arg" ]; then
            locked docker compose run --rm selftest python3 tools/run_tests.py --level "$arg"
        else
            locked docker compose run --rm selftest python3 tools/run_tests.py
        fi
        ;;

    backup)
        export COMPOSE_PROFILES=tools
        locked docker compose run --rm backup python3 tools/backup_sources.py
        ;;

    deploy-now)
        echo "syncing git + triggering an immediate deployer pass ..."
        flock -x "$LOCK" bash -c 'git fetch --quiet origin main && git reset --hard --quiet origin/main || true'
        docker restart ibo-ts-deployer >/dev/null && echo "deployer restarted (diff+apply starts now)"
        ;;

    *)
        sed -n '2,20p' "$0"; exit 2 ;;
esac
