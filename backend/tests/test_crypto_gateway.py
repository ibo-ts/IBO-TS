"""Unit tests for No-KYC Instant Crypto Gateway (OxaPay / Plisio)."""

import hashlib
import hmac
import json

import pytest

from core.crypto_gateway import (
    create_gateway_invoice,
    execute_instant_payout,
    execute_trybit_withdrawal,
    get_active_gateway,
    verify_cryptocloud_jwt,
    verify_oxapay_hmac,
    verify_plisio_hmac,
)
from core.affiliate_settlement_scheduler import compute_owner_instant_share


def test_get_active_gateway_fail_closed(monkeypatch):
    monkeypatch.delenv("CRYPTOCLOUD_API_KEY", raising=False)
    monkeypatch.delenv("CRYPTOCLOUD_SHOP_ID", raising=False)
    monkeypatch.delenv("OXAPAY_MERCHANT_API_KEY", raising=False)
    monkeypatch.delenv("PLISIO_SECRET_KEY", raising=False)
    monkeypatch.delenv("CRYPTO_GATEWAY_PROVIDER", raising=False)
    assert get_active_gateway() is None


def test_get_active_gateway_prefers_configured(monkeypatch):
    monkeypatch.delenv("CRYPTOCLOUD_API_KEY", raising=False)
    monkeypatch.delenv("CRYPTOCLOUD_SHOP_ID", raising=False)
    monkeypatch.delenv("CRYPTO_GATEWAY_PROVIDER", raising=False)
    monkeypatch.setenv("OXAPAY_MERCHANT_API_KEY", "oxa_test_key")
    monkeypatch.delenv("PLISIO_SECRET_KEY", raising=False)
    assert get_active_gateway() == "oxapay"

    monkeypatch.setenv("PLISIO_SECRET_KEY", "plisio_test_key")
    monkeypatch.setenv("CRYPTO_GATEWAY_PROVIDER", "plisio")
    assert get_active_gateway() == "plisio"


def test_verify_oxapay_hmac(monkeypatch):
    secret = "oxa_merchant_secret_123"
    monkeypatch.setenv("OXAPAY_MERCHANT_API_KEY", secret)
    raw = json.dumps({"track_id": "12345", "status": "Paid", "order_id": "IBO-1"}).encode()
    valid_sig = hmac.new(secret.encode(), raw, hashlib.sha512).hexdigest()

    assert verify_oxapay_hmac(raw, valid_sig) is True
    assert verify_oxapay_hmac(raw, "0" * 128) is False
    assert verify_oxapay_hmac(raw, "") is False


def test_verify_plisio_hmac(monkeypatch):
    secret = "plisio_secret_456"
    monkeypatch.setenv("PLISIO_SECRET_KEY", secret)
    data = {"txn_id": "tx_99", "status": "completed", "order_number": "IBO-2"}
    ordered = {k: data[k] for k in sorted(data.keys())}
    serialized = json.dumps(ordered, separators=(",", ":"), ensure_ascii=False)
    valid_hash = hmac.new(secret.encode(), serialized.encode(), hashlib.sha1).hexdigest()

    assert verify_plisio_hmac({**data, "verify_hash": valid_hash}) is True
    assert verify_plisio_hmac({**data, "verify_hash": "bad_hash"}) is False


def test_verify_cryptocloud_jwt(monkeypatch):
    import base64
    secret = "cc_secret_key_789"
    monkeypatch.setenv("CRYPTOCLOUD_SECRET_KEY", secret)
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")
    hdr = b64(json.dumps({"typ": "JWT", "alg": "HS256"}).encode())
    pld = b64(json.dumps({"id": "INV-123"}).encode())
    sig = b64(hmac.new(secret.encode(), f"{hdr}.{pld}".encode(), hashlib.sha256).digest())
    token = f"{hdr}.{pld}.{sig}"
    assert verify_cryptocloud_jwt(token) is True
    assert verify_cryptocloud_jwt("invalid.jwt.token") is False
    assert verify_cryptocloud_jwt("") is False


@pytest.mark.asyncio
async def test_create_invoice_and_payout_fail_closed_without_keys(monkeypatch):
    monkeypatch.delenv("CRYPTOCLOUD_API_KEY", raising=False)
    monkeypatch.delenv("CRYPTOCLOUD_SHOP_ID", raising=False)
    monkeypatch.delenv("OXAPAY_MERCHANT_API_KEY", raising=False)
    monkeypatch.delenv("PLISIO_SECRET_KEY", raising=False)
    monkeypatch.delenv("OXAPAY_PAYOUT_API_KEY", raising=False)

    inv = await create_gateway_invoice(
        order_id="IBO-1",
        amount_usdt=30.0,
        email="user@ibo-ts.com",
        callback_url="https://ibo-ts.com/api/v1/subscriptions/webhook/oxapay",
        return_url="https://ibo-ts.com/?payment=success",
        description="Test",
    )
    assert inv.ok is False
    assert inv.gateway == "none"

    payout = await execute_instant_payout(
        amount_usdt=4.5,
        address="TQa1Tzz3yre7CJE9D2QHioNtPy9hhFkepo",
    )
    assert payout.ok is False
    assert payout.status == "pending"

    monkeypatch.delenv("TRYBIT_WITHDRAWAL_API_KEY", raising=False)
    tb = await execute_trybit_withdrawal(
        amount_usdt=84.0,
        address="TQa1Tzz3yre7CJE9D2QHioNtPy9hhFkepo",
    )
    assert tb.ok is False
    assert tb.status == "pending"


def test_compute_owner_instant_share_16pct_reserve():
    # Referred purchase: 16% reserved (15% affiliate + 1% buffer), 84% instant to owner
    owner_share, reserve = compute_owner_instant_share(100.0, has_referrer=True)
    assert owner_share == 84.0
    assert reserve == 16.0

    # Direct purchase (no referrer): 100% instant to owner, 0% reserve
    owner_direct, reserve_direct = compute_owner_instant_share(100.0, has_referrer=False)
    assert owner_direct == 100.0
    assert reserve_direct == 0.0
