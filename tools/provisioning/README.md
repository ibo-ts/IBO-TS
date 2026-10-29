# IBO-TS VPS Provisioning Toolkit

Reproducible provisioning for the production VPS (`104.237.250.113`) that runs
the full IBO-TS stack behind a Cloudflare Tunnel.

## Target architecture

```
Internet
   │  HTTPS (TLS terminated at Cloudflare edge)
   ▼
Cloudflare DNS  ──►  Cloudflare Tunnel (ibo-ts-vps)
                          │  plain HTTP inside Docker network
                          ▼
                    ibo-ts-nginx :80
                    ├── /            → backend :3001
                    ├── /api/*       → backend :3001
                    └── scanner.*    → scanner :5500

monitor.ibo-ts.com ──► tunnel ──► ibo-ts-panel :8080 (FastAPI admin UI)

Observability (host ports, localhost only): Prometheus 9090,
Grafana 3000, Loki 3100, Alertmanager 9093, cadvisor 8081,
node-exporter (host network).
```

TLS terminates at Cloudflare, so the origin nginx is HTTP-only. There is **no
host nginx and no certbot** on the VPS — the containerized nginx owns port 80.

## Prerequisites

- Fresh Ubuntu 24.04/26.04 VPS, root SSH access.
- A GitHub PAT with read access to the repository (`GIT_TOKEN`).
- A Cloudflare API token with `Zone:DNS:Edit` + `Account:Cloudflare Tunnel:Read`
  (`CF_API_TOKEN`), plus the zone and account IDs.
- The Cloudflare Tunnel created and its token available (`TUNNEL_TOKEN`).

## Run order

```bash
# 1) Base hardening (root)
sudo bash scripts/01-base-setup.sh

# 2) Code + env + images (as ibo-ts; private repo)
sudo -u ibo-ts -H GIT_TOKEN=... bash scripts/02-deploy-code.sh

# 3) systemd units, cron, backup/health scripts (root)
sudo bash scripts/03-services-systemd.sh

# 4) Monitoring stack (root)
sudo bash scripts/04-monitoring.sh

# 5) Management panel (root)
sudo bash scripts/05-panel.sh

# 6) Start the stack and the tunnel
sudo systemctl start ibo-ts-stack
cd /opt/ibo-ts && sudo docker compose --profile tunnel up -d cloudflared

# 7) DNS cutover (only after the tunnel is healthy)
sudo CF_API_TOKEN=... CF_ZONE_ID=... CF_ACCOUNT_ID=... \
     bash scripts/06-dns-cutover.sh
```

`run-all.sh` chains the steps; `run-all.sh <step>` runs one step
(`base|code|services|monitoring|panel|dns|all`).

## Generated secrets

| File | Contents |
| --- | --- |
| `/opt/ibo-ts/.env` | `TUNNEL_TOKEN`, panel credentials, Grafana password |
| `/opt/ibo-ts/backend/.env` | `AUTH_SECRET_KEY`, `VAULT_MASTER_KEY`, admin password |
| `/opt/ibo-ts/.age-key` | Backup encryption key (**back this up offline**) |

Never commit these files. The provisioning scripts generate them with
`openssl rand`.

## Operations

- Health: `/opt/ibo-ts/tools/health-check.sh` (cron every 5 min).
- Backup: `/opt/ibo-ts/tools/backup.sh` (cron every 3 h) → encrypted
  `*.tar.gz.age` in `/opt/ibo-ts/backups/`.
- Verify: `/opt/ibo-ts/tools/verify-backup.sh` (cron daily 03:00).
- Panel: `https://monitor.ibo-ts.com` (credentials in `/opt/ibo-ts/.env`).
- Grafana: `http://127.0.0.1:3000` (SSH tunnel; not publicly exposed).

## Rollback

- DNS: `06-dns-cutover.sh` writes a snapshot to
  `/opt/ibo-ts/backups/dns-rollback-*.json` before changing records. Re-apply
  the recorded CNAME contents to revert.
- Code: `git -C /opt/ibo-ts reset --hard <previous-commit>` then
  `docker compose up -d --build`.
- Data: decrypt the latest backup with `age -d -i /opt/ibo-ts/.age-key` and
  restore `vault.db` / `scanner_signals.tar.gz`.

## Notes

- `ibo-ts-stack.service` is a oneshot unit; after a failure run
  `systemctl reset-failed ibo-ts-stack` before restarting.
- cloudflared runs in Compose (profile `tunnel`) so it can resolve `nginx`
  and `panel` by container name. Do not enable a host systemd cloudflared.
- The panel mounts `/var/run/docker.sock` and the host Docker CLI +
  `/usr/libexec/docker/cli-plugins` so its service actions work.
