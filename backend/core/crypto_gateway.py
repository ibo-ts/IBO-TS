from __future__ import annotations
"""No-KYC Instant Crypto Payment Gateway & Automated Payout Service.

Supports:
- **OxaPay** (Primary — No-KYC merchant onboarding, 0.4% fee, instant hosted checkout,
  HMAC-SHA512 webhooks, and instant Payout API for automated affiliate commissions).
- **Plisio** (Secondary — No-KYC email-only onboarding, 0.5% fee, non-custodial forwarding,
  HMAC-SHA1 callback verification).

All external calls fail closed when API keys are missing or invalid.
"""


import hashlib
import hmac
import json
import logging
import os
from dataclasses import dataclass
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)

CRYPTOCLOUD_INVOICE_URL = "https://api.cryptocloud.plus/v2/invoice/create"
TRYBIT_WITHDRAWAL_URL = "https://api.trybit.com/v2/invoice/api/out/create"
OXAPAY_INVOICE_URL = "https://api.oxapay.com/v1/payment/invoice"
OXAPAY_PAYOUT_URL = "https://api.oxapay.com/v1/payout"
PLISIO_INVOICE_URL = "https://api.plisio.net/api/v1/invoices/new"
PLISIO_WITHDRAW_URL = "https://api.plisio.net/api/v1/operations/withdraw"

_TRYBIT_CURRENCY_MAP = {
    ("USDT", "TRC20"): "USDT_TRC20",
    ("USDT", "USDT_TRC20"): "USDT_TRC20",
    ("USDT", "BEP20"): "USDT_BSC",
    ("USDT", "USDT_BEP20"): "USDT_BSC",
    ("USDT", "ERC20"): "USDT_ERC20",
    ("USDT", "TON"): "USDT_TON",
    ("USDT", "USDT_TON"): "USDT_TON",
    ("USDT", "SOL"): "USDT_SOL",
    ("USDT", "SOLANA"): "USDT_SOL",
    ("TRX", "TRC20"): "TRX",
    ("TON", "TON"): "TON",
}

_PLISIO_PSYS_CID_MAP = {
    ("USDT", "TRC20"): "USDT_TRX",
    ("USDT", "USDT_TRC20"): "USDT_TRX",
    ("USDT", "BEP20"): "USDT_BSC",
    ("USDT", "USDT_BEP20"): "USDT_BSC",
    ("USDT", "ERC20"): "USDT",
    ("USDT", "TON"): "USDT_TON",
    ("USDT", "USDT_TON"): "USDT_TON",
    ("TRX", "TRC20"): "TRX",
    ("TON", "TON"): "TON",
}

# Map internal network labels to OxaPay network identifiers
_OXAPAY_NETWORK_MAP = {
    "TRC20": "TRC20",
    "USDT_TRC20": "TRC20",
    "BEP20": "BEP20",
    "USDT_BEP20": "BEP20",
    "ERC20": "ERC20",
    "TON": "TON",
    "USDT_TON": "TON",
    "POLYGON": "Polygon",
    "ARBITRUM": "Arbitrum",
    "SOL": "Solana",
    "SOLANA": "Solana",
}


@dataclass
class GatewayInvoiceResult:
    ok: bool
    gateway: str
    payment_url: str = ""
    track_id: str = ""
    error_message: str = ""


@dataclass
class GatewayPayoutResult:
    ok: bool
    track_id: str = ""
    tx_hash: str = ""
    status: str = "failed"
    message: str = ""


def get_active_gateway() -> Optional[str]:
    """Return the active configured no-KYC crypto gateway ('cryptocloud' | 'plisio' | 'oxapay' | None)."""
    preferred = os.getenv("CRYPTO_GATEWAY_PROVIDER", "").strip().lower()
    cc_key = os.getenv("CRYPTOCLOUD_API_KEY", "").strip()
    cc_shop = os.getenv("CRYPTOCLOUD_SHOP_ID", "").strip()
    plisio_key = os.getenv("PLISIO_SECRET_KEY", "").strip()
    oxapay_key = os.getenv("OXAPAY_MERCHANT_API_KEY", "").strip()

    if preferred == "cryptocloud" and cc_key and cc_shop:
        return "cryptocloud"
    if preferred == "oxapay" and oxapay_key:
        return "oxapay"
    if preferred == "plisio" and plisio_key:
        return "plisio"
    if cc_key and cc_shop:
        return "cryptocloud"
    if oxapay_key:
        return "oxapay"
    if plisio_key:
        return "plisio"
    return None


