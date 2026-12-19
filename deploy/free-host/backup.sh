#!/usr/bin/env bash
# Daily Postgres backup, keeps the last 14. Add to cron:  0 3 * * * /home/ubuntu/IBO-TS/deploy/free-host/backup.sh
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p backups
docker compose exec -T db pg_dump -U ibots ibots | gzip > "backups/ibots_$(date +%F_%H%M).sql.gz"
ls -1t backups/ibots_*.sql.gz | tail -n +15 | xargs -r rm --
echo "backup ok"
