# IBO-TS Operations Runbook

## Production (since 2026-10-21): Render free + Cloudflare tunnel

- Edge: ibo-ts.com / www / scanner -> CF -> tunnel `2815e41e-f07e-471b-80b3-2ae77952e548` ("ibo-ts-render") -> single container on Render.
- Render service: `srv-dbc8gubbc2fs73blbd00` ("ibo-ts", free, Frankfurt), URL https://ibo-ts.onrender.com.
  Blueprint: `render.yaml`. Image: `deploy/unified/Dockerfile` (nginx + backend + scanner + cloudflared).
- Deploy: push main -> `POST /v1/services/<id>/deploys` (or Render dashboard). Env: 31 keys via
  `tools/deploy/render_setup.py` (file `/tmp/opencode/ibo_render_env.json` — secrets, never commit).
- Persistence: on boot container restores `/app/data/vault.db` + `/app/scanner_data` from git branch
  `live-state` (force-pushed single commit `state.tar.gz`); snapshot every 180s (`deploy/unified/snapshot.py`).
  Seed/reset = push new `state.tar.gz` (arcnames `data/vault.db`, `scanner_data/*`) and redeploy.
- Keep-alive: `.github/workflows/keep-alive.yml` pings every 10 min (Render sleeps after 15 min w/o inbound).
  Site down -> Havito alert email; Render down -> auto `cf_tunnel.py revert` + codespace standby start.
- DNS failover/revert to codespace tunnel: `python3 tools/deploy/cf_tunnel.py revert` (CF_API_TOKEN env).
  Cut back to Render: `... cutover`.
- Quota: 750 instance-hours/mo/workspace on Render free; 24/7 uses ~730-744h (no margin for 2nd service).
- CF Worker `ibo-ts-keepalive` deployed; cron trigger could not be set via API (10026). Optional:
  CF dashboard -> Workers -> Triggers -> add `*/10 * * * *`.
- Gauntlet: `python3 tools/run_tests.py --target https://ibo-ts.com` (browser UA needed; Python UA gets CF 1010).
- Codespace `scaling-goldfish-69q4xx7j7x7r3xrg9` = cold standby only (free quota ~120 core-h/mo).
  Old codespace `congenial-chainsaw-r4qp55vjvwvq3x9q` remains stopped.
