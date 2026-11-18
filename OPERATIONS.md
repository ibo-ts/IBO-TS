# IBO-TS Operations Runbook


## Telegram integration (bot @IBOTradingSignalsBot)

- Endpoints: `POST /api/v1/telegram/webhook` (secret header `X-Telegram-Bot-Api-Secret-Token`,
  value = env `TELEGRAM_WEBHOOK_SECRET`), `/link-code`, `/link-initdata`, `/me`, `/unlink`, `/health`.
- Notifier: `backend/core/telegram_notifier.py` polls detected_signals.json every 15s;
  sends to channel (env `TELEGRAM_CHANNEL_ID`, empty = off) AND to linked chats whose user has
  an ACTIVE subscription only. State: `/app/data/telegram_state.json` (no re-send on restart,
  first boot marks existing as seen).
- Linking: Mini App (initData header) or deep link `t.me/IBOTradingSignalsBot?start=link_<code>`.
- Setup tool: `python3 tools/deploy/telegram_setup.py` (name/description/commands/menu-button/webhook;
  reads /tmp/opencode/telegram_env.json). Bot avatar = @BotFather /setuserpic (API cannot).
- Env keys: TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET, TELEGRAM_ENABLED, TELEGRAM_BOT_USERNAME,
  TELEGRAM_MINIAPP_URL, TELEGRAM_SITE_URL, TELEGRAM_CHANNEL_ID.
- Gauntlet check: "telegram bot health" (47 checks total).

## Production (native VPS + Cloudflare, no third-party PaaS)

- Edge: `ibo-ts.com`, `www.ibo-ts.com`, `api.ibo-ts.com`, `scanner.ibo-ts.com`,
  and the `.ir` equivalents are Cloudflare-proxied CNAMEs to the project's own
  Cloudflare Tunnel. No external platform-as-a-service is used.
- Native services on the VPS: `bash start.sh` (or systemd units
  `ibots-backend.service` and `ibots-scanner.service`). Ports: backend `3001`,
  scanner `5500`. Logs: `logs/`, state: `data/` and `scanner_data/`.
- Deploy: push `main`. `.github/workflows/ci-cd.yml` validates and tests, then
  purges the Cloudflare cache on both zones and checks `https://ibo-ts.com/`
  and `https://ibo-ts.ir/`. The `pages/` mirror is deployed by
  `.github/workflows/deploy-cloudflare-pages.yml` on changes to `pages/**`.
- Cloudflare credentials: `CLOUDFLARE_API_TOKEN` (GitHub secret and the token
  already present in the project tooling) is used for cache purges and DNS
  changes. The tunnel token lives in the gitignored root `.env`.
- Email: transactional mail is sent only through Cloudflare Email Sending via
  `workers/email-sender`; see `docs/cloudflare-email-dns.md`. SPF and DMARC
  records are managed in Cloudflare DNS. DKIM values must be copied from the
  Cloudflare dashboard (never invented).
- Keep-alive: `.github/workflows/keep-alive.yml` pings `https://ibo-ts.com/`
  and `https://ibo-ts.ir/` every 10 minutes; no external PaaS endpoint is used.
- Gauntlet: `python3 tools/run_tests.py --target https://ibo-ts.com`
  (a browser user-agent is required; a Python UA gets CF error 1010).
