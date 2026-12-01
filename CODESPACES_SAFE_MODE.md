# IBO-TS — Codespaces safe test environment

This branch prepares a **temporary development/test environment only**. It is not a production replacement for the VPS and does not reconnect either public domain.

## Important findings from the current main branch

- The README describes a Docker-in-Docker devcontainer and a Compose deployment, but `.devcontainer/devcontainer.json` and `docker-compose.yml` were absent from `main` when audited.
- `setup.sh` is a native Linux/VPS installer. It installs dependencies, creates local environment files, and starts services. **Do not run it in Codespaces.**
- The normal FastAPI lifespan starts background workers, including Telegram, auto-trader, and the embedded scanner. This branch adds `CODESPACES_SAFE_MODE=1` to skip those workers.
- Safe mode permits only read-only HTTP methods (GET, HEAD, OPTIONS), and also blocks the `/api/v1/trade`, `/api/v1/vault`, `/api/v1/central`, and `/api/v1/bot` API path families.
- The React production bundle already exists at `backend/static/dist/index.html`, and the FastAPI app serves it when available.
- Runtime databases, logs, scanner journals, environment files, and certificates are excluded by `.gitignore`; a Git checkout alone does not restore them.

## Start in Codespaces

1. Create a Codespace from branch `codespaces/safe-bootstrap-2026-12-01`.
2. Wait for the devcontainer to finish installing `backend/requirements.txt`.
3. In the Codespaces terminal, run:

   ```bash
   bash scripts/codespaces-safe-start.sh
   ```

4. Open the forwarded private port **3001**. The app should serve the existing React PWA bundle if its assets are present.

Do not run `setup.sh`, `start.sh`, `scanner/smart_server.py`, or any production deployment command in this environment.

## Safety and data boundaries

- Do not add exchange API credentials, payment-provider secrets, Telegram tokens, production database URLs, or production environment files to Codespaces.
- Do not expose the forwarded port publicly. Keep it private.
- The test database is a separate disposable SQLite file at `backend/data/codespaces_test.db`.
- No production DNS, Cloudflare, VPS, GitHub Actions deployment, or APK release is changed by this branch.
- This branch does not restore the VPS database, user accounts, subscription records, signal history, certificates, or other ignored runtime data. Preserve the VPS backup separately.
- The app's analyzer, strategy, scanner engine, and signal output files are not modified by this change.

## Known limitations before any production recovery

- Codespaces is a temporary development environment, not an always-on production host.
- The production domains still require a separately managed hosting/tunnel/DNS plan and verified credentials.
- The current `backend/.env.example` contains credential-like values. Do not copy that file into a live environment. If those values are genuine provider credentials, revoke/rotate them with the provider.
- A successful Codespaces startup would prove only that this isolated test app can start; it would not prove production readiness or restore customer data.

## Mandatory security gate before any public exposure

**Do not publish this Codespace through Cloudflare yet.** The current safe-mode middleware blocks non-GET/HEAD/OPTIONS requests and four execution-related path families, but the app also mounts account, admin, subscription, support, export, affiliate, and other routers. GET endpoints in those routers have not yet been audited for anonymous access or sensitive data exposure. Read-only does not automatically mean safe for public access.

Before enabling either public hostname, audit every mounted router and static/download route for authentication, authorization, and private-data exposure. Until that audit and an actual runtime test pass, keep the Codespaces forwarded port private and do not create public hostname routes. This warning supersedes the public-exposure steps below.

## Optional Cloudflare Tunnel for temporary public read-only access

This remains a temporary safe-mode deployment, not production hosting. Do not use it for payments, customer account operations, trading, or sensitive customer data.

1. In the Cloudflare dashboard, create or select a remotely managed Tunnel.
2. Configure two published application routes on that same tunnel:
   - Hostname `ibo-ts.com` -> service `http://localhost:3001`
   - Hostname `ibo-ts.ir` -> service `http://localhost:3001`
   Keep any required DNS records managed by the Cloudflare Tunnel dashboard; do not point either hostname at a guessed Codespaces IP.
3. Copy the tunnel's connector token from Cloudflare. Add it to the Codespace as a repository or Codespace secret named `CLOUDFLARE_TUNNEL_TOKEN`. Never commit the token or paste it into chat, source files, terminal screenshots, or logs.
4. In the Codespace terminal, run:
   ```bash
   bash scripts/codespaces-cloudflare-tunnel.sh
   ```
   The launcher installs `cloudflared` from Cloudflare's signed APT repository if it is not already present, starts the safe-mode app, checks local readiness, and then starts the tunnel.
5. Confirm both hostnames load the safe-mode site. If the Codespace stops, its app and connector stop too; restart the same Codespace and rerun the command. A tunnel does not make Codespaces an always-on host.

The tunnel only exposes the existing safe-mode app. It does not enable payment processing, production databases, scanner workers, automated trading, or restore VPS data. Review Cloudflare's official installation instructions at https://developers.cloudflare.com/tunnel/features/locally-managed-tunnels/create-local-tunnel/ before use.
