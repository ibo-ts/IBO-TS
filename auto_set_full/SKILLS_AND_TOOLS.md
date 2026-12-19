# SKILLS & TOOLS — what already exists; update this when you add more

## Platforms in active use
- **GitHub**: `ibo-ts/IBO-TS` (main branch, no required-review gate as of
  this writing — direct pushes to `main` are the normal workflow here).
- **Railway**: project `efficient-presence`, services `IBO-TS` (FastAPI
  backend) and `Postgres`. Custom domain `api.ibo-ts.com` (SSL valid).
  `backend/alembic/` holds migrations; root `requirements.txt` is the
  real install target (see RULES.md).
- **Cloudflare Pages**: serves `pages/` static output for both
  `ibo-ts.com` and `ibo-ts.ir`. `pages/_worker.js` does per-domain SEO
  rewriting and used to hold a plain HTML fallback — now holds a real
  branded homepage fallback too. The *actual* interactive app for most
  routes is the Vite/React build in `frontend/`, synced via
  `frontend/scripts/sync-dist.mjs` into both `pages/dist` and
  `backend/static/dist`.
- **Telegram bot**: signal broadcast channel + admin controls, config via
  Railway env vars (`TELEGRAM_*`).

## Frontend build
```
cd frontend
npm install
npm run build     # tsc + vite build + sync-dist.mjs copies output
```
Never hand-edit `pages/dist/assets/*.js` or `backend/static/dist/assets/
*.js` directly — they are build output, not source.

## Shared design-system components (use these, don't reinvent)
- `frontend/src/components/common/Button.tsx` — variants: primary,
  secondary, ghost, danger, success (success = money-moving actions,
  e.g. affiliate payout wallet).
- `frontend/src/components/common/Card.tsx` — tones: default, brand,
  profit, loss, warning.
- Full brand palette: `frontend/tailwind.config.js` → `colors.brand`
  (50-950) and `colors.trade` (profit/loss/warning semantics).

## MCP / connector access (whatever the CURRENT agent session already
## has — don't assume a fixed list; check your own tool list first)
At the time this file was written, the driving session had: Railway MCP
(full project access), direct `git`/GitHub access via a personal access
token used through shell `git` commands (not a GitHub MCP connector),
and a Cloudflare API token was shared but no Cloudflare MCP tool capable
of DNS-zone record management was available — DNS changes had to be
talked through with the human doing them manually in the dashboard.
**Re-check this every session**: connector availability changes; don't
trust this paragraph over your own tool list.

## Known gaps as of this writing
- No MCP tool for Cloudflare DNS zone record management (only Workers/
  KV/R2/D1 tools were available). If one becomes available, prefer it
  over asking the human to click through the dashboard.
- Migrating the remaining ~38 frontend files off hand-rolled buttons/
  cards onto the shared components is in progress — see
  KNOWN_ISSUES.md.

## Super-agent system (Telegram admin bot) - how it works
- Agents are defined in `SQUADS` (`backend/core/super_agent_system.py`); 9 of them,
  names in Persian in `agent_narrator.FA_TITLES`. Loop ticks every `SA_HEARTBEAT_SEC`
  (60s); each agent runs on its own interval (admin can override, min 5 min).
- Add/change an agent's wording: `agent_narrator._facts()`; what counts as "news":
  `agent_narrator.build_metrics()` (anything in there changes the fingerprint -
  never put timestamps or raw jittery numbers in it).
- Owner commands: see `/agents_help` in the bot or `agent_admin_bot.HELP`.
- Chat answers use `_call_openai_chat` (OPENAI_API_KEY, else the ai_switcher
  Gemini/Groq fallback); without any AI key the agent answers offline from its last finding.
