from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""Unified Analytics Sync & Surface Reconciliation (Stage C - P001 Section 10).

Connects and strictly isolates distinct measurement surfaces:
1. IBO-TS Internal Conversion Ledger (Users, Active Subscriptions, Drafts, Audit Events)
2. Google Analytics 4 (GA4 Measurement Protocol configuration readiness)
3. Google Search Console API (official searchanalytics.query & urlInspection when configured)
4. Telegram Native Channel Surface (Bot API getChatMemberCount & owner TDLib surface status)

Never fabricates metrics or merges native Telegram views directly into GA4 sessions.
"""

import base64
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.ga_measurement_protocol import GAMeasurementProtocolService
from core.telegram_account_control import inspect_env_surface_readiness
from core.telegram_control_plane import redact_secrets
from core.vault.models import Subscription, TelegramApprovalItem, TelegramLink, User
logger = logging.getLogger(__name__)

GSC_SEARCH_ANALYTICS_URL_TMPL = "https://www.googleapis.com/webmasters/v3/sites/{site_url}/searchAnalytics/query"
GSC_URL_INSPECT_ENDPOINT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
GOOGLE_OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
GSC_READONLY_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"


def inspect_gsc_readiness() -> Dict[str, Any]:
    """Check whether Google Search Console service credentials and property URL are configured."""
    creds_path = os.getenv("GSC_CREDENTIALS_FILE", "").strip()
    site_url = os.getenv("GSC_SITE_URL", "").strip()
    creds_exists = bool(creds_path and Path(creds_path).expanduser().is_file())
    return {
        "credentials_path_configured": bool(creds_path),
        "credentials_file_present": creds_exists,
        "site_url": site_url or None,
        "configured": bool(creds_exists and site_url),
    }


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


async def exchange_gsc_service_account_token(
    *,
    credentials_file: Optional[str] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> Optional[str]:
    """Exchange a real Google Service Account JSON key for an OAuth2 access token."""
    creds_path_raw = (credentials_file or os.getenv("GSC_CREDENTIALS_FILE", "")).strip()
    if not creds_path_raw:
        return None
    creds_path = Path(creds_path_raw).expanduser()
    if not creds_path.is_file():
        return None

    info = json.loads(creds_path.read_text(encoding="utf-8"))
    client_email = info.get("client_email")
    private_key_pem = info.get("private_key")
    token_uri = info.get("token_uri") or GOOGLE_OAUTH_TOKEN_URL
    if not client_email or not private_key_pem:
        raise ValueError("Service account JSON missing client_email or private_key")

    now = int(time.time())
    header = _b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode("utf-8"))
    claims = _b64url(
        json.dumps(
            {
                "iss": client_email,
                "scope": GSC_READONLY_SCOPE,
                "aud": token_uri,
                "iat": now,
                "exp": now + 3600,
            }
        ).encode("utf-8")
    )
    signing_input = f"{header}.{claims}".encode("ascii")
    private_key = serialization.load_pem_private_key(private_key_pem.encode("utf-8"), password=None)
    signature = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    assertion = f"{header}.{claims}.{_b64url(signature)}"

    async with httpx.AsyncClient(transport=transport, timeout=10.0) as client:
        resp = await client.post(
            token_uri,
            data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion},
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Google OAuth token exchange failed ({resp.status_code}): {redact_secrets(resp.text[:200])}")
    return (resp.json() or {}).get("access_token")


async def query_search_console_performance(
    *,
    site_url: Optional[str] = None,
    access_token: Optional[str] = None,
    credentials_file: Optional[str] = None,
    start_date: str,
    end_date: str,
    row_limit: int = 25,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> Dict[str, Any]:
    """Fetch Search Console searchAnalytics rows using official API endpoint; fails closed if unconfigured."""
    target_site = (site_url or os.getenv("GSC_SITE_URL", "")).strip()
    token = (access_token or "").strip()
    if not token and target_site:
        token = (await exchange_gsc_service_account_token(credentials_file=credentials_file, transport=transport)) or ""
    if not target_site or not token:
        return {
            "configured": False,
            "success": False,
            "status_code": 503,
            "error": "Google Search Console site_url or OAuth2 access_token not configured",
            "rows": [],
        }

    from urllib.parse import quote

    endpoint = GSC_SEARCH_ANALYTICS_URL_TMPL.format(site_url=quote(target_site, safe=""))
    payload = {
        "startDate": start_date,
        "endDate": end_date,
        "dimensions": ["query", "page"],
        "rowLimit": max(1, min(25000, int(row_limit))),
    }
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(transport=transport, timeout=10.0) as client:
        resp = await client.post(endpoint, headers=headers, json=payload)

    try:
        body = resp.json()
    except Exception as exc:
        logger.debug("suppressed exception in telegram_analytics_sync.py: %s", exc)
        body = {}

    if resp.status_code == 200:
        return {
            "configured": True,
            "success": True,
            "status_code": 200,
            "site_url": target_site,
            "rows": body.get("rows") or [],
        }
    return {
        "configured": True,
        "success": False,
        "status_code": resp.status_code,
        "error": redact_secrets(str(body.get("error") or resp.text[:200])),
        "rows": [],
    }


async def fetch_bot_channel_member_count(
    chat_id: str,
    *,
    bot_token: Optional[str] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> Dict[str, Any]:
    """Fetch official Telegram channel member count via Bot API getChatMemberCount."""
    token = (bot_token if bot_token is not None else os.getenv("TELEGRAM_BOT_TOKEN", "")).strip()
    clean_chat = (chat_id or "").strip()
    if not token or not clean_chat:
        return {"configured": False, "success": False, "member_count": None}

    url = f"https://api.telegram.org/bot{token}/getChatMemberCount"
    async with httpx.AsyncClient(transport=transport, timeout=10.0) as client:
        resp = await client.post(url, json={"chat_id": clean_chat})
    try:
        data = resp.json()
    except Exception as exc:
        logger.debug("suppressed exception in telegram_analytics_sync.py: %s", exc)
        data = {}
    if resp.status_code == 200 and data.get("ok") is True:
        return {"configured": True, "success": True, "member_count": int(data.get("result") or 0)}
    return {
        "configured": True,
        "success": False,
        "member_count": None,
        "error": redact_secrets(str(data.get("description") or resp.text[:200])),
    }


async def build_analytics_reconciliation_report(db: AsyncSession) -> Dict[str, Any]:
    """Aggregate real IBO-TS conversion & approval counts alongside surface readiness and caveats."""
    total_users = int((await db.execute(select(func.count(User.id)))).scalar_one() or 0)
    active_subs = int(
        (await db.execute(select(func.count(Subscription.id)).where(Subscription.payment_status == "active"))).scalar_one() or 0
    )
    tg_linked = int(
        (await db.execute(select(func.count(TelegramLink.id)).where(TelegramLink.is_active == True))).scalar_one() or 0  # noqa: E712
    )
    pending_drafts = int(
        (await db.execute(select(func.count(TelegramApprovalItem.id)).where(TelegramApprovalItem.approval_status == "pending"))).scalar_one()
        or 0
    )
    published_drafts = int(
        (await db.execute(select(func.count(TelegramApprovalItem.id)).where(TelegramApprovalItem.approval_status == "published"))).scalar_one()
        or 0
    )

    ga_svc = GAMeasurementProtocolService()
    _, ir_secret = ga_svc.get_credentials("ir")
    _, com_secret = ga_svc.get_credentials("com")

    return {
        "ibo_ts_internal_ledger": {
            "total_users": total_users,
            "active_subscriptions": active_subs,
            "telegram_linked_users": tg_linked,
            "pending_approval_drafts": pending_drafts,
            "published_campaigns": published_drafts,
        },
        "ga4_measurement_protocol": {
            "ir_secret_configured": bool(ir_secret),
            "com_secret_configured": bool(com_secret),
            "fail_closed_without_secrets": True,
        },
        "google_search_console": inspect_gsc_readiness(),
        "telegram_surfaces": inspect_env_surface_readiness(),
        "measurement_caveats": [
            "Telegram-native post views happen inside Telegram and do not automatically populate GA4 website sessions; only UTM link clicks reconcile web behavior.",
            "Google Search Console covers verified web properties (ibo-ts.com / ibo-ts.ir) and cannot inspect private Telegram chats or groups.",
            "Server-side GA4 events without client session_id represent isolated conversions rather than full multi-page browser sessions.",
        ],
    }
