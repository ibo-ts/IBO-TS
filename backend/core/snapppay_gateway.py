from __future__ import annotations
"""SnappPay Official Online Merchant Gateway (Direct + 4-Installment BNPL).

Implements SnappPay's official Online Merchant REST API v1:
  - OAuth2 Token:       POST /api/online/v1/oauth/token (Basic Auth + password grant)
  - Eligibility Check:  GET  /api/online/offer/v1/eligible
  - Payment Token:      POST /api/online/payment/v1/token
  - Verify Payment:     POST /api/online/payment/v1/verify
  - Settle Payment:     POST /api/online/payment/v1/settle
  - Status / Revert:    GET  /api/online/payment/v1/status, POST /api/online/payment/v1/revert

All calls fail closed when merchant credentials (`SNAPPPAY_CLIENT_ID`,
`SNAPPPAY_CLIENT_SECRET`, `SNAPPPAY_USERNAME`, `SNAPPPAY_PASSWORD`) are absent.
Never fabricates fake payment links or approvals.
"""


import logging
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Literal, Optional

import httpx

logger = logging.getLogger(__name__)

DEFAULT_SNAPPPAY_BASE_URL = "https://api.snapppay.ir"

# In-memory OAuth2 token cache
_cached_token: str = ""
_cached_token_exp: float = 0.0

SnappPayMode = Literal["installment_4", "direct"]


@dataclass
class SnappPayEligibilityResult:
    ok: bool
    configured: bool
    eligible: bool = False
    title_message: str = ""
    description: str = ""
    error_message: str = ""


@dataclass
class SnappPayTokenResult:
    ok: bool
    configured: bool
    payment_token: str = ""
    payment_page_url: str = ""
    transaction_id: str = ""
    error_message: str = ""


@dataclass
class SnappPayActionResult:
    ok: bool
    configured: bool
    status: str = ""
    transaction_id: str = ""
    error_message: str = ""


def _get_credentials() -> tuple[str, str, str, str]:
    client_id = os.getenv("SNAPPPAY_CLIENT_ID", "").strip()
    client_secret = os.getenv("SNAPPPAY_CLIENT_SECRET", "").strip()
    username = os.getenv("SNAPPPAY_USERNAME", "").strip()
    password = os.getenv("SNAPPPAY_PASSWORD", "").strip()
    return client_id, client_secret, username, password


def is_snapppay_configured() -> bool:
    """Return True only when all four SnappPay merchant OAuth credentials exist."""
    return all(_get_credentials())


def get_snapppay_base_url() -> str:
    """Return configured SnappPay base URL (defaults to production api.snapppay.ir)."""
    return (os.getenv("SNAPPPAY_BASE_URL", "").strip() or DEFAULT_SNAPPPAY_BASE_URL).rstrip("/")


def normalize_iran_mobile(raw_mobile: str) -> str:
    """Validate and normalize an Iranian mobile number to +989XXXXXXXXX format.

    Raises ValueError if the input is not a valid Iranian mobile number.
    """
    cleaned = re.sub(r"[\s\-()]+", "", str(raw_mobile or "").strip())
    if cleaned.startswith("0098"):
        cleaned = "+" + cleaned[2:]
    elif cleaned.startswith("98") and len(cleaned) == 12:
        cleaned = "+" + cleaned
    elif cleaned.startswith("09") and len(cleaned) == 11:
        cleaned = "+98" + cleaned[1:]
    elif cleaned.startswith("9") and len(cleaned) == 10:
        cleaned = "+98" + cleaned

    if not re.fullmatch(r"\+989\d{9}", cleaned):
        raise ValueError("شماره موبایل معتبر ایرانی وارد کنید (مثال: 09123456789).")
    return cleaned


def _payment_method_type_for_mode(mode: SnappPayMode) -> str:
    """Map checkout mode to SnappPay API paymentMethodType identifier."""
    return "INSTALLMENT" if mode == "installment_4" else "PAY_NOW"


