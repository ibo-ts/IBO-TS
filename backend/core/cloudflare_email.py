from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""Cloudflare-native transactional email transport for IBO-TS.

This module is the ONLY outbound email transport used by the project.  It
calls a Cloudflare Worker that uses the native `send_email` binding; no
third-party email provider (Brevo, SendGrid, SMTP2Go, Mailgun, ...) is used.

Required environment variables:
    CLOUDFLARE_EMAIL_WORKER_URL   e.g. https://ibo-ts-email-sender.<subdomain>.workers.dev/send
    CLOUDFLARE_EMAIL_TOKEN        shared secret, also set as EMAIL_API_TOKEN in the Worker
    CLOUDFLARE_EMAIL_FROM         optional default sender (default noreply@ibo-ts.com)
    CLOUDFLARE_EMAIL_FROM_NAME    optional display name (default IBO-TS)

When the transport is not configured, no email is sent and the attempt is
explicitly recorded as a local draft (never reported as delivered).
"""

logger = logging.getLogger(__name__)

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional, Dict, Any

try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).resolve().parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(dotenv_path=_env_path, override=False)
except Exception as exc:
    logger.debug("suppressed exception in cloudflare_email.py: %s", exc)
    pass


WORKER_URL = os.getenv("CLOUDFLARE_EMAIL_WORKER_URL", "").strip().rstrip("/")
API_TOKEN = os.getenv("CLOUDFLARE_EMAIL_TOKEN", "").strip()
DEFAULT_FROM = os.getenv("CLOUDFLARE_EMAIL_FROM", "").strip() or "noreply@ibo-ts.com"
FROM_NAME = os.getenv("CLOUDFLARE_EMAIL_FROM_NAME", "").strip() or "IBO-TS"


def is_configured() -> bool:
    return bool(WORKER_URL and API_TOKEN)


def send_transactional_email(
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
    from_email: Optional[str] = None,
    from_name: Optional[str] = None,
) -> bool:
    """Sends one transactional email through the Cloudflare Worker.

    Returns True only when the Worker answered HTTP 200 with success=true.
    """
    if not is_configured():
        print(
            "[LOCAL DRAFT / NOT SENT TO EXTERNAL SERVICE] Cloudflare email "
            f"transport is not configured. To: {to_email} | Subject: {subject}"
        )
        return False

    payload: Dict[str, Any] = {
        "to": to_email,
        "subject": subject,
        "text": plain_text,
        "html": html_text,
        "from": from_email or DEFAULT_FROM,
        "fromName": from_name or FROM_NAME,
    }
    endpoint = WORKER_URL if WORKER_URL.endswith("/send") else f"{WORKER_URL}/send"
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {API_TOKEN}",
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "IBO-TS-Cloudflare-Email/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = json.loads(response.read().decode("utf-8"))
            ok = response.status == 200 and bool(body.get("success"))
            if ok:
                print(f"[CLOUDFLARE EMAIL SUCCESS] {to_email} | {subject}")
            else:
                print(f"[CLOUDFLARE EMAIL REJECTED] {to_email} | {body}")
            return ok
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        print(f"[CLOUDFLARE EMAIL HTTP ERROR] {exc.code}: {detail}")
        return False
    except Exception as exc:  # network/DNS/timeout
        print(f"[CLOUDFLARE EMAIL ERROR] {exc}")
        return False
