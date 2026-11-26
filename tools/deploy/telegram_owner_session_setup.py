# -*- coding: utf-8 -*-
"""Interactive Owner-Only CLI for Local Telegram User-Session Binding (TDLib / MTProto).

Security boundary (P001 Section 3):
- Phone numbers, SMS/Telegram login codes, and 2FA passwords must ONLY be entered
  interactively in an owner-controlled terminal — never in chat, HTTP APIs, logs,
  or source control.
- Stores encrypted/local session artifacts strictly at TELEGRAM_SESSION_FILE outside Git.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> int:
    api_id = os.getenv("TELEGRAM_API_ID", "").strip()
    api_hash = os.getenv("TELEGRAM_API_HASH", "").strip()
    session_file = os.getenv("TELEGRAM_SESSION_FILE", "").strip()

    print("=== IBO-TS Owner Telegram Session Setup (Local Interactive Only) ===")
    if not api_id or not api_hash or not session_file:
        print(
            "Missing required environment variables.\n"
            "Set TELEGRAM_API_ID, TELEGRAM_API_HASH, and TELEGRAM_SESSION_FILE (outside the Git repository)\n"
            "in backend/.env or your system environment before running interactive authorization."
        )
        return 1

    target_path = Path(session_file).expanduser().resolve()
    repo_root = Path(__file__).resolve().parent.parent.parent
    if repo_root in target_path.parents or target_path == repo_root:
        print("SECURITY BLOCK: TELEGRAM_SESSION_FILE must point OUTSIDE the Git repository!")
        return 2

    target_path.parent.mkdir(parents=True, exist_ok=True)
    if not sys.stdin.isatty():
        print("ERROR: Interactive TTY required for phone/OTP/2FA entry. Never pipe secrets.")
        return 1

    try:
        from telethon.sync import TelegramClient  # type: ignore
    except ImportError:
        print(
            "Optional MTProto client package ('telethon') is not installed in this environment.\n"
            "Install it in your isolated runtime venv when ready to authorize your owner session interactively."
        )
        return 1

    with TelegramClient(str(target_path), int(api_id), api_hash) as client:
        me = client.get_me()
        username = getattr(me, "username", None) or "unknown"
        print(f"Owner session authorized locally for @{username} -> {target_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
