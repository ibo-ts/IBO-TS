#!/usr/bin/env python3
"""Phase-D source backup.

Creates bckupsrc/ipo-ts-backup(N%).zip containing every git-tracked source file
(plus untracked non-ignored files), excluding secrets (.env*). N = byte coverage
percent of tracked content that made it into the archive.

Run:  python3 tools/backup_sources.py
"""
from __future__ import annotations

import datetime
import fnmatch
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "bckupsrc"

EXCLUDE_PATTERNS = (
    "*.pyc",
    ".git/*",
    "bckupsrc/*",
    "**/__pycache__/*",
    "**/node_modules/*",
    "**/.env",
    "**/.env.local",
    "**/*.env",
)


def is_excluded(rel: str) -> bool:
    return any(fnmatch.fnmatch(rel, p) or fnmatch.fnmatch("/" + rel, "/" + p) for p in EXCLUDE_PATTERNS)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def main() -> int:
    tracked = [ln for ln in git("ls-files", "-z").split("\0") if ln.strip()]
    untracked = [ln for ln in git("ls-files", "-o", "--exclude-standard", "-z").split("\0") if ln.strip()]
    excluded_secrets: list[str] = []
    all_files: list[str] = []
    seen: set[str] = set()
    for rel in tracked + untracked:
        if rel in seen:
            continue
        seen.add(rel)
        if is_excluded(rel):
            if ".env" in Path(rel).name:
                excluded_secrets.append(rel)
            continue
        if (ROOT / rel).is_file():
            all_files.append(rel)

    total_bytes = sum((ROOT / rel).stat().st_size for rel in tracked if (ROOT / rel).is_file())
    kept_bytes = sum((ROOT / rel).stat().st_size for rel in all_files)
    pct = int(round(100 * kept_bytes / total_bytes)) if total_bytes else 0

    stamp = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M UTC")
    label = f"ipo-ts-backup{pct}%"
    OUT_DIR.mkdir(exist_ok=True)
    zip_base = OUT_DIR / label

    readme_body = f"""# IBO-TS source backup — {label}
Generated: {stamp}
Coverage: {kept_bytes:,} bytes / {total_bytes:,} tracked = {pct}% ({len(all_files)} files)

## What's inside
Every git-tracked source file (code, configs, assets: exchange logos, symbol PNGs +
manifest, email assets, fonts, docs) plus untracked non-ignored files. NOT included:
secrets (.env*), .git history, __pycache__, node_modules.

## Restore (fresh machine)
1. `unzip {label}.zip -d ibo-ts && cd ibo-ts`
2. Provide secrets (see inventory below): create `backend/.env`, `scanner/.env`,
   root `.env` (TUNNEL_TOKEN) exactly as inventoried.
3. `docker compose up -d --build`  (or `bash setup.sh --http` on first run —
   generates .env from templates: `cp backend/.env.example backend/.env` etc.)
4. Cloudflare tunnel: `docker compose --profile tunnel up -d` with TUNNEL_TOKEN set.
5. Landing (Cloudflare Pages) deploys from `pages/**` via GitHub Actions; backend/
   scanner changes roll out via the in-stack deployer (tools/deployer/deploy.sh).
6. Verify: `python3 tools/run_tests.py` (expects https://ibo-ts.com live) and
   `curl -s https://ibo-ts.com/api/v1/signals/engine-status | head -c 300`.

## Secret inventory (NEVER inside this zip)
| Secret | Where it lives |
|---|---|
| GitHub PAT | local repo `origin` remote URL (operator machine) |
| CODESPACES_ADMIN_TOKEN | GitHub repo secret (same PAT) — used by keep-alive/remote-cmd |
| TUNNEL_TOKEN | Codespaces secret -> written to root `.env` by start-stack.sh |
| CF API token | operator machine `/tmp/opencode/cf_token` (zone 2445891ff6b3514834aa321d04e1397e) |
| Havito Mail | `backend/.env` on server: HAVITO_API_TOKEN / HAVITO_INBOX_ID |
| Admin login | ADMIN_EMAIL=inbox@ibo-ts.com / ADMIN_PASSWORD (server backend/.env) |
| Test account | ali.khani0916@gmail.com / Test1234/ (registered, pending_verification) |
| backend/.env + scanner/.env full values | on the live codespace only (docker env / files) — pull via `remote-cmd` workflow when an ssh-capable channel is available, then append here. |

## Ops runbook (short)
- Codespace auto-stops when idle → site returns 530. `.github/workflows/keep-alive.yml`
  starts it + ssh-health-pings every 20 min. Manual: `gh api -X POST /user/codespaces/<name>/start`.
- Remote exec: `.github/workflows/remote-cmd.yml` (workflow_dispatch, input `cmd`);
  output published to branch `debug/remote-cmd` (logs CDN is unreachable from the IR network).
- Cache: after asset changes, purge CF zone cache (`POST /zones/2445891ff6b3514834aa321d04e1397e/purge_cache`).
- Tests: `python3 tools/run_tests.py` — 5 levels, needs Havito env vars for the canary.
"""
    (OUT_DIR / "README.md").write_text(readme_body, encoding="utf-8")

    import zipfile

    with zipfile.ZipFile(zip_base.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{label}/RESTORE.md", readme_body)
        for rel in sorted(all_files):
            zf.write(ROOT / rel, f"{label}/{rel}")

    out_zip = zip_base.with_suffix(".zip")
    print(f"OK {out_zip} ({out_zip.stat().st_size:,} bytes, {len(all_files)} files, {pct}%)")
    if excluded_secrets:
        print("excluded secrets:", ", ".join(excluded_secrets))
    return 0


if __name__ == "__main__":
    sys.exit(main())
