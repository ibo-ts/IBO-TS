#!/usr/bin/env python3
"""One-shot Telegram bot/channel setup via the Bot API (no external deps).

Env (or /tmp/opencode/telegram_env.json):
  TELEGRAM_BOT_TOKEN        required
  TELEGRAM_WEBHOOK_SECRET   required for webhook
  TELEGRAM_CHANNEL_ID       optional (@username or -100...)
  TELEGRAM_MINIAPP_URL      default https://ibo-ts.com/
  TELEGRAM_SITE_URL         default https://ibo-ts.com

Usage:
  python3 tools/deploy/telegram_setup.py [--skip-webhook]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

API = "https://api.telegram.org/bot"
ROOT = Path(__file__).resolve().parent.parent.parent
ICON = ROOT / "backend/static/assets/icons/icon-512.png"


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def load_file_env() -> None:
    p = Path("/tmp/opencode/telegram_env.json")
    if not p.exists():
        return
    try:
        for k, v in json.loads(p.read_text()).items():
            os.environ.setdefault(k, str(v))
    except Exception:
        pass


def tg(token: str, method: str, payload: dict | None = None) -> dict:
    import urllib.request
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(f"{API}{token}/{method}", data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except Exception:
            return {"ok": False, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


def tg_file(token: str, method: str, field: str, path: Path, payload: dict) -> dict:
    cmd = ["curl", "-s", "-m", "60", "-X", "POST", f"{API}{token}/{method}"]
    for k, v in payload.items():
        cmd += ["-F", f"{k}={v}"]
    cmd += ["-F", f"{field}=@{path}"]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=70).stdout
        return json.loads(out or "{}")
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}


def show(name: str, res: dict) -> None:
    ok = res.get("ok")
    detail = "" if ok else f"  ERROR: {json.dumps(res.get('description') or res.get('error') or res)[:200]}"
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}{detail}")


def main() -> int:
    load_file_env()
    token = env("TELEGRAM_BOT_TOKEN")
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN missing")
    secret = env("TELEGRAM_WEBHOOK_SECRET")
    channel = env("TELEGRAM_CHANNEL_ID")
    mini = env("TELEGRAM_MINIAPP_URL", "https://ibo-ts.com/")
    site = env("TELEGRAM_SITE_URL", "https://ibo-ts.com")
    skip_webhook = "--skip-webhook" in sys.argv

    me = tg(token, "getMe")
    show("getMe", me)
    bot = me.get("result") or {}
    uname = bot.get("username", "?")
    print(f"  bot: @{uname} (id={bot.get('id')})")

    show("setMyName", tg(token, "setMyName", {"name": "IBO-TS Signals"}))
    show("setMyShortDescription", tg(token, "setMyShortDescription", {
        "short_description": "سیگنال‌های زنده معاملاتی + مینی‌اپ IBO-TS",
    }))
    show("setMyDescription", tg(token, "setMyDescription", {
        "description": (
            "ربات رسمی IBO-TS — سیگنال‌های معاملاتی الگوریتمی ۱۸ صرافی.\n\n"
            "• سیگنال‌های زنده فقط برای مشترکین فعال ارسال می‌شود.\n"
            "• اتصال حساب از طریق مینی‌اپ (دکمه پایین) انجام می‌شود.\n"
            "• پشتیبانی: " + site
        ),
    }))
    show("setMyCommands", tg(token, "setMyCommands", {
        "commands": [
            {"command": "start", "description": "شروع و منوی اصلی"},
            {"command": "status", "description": "وضعیت اتصال و اشتراک"},
            {"command": "signals", "description": "آخرین سیگنال‌های زنده"},
            {"command": "vip", "description": "خرید اشتراک"},
            {"command": "app", "description": "باز کردن مینی‌اپ"},
            {"command": "support", "description": "پشتیبانی"},
        ],
        "scope": {"type": "default"},
        "language_code": "fa",
    }))
    show("setChatMenuButton", tg(token, "setChatMenuButton", {
        "menu_button": {
            "type": "web_app",
            "text": "📱 مینی‌اپ IBO-TS",
            "web_app": {"url": mini},
        },
    }))

    if not skip_webhook:
        if not secret:
            print("  [SKIP] setWebhook (TELEGRAM_WEBHOOK_SECRET missing)")
        else:
            show("setWebhook", tg(token, "setWebhook", {
                "url": f"{site.rstrip('/')}/api/v1/telegram/webhook",
                "secret_token": secret,
                "allowed_updates": ["message", "callback_query", "my_chat_member"],
                "drop_pending_updates": True,
            }))
            show("getWebhookInfo", tg(token, "getWebhookInfo"))

    if channel:
        chat = tg(token, "getChat", {"chat_id": channel})
        show(f"getChat {channel}", chat)
        cid = (chat.get("result") or {}).get("id") or channel
        member = tg(token, "getChatMember", {"chat_id": cid, "user_id": bot.get("id")})
        show("bot admin check", member)
        status = (member.get("result") or {}).get("status")
        if status not in ("administrator", "creator"):
            print("  [WARN] bot is not admin in the channel — add it as admin to post/set info")
        else:
            show("setChatTitle", tg(token, "setChatTitle",
                                    {"chat_id": cid, "title": "IBO-TS | سیگنال‌های معاملاتی"}))
            show("setChatDescription", tg(token, "setChatDescription", {
                "chat_id": cid,
                "description": "کانال رسمی سیگنال‌های زنده IBO-TS — ۱۸ صرافی | " + site,
            }))
            if ICON.exists():
                show("setChatPhoto", tg_file(token, "setChatPhoto", "photo", ICON,
                                             {"chat_id": cid}))
    else:
        print("  [SKIP] channel setup (TELEGRAM_CHANNEL_ID empty)")

    print("\nNOTE: bot avatar cannot be set via Bot API; use @BotFather -> /setuserpic.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