def verify_cryptocloud_jwt(token: str) -> bool:
    """Verify CryptoCloud postback HS256 JWT token using CRYPTOCLOUD_SECRET_KEY."""
    import base64
    import time

    secret = os.getenv("CRYPTOCLOUD_SECRET_KEY", "").strip()
    if not secret or not token:
        return False
    parts = token.strip().split(".")
    if len(parts) != 3:
        return False
    try:
        signing_input = f"{parts[0]}.{parts[1]}".encode("utf-8")
        expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).rstrip(b"=").decode("ascii")
        if not hmac.compare_digest(expected_b64, parts[2]):
            return False
        padded_payload = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded_payload).decode("utf-8"))
        exp = payload.get("exp")
        if exp is not None and float(exp) < time.time():
            return False
        return True
    except Exception as exc:
        logger.debug("suppressed exception in crypto_gateway.py: %s", exc)
        return False


def verify_oxapay_hmac(raw_body: bytes, hmac_header: str) -> bool:
    """Verify OxaPay webhook HMAC-SHA512 signature using OXAPAY_MERCHANT_API_KEY."""
    merchant_key = os.getenv("OXAPAY_MERCHANT_API_KEY", "").strip()
    if not merchant_key or not hmac_header:
        return False
    expected = hmac.new(merchant_key.encode("utf-8"), raw_body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(expected.lower(), hmac_header.strip().lower())


def verify_plisio_hmac(payload: dict[str, Any]) -> bool:
    """Verify Plisio webhook verify_hash (HMAC-SHA1 over sorted JSON without verify_hash)."""
    secret_key = os.getenv("PLISIO_SECRET_KEY", "").strip()
    received_hash = str(payload.get("verify_hash") or "").strip()
    if not secret_key or not received_hash:
        return False

    ordered = {k: payload[k] for k in sorted(payload.keys()) if k != "verify_hash"}
    if "expire_utc" in ordered:
        ordered["expire_utc"] = str(ordered["expire_utc"])
    serialized = json.dumps(ordered, separators=(",", ":"), ensure_ascii=False)
    expected = hmac.new(secret_key.encode("utf-8"), serialized.encode("utf-8"), hashlib.sha1).hexdigest()
    return hmac.compare_digest(expected.lower(), received_hash.lower())


async def create_gateway_invoice(
    *,
    order_id: str,
    amount_usdt: float,
    email: str,
    callback_url: str,
    return_url: str,
    description: str,
    pay_currency: Optional[str] = None,
) -> GatewayInvoiceResult:
    """Create an instant hosted payment invoice on the configured no-KYC gateway."""
    gateway = get_active_gateway()
    if not gateway:
        return GatewayInvoiceResult(
            ok=False,
            gateway="none",
            error_message=(
                "درگاه پرداخت آنی کریپتو هنوز پیکربندی نشده است "
                "(کلید OXAPAY_MERCHANT_API_KEY یا PLISIO_SECRET_KEY در سرور تنظیم نشده است)."
            ),
        )

    if gateway == "cryptocloud":
        return await _create_cryptocloud_invoice(
            order_id=order_id,
            amount_usdt=amount_usdt,
            email=email,
            pay_currency=pay_currency,
        )

    if gateway == "oxapay":
        return await _create_oxapay_invoice(
            order_id=order_id,
            amount_usdt=amount_usdt,
            email=email,
            callback_url=callback_url,
            return_url=return_url,
            description=description,
            pay_currency=pay_currency,
        )

    return await _create_plisio_invoice(
        order_id=order_id,
        amount_usdt=amount_usdt,
        email=email,
        callback_url=callback_url,
        return_url=return_url,
        description=description,
        pay_currency=pay_currency,
    )


async def _create_cryptocloud_invoice(
    *,
    order_id: str,
    amount_usdt: float,
    email: str,
    pay_currency: Optional[str] = None,
) -> GatewayInvoiceResult:
    api_key = os.getenv("CRYPTOCLOUD_API_KEY", "").strip()
    shop_id = os.getenv("CRYPTOCLOUD_SHOP_ID", "").strip()
    payload: dict[str, Any] = {
        "shop_id": shop_id,
        "amount": round(float(amount_usdt), 2),
        "currency": "USD",
        "order_id": order_id,
    }
    if email:
        payload["email"] = email
    if pay_currency and pay_currency.upper() in {"USDT", "TRX", "TON", "BTC", "ETH", "BNB", "LTC"}:
        if pay_currency.upper() == "USDT":
            payload["add_fields"] = {"available_currencies": ["USDT_TRC20", "USDT_ERC20", "USDT_TON"]}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                CRYPTOCLOUD_INVOICE_URL,
                headers={
                    "Authorization": f"Token {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
        body = resp.json() if resp.content else {}
        result = body.get("result") if isinstance(body.get("result"), dict) else {}
        payment_url = result.get("link") or ""
        track_id = str(result.get("uuid") or "")

        if resp.status_code in (200, 201) and body.get("status") == "success" and payment_url and track_id:
            return GatewayInvoiceResult(
                ok=True,
                gateway="cryptocloud",
                payment_url=payment_url,
                track_id=track_id,
            )

        err_msg = body.get("result") or body.get("message") or f"HTTP {resp.status_code}"
        logger.warning("CryptoCloud invoice creation failed: %s", err_msg)
        return GatewayInvoiceResult(ok=False, gateway="cryptocloud", error_message=str(err_msg))
    except Exception as exc:
        logger.exception("CryptoCloud invoice request error: %s", exc)
        return GatewayInvoiceResult(
            ok=False,
            gateway="cryptocloud",
            error_message="خطا در ارتباط با درگاه آنی CryptoCloud. لطفاً مجدداً تلاش کنید.",
        )


async def _create_oxapay_invoice(
    *,
    order_id: str,
    amount_usdt: float,
    email: str,
    callback_url: str,
    return_url: str,
    description: str,
    pay_currency: Optional[str] = None,
) -> GatewayInvoiceResult:
    merchant_key = os.getenv("OXAPAY_MERCHANT_API_KEY", "").strip()
    payload: dict[str, Any] = {
        "amount": round(float(amount_usdt), 2),
        "currency": "USD",
        "lifetime": 60,
        "fee_paid_by_payer": 0,
        "under_paid_coverage": 1,
        "callback_url": callback_url,
        "return_url": return_url,
        "email": email,
        "order_id": order_id,
        "description": description[:250],
    }
    if pay_currency and pay_currency.upper() in {"USDT", "TRX", "TON", "BTC", "ETH", "BNB", "LTC"}:
        payload["to_currency"] = pay_currency.upper()

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                OXAPAY_INVOICE_URL,
                headers={
                    "merchant_api_key": merchant_key,
                    "Content-Type": "application/json",
                },
                json=payload,
            )
        data = resp.json() if resp.content else {}
        inner = data.get("data") if isinstance(data.get("data"), dict) else data
        payment_url = inner.get("payment_url") or inner.get("payLink") or ""
        track_id = str(inner.get("track_id") or inner.get("trackId") or "")

        if resp.status_code in (200, 201) and payment_url and track_id:
            return GatewayInvoiceResult(
                ok=True,
                gateway="oxapay",
                payment_url=payment_url,
                track_id=track_id,
            )

        err_msg = (
            data.get("message")
            or (data.get("error") or {}).get("message")
            or f"HTTP {resp.status_code}"
        )
        logger.warning("OxaPay invoice creation failed: %s", err_msg)
        return GatewayInvoiceResult(ok=False, gateway="oxapay", error_message=str(err_msg))
    except Exception as exc:
        logger.exception("OxaPay invoice request error: %s", exc)
        return GatewayInvoiceResult(
            ok=False,
            gateway="oxapay",
            error_message="خطا در ارتباط با درگاه آنی OxaPay. لطفاً مجدداً تلاش کنید.",
        )


async def _create_plisio_invoice(
    *,
    order_id: str,
    amount_usdt: float,
    email: str,
    callback_url: str,
    return_url: str,
    description: str,
    pay_currency: Optional[str] = None,
) -> GatewayInvoiceResult:
    secret_key = os.getenv("PLISIO_SECRET_KEY", "").strip()
    params: dict[str, Any] = {
        "api_key": secret_key,
        "order_name": description[:100],
        "order_number": order_id,
        "source_currency": "USD",
        "source_amount": round(float(amount_usdt), 2),
        "callback_url": callback_url,
        "success_callback_url": return_url,
        "email": email,
        "expire_min": 60,
    }
    if pay_currency:
        params["currency"] = pay_currency.upper()

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(PLISIO_INVOICE_URL, params=params)
        body = resp.json() if resp.content else {}
        data = body.get("data") if isinstance(body.get("data"), dict) else {}
        payment_url = data.get("invoice_url") or ""
        track_id = str(data.get("txn_id") or "")

        if resp.status_code == 200 and body.get("status") == "success" and payment_url and track_id:
            return GatewayInvoiceResult(
                ok=True,
                gateway="plisio",
                payment_url=payment_url,
                track_id=track_id,
            )

        err_msg = (data.get("message") or body.get("message") or f"HTTP {resp.status_code}")
        logger.warning("Plisio invoice creation failed: %s", err_msg)
        return GatewayInvoiceResult(ok=False, gateway="plisio", error_message=str(err_msg))
    except Exception as exc:
        logger.exception("Plisio invoice request error: %s", exc)
        return GatewayInvoiceResult(
            ok=False,
            gateway="plisio",
            error_message="خطا در ارتباط با درگاه آنی Plisio. لطفاً مجدداً تلاش کنید.",
        )


async def execute_trybit_withdrawal(
    *,
    amount_usdt: float,
    address: str,
    network: str = "TRC20",
    currency: str = "USDT",
) -> GatewayPayoutResult:
    """Create a withdrawal request on Trybit/CryptoCloud (POST /v2/invoice/api/out/create).

    Requires TRYBIT_WITHDRAWAL_API_KEY (from Trybit Settings -> Security -> API key).
    Note: Trybit enforces a 12-second minimum interval between withdrawal calls.
    """
    withdrawal_key = os.getenv("TRYBIT_WITHDRAWAL_API_KEY", "").strip()
    if not withdrawal_key:
        return GatewayPayoutResult(
            ok=False,
            status="pending",
            message="TRYBIT_WITHDRAWAL_API_KEY تنظیم نشده است؛ رکورد در لیست تسویه شبانه قرار گرفت.",
        )

    cur = (currency or "USDT").strip().upper()
    net = (network or "TRC20").strip().upper()
    currency_code = _TRYBIT_CURRENCY_MAP.get((cur, net), "USDT_TRC20")

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                TRYBIT_WITHDRAWAL_URL,
                headers={
                    "Authorization": f"Token {withdrawal_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "currency_code": currency_code,
                    "to_address": address.strip(),
                    "amount": round(float(amount_usdt), 2),
                },
            )
        body = resp.json() if resp.content else {}
        result = body.get("result") if isinstance(body.get("result"), dict) else {}
        tx_id = str(result.get("id") or result.get("uuid") or result.get("tx_hash") or "")
        if resp.status_code in (200, 201) and (body.get("status") == "success" or tx_id):
            return GatewayPayoutResult(
                ok=True,
                track_id=tx_id,
                tx_hash=tx_id,
                status="completed",
                message=f"واریز آنی {round(float(amount_usdt), 2)} {currency_code} توسط Trybit انجام شد.",
            )
        err_msg = body.get("message") or body.get("detail") or str(body.get("result") or f"HTTP {resp.status_code}")
        logger.warning("Trybit withdrawal failed: %s", err_msg)
        return GatewayPayoutResult(
            ok=False,
            status="pending",
            message=f"خطای API برداشت Trybit ({err_msg})؛ در لیست تسویه شبانه ثبت شد.",
        )
    except Exception as exc:
        logger.exception("Trybit withdrawal error: %s", exc)
        return GatewayPayoutResult(
            ok=False,
            status="pending",
            message="خطای شبکه در برداشت Trybit؛ در لیست تسویه شبانه ثبت شد.",
        )


