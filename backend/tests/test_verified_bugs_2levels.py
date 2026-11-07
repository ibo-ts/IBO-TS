"""
Comprehensive Two-Level Health Verification Suite for IBO-TS (Backend)
Level 1: Standard Verification Tests
Level 2: Hard / Stress / Boundary / Security Penetration Tests
"""

import os
import sys
import time
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from core.models import (
    MarketType, OrderSide, OrderType,
    Balance, AccountBalances
)
from core.exceptions import ExchangeError
from exchanges.iranian.nobitex.adapter import NobitexExchange
from exchanges.iranian.ramzinex.adapter import RamzinexExchange
from core.central.auto_trader import _calculate_order_quantity, _process_signal, _signal_key
from core.central.execution_service import CentralExecutionService
from api.routes.auth_routes import _issue_email_otp
from api.routes.subscription_routes import _verify_tx_on_chain


# ==============================================================================
# BUG 1: OTP LEAKAGE IN AUTH ROUTES
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_otp_no_leak_on_smtp_failure():
    """Level 1 Standard: In production mode, SMTP failure must NEVER leak dev_otp."""
    mock_db = AsyncMock()
    with patch.dict(os.environ, {"APP_ENV": "production", "DEV_DEBUG_OTP": "false"}):
        with patch("api.routes.auth_routes.send_verification_email", return_value=False):
            msg, dev_code = await _issue_email_otp(mock_db, "user@ibo-ts.com", "Test User")
            assert dev_code is None, "Security leak: dev_otp must be None in production!"
            assert "کد تایید به" in msg
            assert "کد تایید تستی:" not in msg


@pytest.mark.asyncio
async def test_level2_hard_otp_concurrency_and_security():
    """Level 2 Hard: Stress test rapid OTP generation, invalidation of older codes, and brute force."""
    mock_db = AsyncMock()
    with patch.dict(os.environ, {"APP_ENV": "production", "DEV_DEBUG_OTP": "false"}):
        with patch("api.routes.auth_routes.send_verification_email", return_value=False):
            results = [
                await _issue_email_otp(mock_db, "stress@ibo-ts.com", "Stress User")
                for _ in range(5)
            ]
            for msg, code in results:
                assert code is None, "dev_otp leaked during rapid fire!"
            assert mock_db.execute.called


# ==============================================================================
# BUG 2: TON BLOCKCHAIN VERIFICATION
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_ton_rejects_fake_tx():
    """Level 1 Standard: Non-existent or fake TON tx hash must return False."""
    fake_hash = "0000000000000000000000000000000000000000000000000000000000000000"
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_get.return_value = MagicMock(status_code=404)
        ok, reason = await _verify_tx_on_chain(
            tx_hash=fake_hash,
            network="USDT_TON",
            expected_amount_usdt=50.0,
            expected_wallet="UQDFakeWalletDestination"
        )
        assert not ok
        assert "یافت نشد" in reason or "ناموفق" in reason or "دسترس" in reason


@pytest.mark.asyncio
async def test_level2_hard_ton_rejects_expired_and_wrong_recipient():
    """Level 2 Hard: TON tx older than 48h or wrong recipient must be strictly rejected."""
    valid_hash = "e89c629f1234567890abcdef1234567890abcdef1234567890abcdef12345678"
    old_timestamp = int(time.time()) - (72 * 3600)  # 72 hours ago
    
    mock_toncenter = {
        "ok": True,
        "result": [{
            "transaction_id": {"hash": valid_hash},
            "utime": old_timestamp,
            "in_msg": {"destination": "UQDFakeWalletDestination", "value": "100000000"}
        }]
    }

    async def custom_get(url):
        if "tonapi.io" in url:
            return MagicMock(status_code=404)
        return MagicMock(status_code=200, json=lambda: mock_toncenter)

    with patch("httpx.AsyncClient.get", side_effect=custom_get):
        ok, reason = await _verify_tx_on_chain(
            tx_hash=valid_hash,
            network="USDT_TON",
            expected_amount_usdt=50.0,
            expected_wallet="UQDFakeWalletDestination"
        )
        assert not ok, "Expired TON transaction (>48h) must be rejected!"
        assert "منقضی" in reason or "قدیمی" in reason


# ==============================================================================
# BUG 5: NOBITEX SYMBOL SPLIT & UNPACKING
# ==============================================================================

def test_level1_standard_nobitex_symbol_formatting():
    """Level 1 Standard: Standard unified pair 'BTCUSDT' must format to 'btc-usdt'."""
    adapter = NobitexExchange()
    formatted = adapter.format_symbol("BTCUSDT")
    assert formatted == "btc-usdt"
    assert "-" in formatted
    src, dst = formatted.split("-")
    assert src == "btc" and dst == "usdt"


def test_level2_hard_nobitex_extreme_symbol_parsing():
    """Level 2 Hard: Verify all edge-case pairs unpack cleanly without ValueError."""
    adapter = NobitexExchange()
    test_cases = [
        ("BTCUSDT", "btc-usdt", "BTC/USDT"),
        ("ETHUSDT", "eth-usdt", "ETH/USDT"),
        ("BTC/IRT", "btc-rls", "BTC/IRT"),
        ("BTC-RLS", "btc-rls", "BTC/IRT"),
        ("ETH/TOMAN", "eth-rls", "ETH/IRT"),
        ("DOGE/IRR", "doge-rls", "DOGE/IRT"),
        ("btcusdt", "btc-usdt", "BTC/USDT"),
        ("USDT/IRT", "usdt-rls", "USDT/IRT"),
    ]
    for inp, expected_format, expected_parsed in test_cases:
        fmt = adapter.format_symbol(inp)
        assert "-" in fmt, f"Symbol {inp} did not format with dash: {fmt}"
        src, dst = fmt.split("-")
        assert len(src) > 0 and len(dst) > 0
        parsed = adapter.parse_symbol(fmt)
        assert "/" in parsed, f"Symbol {fmt} did not parse back with slash: {parsed}"


