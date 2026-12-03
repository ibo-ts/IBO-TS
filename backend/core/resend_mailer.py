from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""Resend Transactional Email Transport for IBO-TS.

Priority support for multi-account dual domain routing:
  - ibo-ts.ir  (Account 1: RESEND_API_KEY_IR / RESEND_API_KEY)
  - ibo-ts.com (Account 2: RESEND_API_KEY_COM)

Includes quota management, dynamic auto-switching upon limit exhaustion,
HTTP 429 rate limit failover, and velocity emergency alerts.
Sends via Resend REST API v1 (https://api.resend.com/emails).
"""

logger = logging.getLogger(__name__)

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
except Exception as exc:
    logger.debug("suppressed exception in resend_mailer.py: %s", exc)
    pass

from core.email_quota_manager import quota_manager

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


def _execute_resend_http_request(
    api_key: str,
    sender_name: str,
    sender_email: str,
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
) -> Tuple[bool, str, int]:
    """Internal helper to dispatch single HTTP request to Resend."""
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
            return True, email_id, resp.status
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="ignore")
        return False, f"HTTP {exc.code}: {err_body}", exc.code
    except Exception as exc:
        return False, str(exc), 0


def send_resend_transactional_email(
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
    from_address: Optional[str] = None,
    from_name: Optional[str] = None,
) -> Tuple[bool, str]:
    """Sends a transactional email via Resend REST API with multi-account routing & auto-failover."""
    site_domain = os.getenv("SITE_DOMAIN", "ibo-ts.ir").strip().lower()

    target_domain = from_address or site_domain
    acc_name, api_key, resolved_from, is_switched = quota_manager.resolve_sending_credentials(target_domain)

    # Respect explicit caller from_address unless auto-switched due to exhaustion
    sender_email = resolved_from if is_switched else (from_address or resolved_from)
    sender_name = from_name or os.getenv("RESEND_FROM_NAME", "IBO-TS").strip()

    # Fallback to direct resolution if needed (e.g. during mocking or test overrides)
    if not api_key:
        try:
            api_key = get_resend_api_key(sender_email)
        except TypeError:
            api_key = get_resend_api_key()

    if not api_key:
        return False, "RESEND_API_KEY not configured"

    ok, result_or_err, status_code = _execute_resend_http_request(
        api_key=api_key,
        sender_name=sender_name,
        sender_email=sender_email,
        to_email=to_email,
        subject=subject,
        plain_text=plain_text,
        html_text=html_text,
    )

    if ok:
        quota_manager.record_send(
            account_name=acc_name,
            to_email=to_email,
            success=True,
            status_code=status_code,
            response_id=result_or_err,
        )
        print(f"[RESEND DELIVERED SUCCESS] {to_email} | {subject} (from={sender_email}, id={result_or_err})")
        return True, result_or_err

    # Handle Rate Limit (HTTP 429) with seamless failover to alternate account
    if status_code == 429:
        quota_manager.record_send(
            account_name=acc_name,
            to_email=to_email,
            success=False,
            status_code=429,
        )
        print(f"[RESEND RATE LIMITED 429] {acc_name} reached limit. Attempting instant failover...")

        alt_acc = "com" if acc_name == "ir" else "ir"
        alt_key = (
            os.getenv("RESEND_API_KEY_COM", "").strip()
            if alt_acc == "com"
            else (os.getenv("RESEND_API_KEY_IR", "").strip() or os.getenv("RESEND_API_KEY", "").strip())
        )
        alt_from = f"auth@ibo-ts.{alt_acc}"

        if alt_key and quota_manager.can_send(alt_acc):
            ok_retry, res_retry, status_retry = _execute_resend_http_request(
                api_key=alt_key,
                sender_name=sender_name,
                sender_email=alt_from,
                to_email=to_email,
                subject=subject,
                plain_text=plain_text,
                html_text=html_text,
            )
            if ok_retry:
                quota_manager.record_send(
                    account_name=alt_acc,
                    to_email=to_email,
                    success=True,
                    status_code=status_retry,
                    response_id=res_retry,
                )
                print(f"[RESEND FAILOVER SUCCESS] Delivered via fallback {alt_acc} (id={res_retry})")
                return True, res_retry

    print(f"[RESEND HTTP ERROR {status_code}] {to_email} | {result_or_err}")
    return False, result_or_err
