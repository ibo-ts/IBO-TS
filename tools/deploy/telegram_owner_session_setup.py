# -*- coding: utf-8 -*-
"""Interactive Owner-Only CLI for Local Telegram User-Session Binding (TDLib / MTProto).

Security boundary (P001 Section 3):
- Phone numbers, SMS/Telegram login codes, and 2FA passwords must ONLY be entered
  interactively in an owner-controlled terminal — never in chat, HTTP APIs, logs,
  or source control.
- Stores session artifacts strictly at TELEGRAM_SESSION_FILE outside Git and writes
  environment references only to the gitignored local backend/.env file.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ENV_PATH = REPO_ROOT / "backend" / ".env"
DEFAULT_SECRET_DIR = Path.home() / ".ibots_secrets"
DEFAULT_SESSION_PATH = DEFAULT_SECRET_DIR / "telegram_owner_session.session"


def _upsert_env_vars(env_file: Path, updates: dict[str, str]) -> None:
    lines = env_file.read_text(encoding="utf-8").splitlines() if env_file.exists() else []
    seen: set[str] = set()
    new_lines: list[str] = []
    for ln in lines:
        if "=" in ln and not ln.lstrip().startswith("#"):
            k = ln.split("=", 1)[0].strip()
            if k in updates:
                new_lines.append(f"{k}={updates[k]}")
                seen.add(k)
                continue
        new_lines.append(ln)
    for k, v in updates.items():
        if k not in seen:
            new_lines.append(f"{k}={v}")
    env_file.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def main() -> int:
    if ENV_PATH.is_file():
        load_dotenv(ENV_PATH, override=False)

    print("=== IBO-TS Owner Telegram Session Setup (Local Interactive Only) ===")
    if not sys.stdin.isatty():
        print("ERROR: Interactive TTY required for api_id/phone/OTP/2FA entry. Never pipe secrets.")
        return 1

    api_id = os.getenv("TELEGRAM_API_ID", "").strip()
    api_hash = os.getenv("TELEGRAM_API_HASH", "").strip()
    session_file = os.getenv("TELEGRAM_SESSION_FILE", "").strip()

    updates: dict[str, str] = {}
    if not api_id:
        api_id = input("Enter TELEGRAM_API_ID (from https://my.telegram.org): ").strip()
        if api_id:
            updates["TELEGRAM_API_ID"] = api_id
    if not api_hash:
        api_hash = input("Enter TELEGRAM_API_HASH (from https://my.telegram.org): ").strip()
        if api_hash:
            updates["TELEGRAM_API_HASH"] = api_hash
    if not session_file:
        entered = input(f"Enter TELEGRAM_SESSION_FILE [{DEFAULT_SESSION_PATH}]: ").strip()
        session_file = entered or str(DEFAULT_SESSION_PATH)
        updates["TELEGRAM_SESSION_FILE"] = session_file

    if not api_id or not api_hash or not session_file:
        print("Aborted: TELEGRAM_API_ID, TELEGRAM_API_HASH, and TELEGRAM_SESSION_FILE are required.")
        return 1

    target_path = Path(session_file).expanduser().resolve()
    if REPO_ROOT in target_path.parents or target_path == REPO_ROOT:
        print("SECURITY BLOCK: TELEGRAM_SESSION_FILE must point OUTSIDE the Git repository!")
        return 2

    target_path.parent.mkdir(parents=True, exist_ok=True)
    if updates and ENV_PATH.is_file():
        _upsert_env_vars(ENV_PATH, updates)
        print(f"Saved non-repo environment keys cleanly into {ENV_PATH.name} (session stored outside repo).")

    try:
        from telethon.sync import TelegramClient  # type: ignore
    except ImportError:
        print("ERROR: Telethon package missing. Run backend/.venv/Scripts/pip install telethon.")
        return 1

    with TelegramClient(str(target_path), int(api_id), api_hash) as client:
        me = client.get_me()
        username = getattr(me, "username", None) or "unknown"
        print(f"Owner session authorized locally for @{username} -> {target_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