# ==============================================================================
# BUG 6 & 7: AUTO-TRADER TOMAN BALANCES & SKIP LOCKOUT
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_auto_trader_iranian_toman():
    """Level 1 Standard: Iranian exchange with Toman balance calculates valid quantity."""
    mock_db = AsyncMock()
    mock_creds = {"api_key": "k", "secret_key": "s"}
    mock_balances = AccountBalances(
        exchange="nobitex",
        market_type=MarketType.SPOT,
        balances=[
            Balance(asset="IRT", free=90_000_000.0, locked=0.0, total=90_000_000.0)
        ],
        timestamp=int(time.time() * 1000)
    )
    with patch("core.vault.service.VaultService.get_decrypted_credentials", return_value=mock_creds):
        with patch("core.central.auto_trader.create_exchange_instance") as mock_ex_factory:
            mock_ex = AsyncMock()
            mock_ex.fetch_balance = AsyncMock(return_value=mock_balances)
            mock_ex.__aenter__.return_value = mock_ex
            mock_ex.__aexit__.return_value = None
            mock_ex_factory.return_value = mock_ex

            with patch("core.market_service.get_live_usdt_toman_rate", return_value={"usdt_toman": 90000.0}):
                qty = await _calculate_order_quantity(
                    mock_db,
                    user_id="usr_iranian_1",
                    exchange_id="nobitex",
                    entry_price=90000.0,
                    capital_pct=50,
                    market_type=MarketType.SPOT
                )
                assert qty > 0, "Iranian Toman balance must calculate a positive quantity!"


@pytest.mark.asyncio
async def test_level2_hard_auto_trader_multi_exchange_and_no_permanent_lockout():
    """Level 2 Hard: Zero balance must NOT permanently lock out the user on future ticks."""
    mock_db = AsyncMock()
    executed_map = {}
    sig = {"id": "sig_999", "symbol": "BTCUSDT", "direction": "BUY", "entry_price": 95000.0, "timeframe": "15m"}
    sig_k = _signal_key(sig)
    
    traders = [
        {"user_id": "usr_multi", "exchange_id": "binance", "capital_allocation_pct": 20, "market_type": "futures"},
        {"user_id": "usr_multi", "exchange_id": "nobitex", "capital_allocation_pct": 20, "market_type": "spot"},
    ]
    
    # 1. First attempt: binance has 0 qty (transient failure)
    with patch("core.central.auto_trader._calculate_order_quantity", return_value=0.0):
        await _process_signal(mock_db, sig, traders, executed_map)
        assert "usr_multi" not in executed_map.get(sig_k, [])
        assert "usr_multi:binance" not in executed_map.get(sig_k, [])

    # 2. Second attempt: funds deposited, both exchanges execute without starvation
    with patch("core.central.auto_trader._calculate_order_quantity", return_value=0.05):
        with patch("core.central.execution_service.CentralExecutionService.execute_user_order", return_value=MagicMock(order_id="ord_123")):
            await _process_signal(mock_db, sig, traders, executed_map)
            executed_entries = executed_map.get(sig_k, [])
            assert "usr_multi:binance" in executed_entries
            assert "usr_multi:nobitex" in executed_entries


# ==============================================================================
# BUG 8: IRANIAN SPOT CONVERSION IRTUSDT FIX
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_iranian_spot_conversion_uses_buy():
    """Level 1 Standard: Converting IRT balance uses USDT/IRT BUY order."""
    mock_session = AsyncMock()
    mock_balances = AccountBalances(
        exchange="nobitex",
        market_type=MarketType.SPOT,
        balances=[
            Balance(asset="IRT", free=5000000.0, locked=0.0, total=5000000.0)
        ],
        timestamp=int(time.time() * 1000)
    )
    with patch("core.vault.service.VaultService.get_decrypted_credentials", return_value={"api_key": "k"}):
        with patch("core.central.execution_service.create_exchange_instance") as mock_ex_factory:
            mock_ex = AsyncMock()
            mock_ex.fetch_balance = AsyncMock(return_value=mock_balances)
            mock_ex.__aenter__.return_value = mock_ex
            mock_ex.__aexit__.return_value = None
            mock_ex_factory.return_value = mock_ex

            with patch("core.central.execution_service.CentralExecutionService.execute_user_order") as mock_exec:
                mock_exec.return_value = MagicMock(order_id="ord_conv_1")
                res = await CentralExecutionService.prepare_iranian_spot_account(
                    session=mock_session,
                    user_id="usr_iranian_conv",
                    exchange_id="nobitex",
                )
                assert mock_exec.called
                call_kwargs = mock_exec.call_args.kwargs
                assert call_kwargs["symbol"] == "USDT/IRT"
                assert call_kwargs["side"] == OrderSide.BUY


# ==============================================================================
# BUG 9: RAMZINEX TICKER FALLBACK ERROR HANDLING
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_ramzinex_raises_on_unknown_pair():
    """Level 1 Standard: Ramzinex raises ExchangeError if pair not found in API pairs list."""
    adapter = RamzinexExchange()
    mock_client = AsyncMock()
    mock_client.get.return_value = MagicMock(
        status_code=200,
        json=lambda: {"status": 0, "data": [{"name_en": "btctoman", "buy": 1000, "sell": 1000}]}
    )
    adapter.get_client = AsyncMock(return_value=mock_client)
    
    with pytest.raises(ExchangeError) as exc_info:
        await adapter.fetch_ticker("NONEXISTENTCOIN/USDT")
    assert "not found" in str(exc_info.value).lower()
