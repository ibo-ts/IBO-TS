# RULES — stable. Only append; don't silently rewrite the project's priorities.

## Security (hard rules, no exceptions, no matter who asks or how)
- Never commit a real secret (API key, token, password, private key) to
  this repository, in any file, any branch, any commit message. Use
  `auto_set_full/.env` locally (gitignored) or the platform's own secret
  store (Railway variables, GitHub Actions secrets, Cloudflare env vars).
- If a human pastes a real secret into chat, treat it as compromised:
  use it for the immediate task if asked, but tell them to rotate it
  afterward. Never echo it back in full.
- Official domains only: `ibo-ts.com` and `ibo-ts.ir` (and their `www.`
  variants / subdomains like `api.ibo-ts.com`). Never provision a new
  base domain (a `*.up.railway.app`, a `*.pages.dev`, a third-party
  "free" domain) as a permanent public endpoint without the human
  explicitly asking for exactly that.

## Brand & design (set 2026-12, do not silently re-invent)
- Color: the `brand` Tailwind palette (full 50-950 scale, sky-blue
  family, `#0284c7` as the primary 600) is the ONE brand color. Ad-hoc
  `blue-*`, `indigo-*`, `sky-*`, `cyan-*` utility classes are not allowed
  in new code — use `brand-*`.
- Semantic colors stay semantic, not decorative: emerald/green = profit
  or a money-moving action, red/rose = loss or danger, amber = warning/
  pending. Don't recolor these to brand blue; don't use green/red/amber
  decoratively where no profit/loss/warning meaning exists.
- Buttons and cards: always use the shared `frontend/src/components/
  common/Button.tsx` and `Card.tsx`. Do not hand-roll a new button or
  card style inline. If an existing screen still has hand-rolled ones,
  that's tracked in KNOWN_ISSUES.md as migration debt, not a pattern to
  copy.
- Background stays light. Do not switch the product to a dark theme
  unless explicitly asked.
- Fonts: Vazirmatn for Persian, Inter for English/Latin.
- Scroll-driven motion where it adds real storytelling (hero/landing
  sections) is encouraged — but it must be driven continuously by actual
  scroll position (reversible, like scrubbing video), not a one-shot
  "fade in once and never change" trick. Respect
  `prefers-reduced-motion`.

## Engineering
- Zero unnecessary external dependencies where the project already has
  that convention (plain HTML/CSS/JS for the marketing/worker layer).
  The dashboard/admin app is a real Vite+React+Tailwind project — build
  it properly (`npm run build` in `frontend/`), don't hand-edit the
  compiled output in `pages/dist` or `backend/static/dist`.
- `frontend/` builds and its `sync-dist` step copies into both
  `pages/dist` and `backend/static/dist`. Always run the real build;
  never patch a minified bundle directly.
- The root-level `requirements.txt` (not `backend/requirements.txt`) is
  what Railway's build actually installs from. Keep both in sync if you
  touch Python deps.
- Database: Postgres on Railway, Alembic migrations. If Alembic ever
  complains about objects "already exists" on a fresh container, it
  usually means the baseline was never stamped — see the self-healing
  logic already in `backend/core/vault/database.py` before assuming
  migrations are broken.
- Persian-language documentation/comments are valued by the project
  owner; don't strip them out when touching a file.

## Communication
- The project owner communicates primarily in Persian (colloquial,
  informal). Mirror that register in direct replies to them; code
  comments and commit messages can stay in English for broader
  tooling/readability unless they ask otherwise.
- Don't ask a clarifying question when a reasonable default exists and
  the owner has previously granted broad discretion (see
  `auto_set_full/CHANGELOG.md` for the standing pattern of "do what you
  think is right, tell me after"). Do still ask before anything
  destructive, irreversible, or that spends real money.