async def get_oauth_token(force_refresh: bool = False) -> Optional[str]:
    """Fetch and cache OAuth2 Bearer JWT from SnappPay."""
    global _cached_token, _cached_token_exp

    if not is_snapppay_configured():
        return None

    now = time.time()
    if not force_refresh and _cached_token and now < (_cached_token_exp - 60):
        return _cached_token

    client_id, client_secret, username, password = _get_credentials()
    url = f"{get_snapppay_base_url()}/api/online/v1/oauth/token"

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                url,
                auth=(client_id, client_secret),
                data={
                    "grant_type": "password",
                    "scope": "online-merchant",
                    "username": username,
                    "password": password,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        if resp.status_code != 200:
            logger.warning("SnappPay OAuth token failed (%s): %s", resp.status_code, resp.text[:300])
            return None
        data = resp.json()
        token = str(data.get("access_token") or "").strip()
        if not token:
            return None
        expires_in = int(data.get("expires_in") or 3600)
        _cached_token = token
        _cached_token_exp = now + max(120, expires_in)
        return token
    except Exception as exc:
        logger.warning("SnappPay OAuth error: %s", exc)
        return None


async def check_eligibility(amount_irr: int, mode: SnappPayMode = "installment_4") -> SnappPayEligibilityResult:
    """Call GET /api/online/offer/v1/eligible for amount in IRR."""
    if not is_snapppay_configured():
        return SnappPayEligibilityResult(
            ok=False,
            configured=False,
            eligible=False,
            error_message="SnappPay merchant credentials are not configured.",
        )

    token = await get_oauth_token()
    if not token:
        return SnappPayEligibilityResult(
            ok=False,
            configured=True,
            eligible=False,
            error_message="Failed to authenticate with SnappPay OAuth service.",
        )

    url = f"{get_snapppay_base_url()}/api/online/offer/v1/eligible"
    params = {
        "amount": int(amount_irr),
        "paymentMethodTypes": _payment_method_type_for_mode(mode),
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                url,
                params=params,
                headers={"Authorization": f"Bearer {token}"},
            )
        data = resp.json() if resp.content else {}
        if resp.status_code == 200 and data.get("successful"):
            r = data.get("response") or {}
            return SnappPayEligibilityResult(
                ok=True,
                configured=True,
                eligible=bool(r.get("eligible")),
                title_message=str(r.get("title_message") or ""),
                description=str(r.get("description") or ""),
            )
        err = (data.get("errorData") or {}).get("message") or f"HTTP {resp.status_code}"
        return SnappPayEligibilityResult(ok=False, configured=True, eligible=False, error_message=str(err))
    except Exception as exc:
        return SnappPayEligibilityResult(ok=False, configured=True, eligible=False, error_message=str(exc))


async def request_payment_token(
    *,
    order_id: int,
    transaction_id: str,
    amount_irr: int,
    mobile: str,
    return_url: str,
    plan_title: str,
    mode: SnappPayMode = "installment_4",
) -> SnappPayTokenResult:
    """Request a SnappPay paymentToken and paymentPageUrl via POST /api/online/payment/v1/token."""
    if not is_snapppay_configured():
        return SnappPayTokenResult(
            ok=False,
            configured=False,
            error_message="SnappPay merchant credentials are not configured.",
        )

    try:
        normalized_mobile = normalize_iran_mobile(mobile)
    except ValueError as exc:
        return SnappPayTokenResult(ok=False, configured=True, error_message=str(exc))

    token = await get_oauth_token()
    if not token:
        return SnappPayTokenResult(
            ok=False,
            configured=True,
            error_message="Failed to obtain SnappPay OAuth Bearer token.",
        )

    amount_val = int(amount_irr)
    payload: dict[str, Any] = {
        "amount": amount_val,
        "discountAmount": 0,
        "externalSourceAmount": 0,
        "mobile": normalized_mobile,
        "returnURL": return_url,
        "transactionId": transaction_id,
        "paymentMethodTypeDto": _payment_method_type_for_mode(mode),
        "cartList": [
            {
                "cartId": int(order_id),
                "totalAmount": amount_val,
                "taxAmount": 0,
                "shippingAmount": 0,
                "isShipmentIncluded": False,
                "isTaxIncluded": False,
                "cartItems": [
                    {
                        "id": int(order_id),
                        "name": plan_title[:120],
                        "count": 1,
                        "amount": amount_val,
                        "category": "Digital Software",
                        "commissionType": 100,
                    }
                ],
            }
        ],
    }

    url = f"{get_snapppay_base_url()}/api/online/payment/v1/token"
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
            )
        data = resp.json() if resp.content else {}
        if resp.status_code == 200 and data.get("successful"):
            r = data.get("response") or {}
            ptoken = str(r.get("paymentToken") or "").strip()
            purl = str(r.get("paymentPageUrl") or "").strip()
            if ptoken and purl:
                return SnappPayTokenResult(
                    ok=True,
                    configured=True,
                    payment_token=ptoken,
                    payment_page_url=purl,
                    transaction_id=transaction_id,
                )
        err = (data.get("errorData") or {}).get("message") or resp.text[:250]
        return SnappPayTokenResult(
            ok=False,
            configured=True,
            error_message=f"SnappPay token error ({resp.status_code}): {err}",
        )
    except Exception as exc:
        return SnappPayTokenResult(ok=False, configured=True, error_message=str(exc))


