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
