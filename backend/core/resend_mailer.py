# -*- coding: utf-8 -*-
"""Resend Transactional Email Transport for IBO-TS.

Priority support for multi-account dual domain routing:
  - ibo-ts.ir  (Account 1: RESEND_API_KEY_IR / RESEND_API_KEY)
  - ibo-ts.com (Account 2: RESEND_API_KEY_COM)

Sends via Resend REST API v1 (https://api.resend.com/emails).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).resolve().parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(dotenv_path=_env_path, override=False)
except Exception:
    pass

RESEND_API_URL = "https://api.resend.com/emails"


def get_resend_api_key(*args, **kwargs) -> str:
    """Returns the dedicated API key for .com or .ir, falling back to default."""
    sender_email_or_domain = args[0] if args else kwargs.get("sender_email_or_domain", "")
    target = (sender_email_or_domain or "").lower()
    if "com" in target and "ir" not in target:
        key_com = os.getenv("RESEND_API_KEY_COM", "").strip()
        if key_com:
            return key_com
    key_ir = os.getenv("RESEND_API_KEY_IR", "").strip()
    if key_ir:
        return key_ir
    return os.getenv("RESEND_API_KEY", "").strip()


def is_resend_configured(*args, **kwargs) -> bool:
    try:
        return bool(get_resend_api_key(*args, **kwargs))
    except TypeError:
        return bool(get_resend_api_key())


def send_resend_transactional_email(
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
    from_address: Optional[str] = None,
    from_name: Optional[str] = None,
) -> Tuple[bool, str]:
    """Sends a transactional email via Resend REST API with multi-account routing."""
    site_domain = os.getenv("SITE_DOMAIN", "ibo-ts.ir").strip().lower()

    if from_address:
        sender_email = from_address
    else:
        if "com" in site_domain and "ir" not in site_domain:
            sender_email = os.getenv("RESEND_DEFAULT_FROM_COM", "auth@ibo-ts.com").strip()
        else:
            sender_email = os.getenv("RESEND_DEFAULT_FROM_IR", "auth@ibo-ts.ir").strip()

    try:
        api_key = get_resend_api_key(sender_email)
    except TypeError:
        api_key = get_resend_api_key()

    if not api_key:
        return False, "RESEND_API_KEY not configured"

    sender_name = from_name or os.getenv("RESEND_FROM_NAME", "IBO-TS").strip()
    formatted_from = f"{sender_name} <{sender_email}>"

    payload: Dict[str, Any] = {
        "from": formatted_from,
        "to": [to_email],
        "subject": subject,
        "html": html_text,
    }
    if plain_text:
        payload["text"] = plain_text

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        RESEND_API_URL,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "resend-python/2.0.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            email_id = str(body.get("id", "ok"))
            print(f"[RESEND DELIVERED SUCCESS] {to_email} | {subject} (from={sender_email}, id={email_id})")
            return True, email_id
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="ignore")
        print(f"[RESEND HTTP ERROR {exc.code}] {to_email} | {err_body}")
        return False, f"HTTP {exc.code}: {err_body}"
    except Exception as exc:
        print(f"[RESEND NETWORK ERROR] {to_email} | {exc}")
        return False, str(exc)