async def _post_payment_action(endpoint: str, payment_token: str) -> SnappPayActionResult:
    if not is_snapppay_configured():
        return SnappPayActionResult(
            ok=False,
            configured=False,
            error_message="SnappPay merchant credentials are not configured.",
        )
    token = await get_oauth_token()
    if not token:
        return SnappPayActionResult(
            ok=False,
            configured=True,
            error_message="Failed to obtain SnappPay OAuth Bearer token.",
        )

    url = f"{get_snapppay_base_url()}{endpoint}"
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                url,
                json={"paymentToken": payment_token},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
            )
        data = resp.json() if resp.content else {}
        if resp.status_code == 200 and data.get("successful"):
            r = data.get("response") or {}
            return SnappPayActionResult(
                ok=True,
                configured=True,
                status=str(r.get("status") or "OK"),
                transaction_id=str(r.get("transactionId") or ""),
            )
        err = (data.get("errorData") or {}).get("message") or f"HTTP {resp.status_code}"
        return SnappPayActionResult(ok=False, configured=True, error_message=str(err))
    except Exception as exc:
        return SnappPayActionResult(ok=False, configured=True, error_message=str(exc))


async def verify_payment(payment_token: str) -> SnappPayActionResult:
    """Verify payment authorization after user returns from SnappPay gateway."""
    return await _post_payment_action("/api/online/payment/v1/verify", payment_token)


async def settle_payment(payment_token: str) -> SnappPayActionResult:
    """Commit and settle a verified SnappPay payment."""
    return await _post_payment_action("/api/online/payment/v1/settle", payment_token)


async def revert_payment(payment_token: str) -> SnappPayActionResult:
    """Revert a SnappPay payment prior to settlement on error."""
    return await _post_payment_action("/api/online/payment/v1/revert", payment_token)


async def get_payment_status(payment_token: str) -> SnappPayActionResult:
    """Query SnappPay transaction status via GET /api/online/payment/v1/status."""
    if not is_snapppay_configured():
        return SnappPayActionResult(
            ok=False,
            configured=False,
            error_message="SnappPay merchant credentials are not configured.",
        )
    token = await get_oauth_token()
    if not token:
        return SnappPayActionResult(
            ok=False,
            configured=True,
            error_message="Failed to obtain SnappPay OAuth Bearer token.",
        )
    url = f"{get_snapppay_base_url()}/api/online/payment/v1/status"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                url,
                params={"paymentToken": payment_token},
                headers={"Authorization": f"Bearer {token}"},
            )
        data = resp.json() if resp.content else {}
        if resp.status_code == 200 and data.get("successful"):
            r = data.get("response") or {}
            return SnappPayActionResult(
                ok=True,
                configured=True,
                status=str(r.get("status") or ""),
                transaction_id=str(r.get("transactionId") or ""),
            )
        err = (data.get("errorData") or {}).get("message") or f"HTTP {resp.status_code}"
        return SnappPayActionResult(ok=False, configured=True, error_message=str(err))
    except Exception as exc:
        return SnappPayActionResult(ok=False, configured=True, error_message=str(exc))