async def execute_instant_payout(
    *,
    amount_usdt: float,
    address: str,
    network: str = "TRC20",
    currency: str = "USDT",
    callback_url: Optional[str] = None,
    description: str = "IBO-TS Affiliate Instant Commission",
) -> GatewayPayoutResult:
    """Send an instant automated crypto payout via Trybit, Plisio, or OxaPay.

    Fails closed when no withdrawal/payout API key is configured.
    """
    trybit_key = os.getenv("TRYBIT_WITHDRAWAL_API_KEY", "").strip()
    if trybit_key:
        return await execute_trybit_withdrawal(
            amount_usdt=amount_usdt,
            address=address,
            network=network,
            currency=currency,
        )

    plisio_key = os.getenv("PLISIO_SECRET_KEY", "").strip()
    preferred = os.getenv("CRYPTO_GATEWAY_PROVIDER", "").strip().lower()
    if plisio_key and preferred != "oxapay":
        cur = (currency or "USDT").strip().upper()
        net = (network or "TRC20").strip().upper()
        psys_cid = _PLISIO_PSYS_CID_MAP.get((cur, net), "USDT_TRX")
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    PLISIO_WITHDRAW_URL,
                    params={
                        "api_key": plisio_key,
                        "psys_cid": psys_cid,
                        "to": address.strip(),
                        "amount": round(float(amount_usdt), 2),
                        "type": "cash_out",
                    },
                )
            body = resp.json() if resp.content else {}
            data = body.get("data") if isinstance(body.get("data"), dict) else {}
            tx_id = str(data.get("txn_id") or data.get("id") or "")
            if resp.status_code == 200 and body.get("status") == "success":
                return GatewayPayoutResult(
                    ok=True,
                    track_id=tx_id,
                    tx_hash=tx_id,
                    status="completed",
                    message="واریز آنی کمیسیون با موفقیت توسط درگاه Plisio انجام شد.",
                )
            err_msg = data.get("message") or body.get("message") or f"HTTP {resp.status_code}"
            logger.warning("Plisio instant payout failed: %s", err_msg)
            return GatewayPayoutResult(
                ok=False,
                status="pending",
                message=f"خطای درگاه تسویه آنی Plisio ({err_msg})؛ رکورد در صف CMS ثبت شد.",
            )
        except Exception as exc:
            logger.exception("Plisio payout error: %s", exc)
            return GatewayPayoutResult(
                ok=False,
                status="pending",
                message="خطای شبکه در تسویه آنی Plisio؛ رکورد در صف CMS ثبت شد.",
            )

    payout_key = os.getenv("OXAPAY_PAYOUT_API_KEY", "").strip()
    if not payout_key:
        return GatewayPayoutResult(
            ok=False,
            status="pending",
            message="کلید پرداخت خودکار (PLISIO_SECRET_KEY / OXAPAY_PAYOUT_API_KEY) تنظیم نشده است؛ تسویه در صف CMS قرار گرفت.",
        )

    ox_network = _OXAPAY_NETWORK_MAP.get(network.strip().upper(), network.strip().upper())
    payload: dict[str, Any] = {
        "address": address.strip(),
        "currency": currency.strip().upper() or "USDT",
        "network": ox_network,
        "amount": round(float(amount_usdt), 2),
        "description": description[:200],
    }
    if callback_url:
        payload["callback_url"] = callback_url

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                OXAPAY_PAYOUT_URL,
                headers={
                    "payout_api_key": payout_key,
                    "Content-Type": "application/json",
                },
                json=payload,
            )
        data = resp.json() if resp.content else {}
        inner = data.get("data") if isinstance(data.get("data"), dict) else data
        track_id = str(inner.get("track_id") or inner.get("trackId") or "")
        tx_hash = str(inner.get("txID") or inner.get("tx_hash") or track_id)

        if resp.status_code in (200, 201) and (track_id or data.get("status") in (200, "success")):
            return GatewayPayoutResult(
                ok=True,
                track_id=track_id,
                tx_hash=tx_hash,
                status="completed",
                message="واریز آنی کمیسیون با موفقیت توسط درگاه OxaPay انجام شد.",
            )

        err_msg = (
            data.get("message")
            or (data.get("error") or {}).get("message")
            or f"HTTP {resp.status_code}"
        )
        logger.warning("OxaPay instant payout failed: %s", err_msg)
        return GatewayPayoutResult(
            ok=False,
            status="pending",
            message=f"خطای درگاه تسویه آنی ({err_msg})؛ رکورد برای بررسی مدیر ثبت شد.",
        )
    except Exception as exc:
        logger.exception("OxaPay payout error: %s", exc)
        return GatewayPayoutResult(
            ok=False,
            status="pending",
            message="خطای شبکه در تسویه آنی؛ رکورد در صف CMS ثبت شد.",
        )
