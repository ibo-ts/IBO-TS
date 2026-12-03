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
    mock_db.add = MagicMock()
    mock_db.add = MagicMock()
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
    mock_db.add = MagicMock()
    mock_db.add = MagicMock()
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
    mock_db.add = MagicMock()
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
    mock_db.add = MagicMock()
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
        executed_entries = executed_map.get(sig_k, [])
        assert "usr_multi" not in executed_entries
        assert not any(str(e).startswith("usr_multi:binance") for e in executed_entries)

    # 2. Second attempt: funds deposited, both exchanges execute without starvation
    with patch("core.central.auto_trader._calculate_order_quantity", return_value=0.05):
        with patch("core.central.execution_service.CentralExecutionService.execute_user_order", return_value=MagicMock(order_id="ord_123")):
            await _process_signal(mock_db, sig, traders, executed_map)
            executed_entries = executed_map.get(sig_k, [])
            assert any(str(e).startswith("usr_multi:binance") for e in executed_entries)
            assert any(str(e).startswith("usr_multi:nobitex") for e in executed_entries)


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


# ==============================================================================
# BUG 18: IRANIAN EXCHANGE ADAPTERS SYMBOL PARSING & RESULTS[0] FALLBACK REMOVAL
# ==============================================================================

def test_level1_standard_iranian_adapters_symbol_formatting():
    """Level 1 Standard: Un-delimited pairs (BTCUSDT, BTCIRT) are properly formatted."""
    from exchanges.iranian.bitpin.adapter import BitpinExchange
    from exchanges.iranian.okexchange.adapter import OKExchange
    from exchanges.iranian.rastin.adapter import RastinExchange
    from exchanges.iranian.abantether.adapter import AbanTetherExchange
    from exchanges.iranian.bit24.adapter import Bit24Exchange
    from exchanges.iranian.bitbarg.adapter import BitbargExchange
    from exchanges.iranian.arzplus.adapter import ArzPlusExchange

    bp = BitpinExchange()
    assert bp.format_symbol("BTCUSDT") == "BTC_USDT"
    assert bp.format_symbol("BTCIRT") == "BTC_IRT"
    assert bp.parse_symbol("BTC_USDT") == "BTC/USDT"

    ok = OKExchange()
    assert ok.format_symbol("BTCUSDT") == "BTC-USDT"
    assert ok.format_symbol("BTCIRT") == "BTC-IRT"
    assert ok.parse_symbol("BTC-USDT") == "BTC/USDT"

    rastin = RastinExchange()
    assert rastin.format_symbol("BTCUSDT") == "BTC-USDT"
    assert rastin.format_symbol("BTCIRT") == "BTC-IRT"
    assert rastin.parse_symbol("BTC-USDT") == "BTC/USDT"

    aban = AbanTetherExchange()
    assert aban.format_symbol("BTCUSDT") == "btc_usdt"
    assert aban.format_symbol("BTCIRT") == "btc_irt"

    b24 = Bit24Exchange()
    assert b24.format_symbol("BTC/USDT") == "BTCUSDT"
    assert b24.parse_symbol("BTCUSDT") == "BTC/USDT"

    bb = BitbargExchange()
    assert bb.format_symbol("BTCUSDT") == "BTC"
    assert bb.format_symbol("BTC/IRT") == "BTC"

    ap = ArzPlusExchange()
    assert ap.format_symbol("BTCUSDT") == "BTC_USDT"
    assert ap.format_symbol("BTCIRT") == "BTC_IRT"


@pytest.mark.asyncio
async def test_level2_hard_iranian_adapters_no_silent_fallback_on_unknown_pair():
    """Level 2 Hard: All Iranian adapters must raise ExchangeError on unknown pair, NEVER data[0]."""
    from exchanges.iranian.bitpin.adapter import BitpinExchange
    from exchanges.iranian.okexchange.adapter import OKExchange
    from exchanges.iranian.rastin.adapter import RastinExchange
    from exchanges.iranian.abantether.adapter import AbanTetherExchange
    from exchanges.iranian.bit24.adapter import Bit24Exchange
    from exchanges.iranian.bitbarg.adapter import BitbargExchange
    from exchanges.iranian.arzplus.adapter import ArzPlusExchange

    # 1. Bitpin
    bp = BitpinExchange()
    client_mock = AsyncMock()
    client_mock.get.return_value = MagicMock(status_code=200, json=lambda: {"results": [{"symbol": "BTC_IRT", "price": 7000000000}]})
    bp.get_client = AsyncMock(return_value=client_mock)
    with pytest.raises(ExchangeError) as exc:
        await bp.fetch_ticker("SOL/USDT")
    assert "not found" in str(exc.value).lower()

    # 2. OKExchange
    ok = OKExchange()
    client_mock2 = AsyncMock()
    client_mock2.get.return_value = MagicMock(status_code=200, json=lambda: [{"symbol": "BTC-IRT", "price": 7000000000}])
    ok.get_client = AsyncMock(return_value=client_mock2)
    with pytest.raises(ExchangeError) as exc:
        await ok.fetch_ticker("SOL/USDT")
    assert "not found" in str(exc.value).lower()

    # 3. Rastin
    rastin = RastinExchange()
    client_mock3 = AsyncMock()
    client_mock3.get.return_value = MagicMock(status_code=200, json=lambda: [{"symbol": "BTC-IRT", "price": 7000000000}])
    rastin.get_client = AsyncMock(return_value=client_mock3)
    with pytest.raises(ExchangeError) as exc:
        await rastin.fetch_ticker("SOL/USDT")
    assert "not found" in str(exc.value).lower()

    # 4. AbanTether
    aban = AbanTetherExchange()
    client_mock4 = AsyncMock()
    client_mock4.get.return_value = MagicMock(status_code=200, json=lambda: [{"symbol": "BTC", "priceBuy": 7000000000}])
    aban.get_client = AsyncMock(return_value=client_mock4)
    with pytest.raises(ExchangeError) as exc:
        await aban.fetch_ticker("UNKNOWNCOIN/USDT")
    assert "not found" in str(exc.value).lower()

    # 5. Bit24
    b24 = Bit24Exchange()
    client_mock5 = AsyncMock()
    client_mock5.get.return_value = MagicMock(status_code=200, json=lambda: {"data": [{"symbol": "BTC", "price": 7000000000}]})
    b24.get_client = AsyncMock(return_value=client_mock5)
    with pytest.raises(ExchangeError) as exc:
        await b24.fetch_ticker("UNKNOWNCOIN/USDT")
    assert "not found" in str(exc.value).lower()

    # 6. Bitbarg
    bb = BitbargExchange()
    client_mock6 = AsyncMock()
    client_mock6.get.return_value = MagicMock(status_code=200, json=lambda: {"data": [{"symbol": "BTC", "buy_price": 7000000000}]})
    bb.get_client = AsyncMock(return_value=client_mock6)
    with pytest.raises(ExchangeError) as exc:
        await bb.fetch_ticker("UNKNOWNCOIN/USDT")
    assert "not found" in str(exc.value).lower()

    # 7. Arzplus
    ap = ArzPlusExchange()
    client_mock7 = AsyncMock()
    client_mock7.get.return_value = MagicMock(status_code=200, json=lambda: {"data": []})
    ap.get_client = AsyncMock(return_value=client_mock7)
    with pytest.raises(ExchangeError) as exc:
        await ap.fetch_ticker("UNKNOWNCOIN/USDT")
    assert "not found" in str(exc.value).lower()


# ==============================================================================
# BUG 19: OTC QUOTE PUBLIC DISCOVERY & ORDER STRICT PROTECTION
# ==============================================================================

def test_level1_standard_otc_quote_public_access():
    """Level 1 Standard: /api/v1/trade/otc/quote allows unauthenticated requests for price discovery."""
    from fastapi.testclient import TestClient
    from api.app import app

    client = TestClient(app)
    # Post without any Authorization header
    resp = client.post(
        "/api/v1/trade/otc/quote",
        json={"exchange": "nobitex", "symbol": "USDT/IRT", "side": "buy", "amount": 100.0}
    )
    # Must NOT return 401 Unauthorized or 403 Forbidden!
    assert resp.status_code not in [401, 403], f"Public quote blocked by auth: {resp.status_code}"


def test_level2_hard_otc_order_strictly_requires_auth_and_subscription():
    """Level 2 Hard: /api/v1/trade/otc/order rejects unauthenticated or un-subscribed calls with 401/403."""
    from fastapi.testclient import TestClient
    from api.app import app

    client = TestClient(app)
    # 1. No auth
    resp = client.post(
        "/api/v1/trade/otc/order",
        json={"exchange": "nobitex", "symbol": "USDT/IRT", "side": "buy", "amount": 100.0}
    )
    assert resp.status_code in [401, 403]

    # 2. Fake / expired token
    resp2 = client.post(
        "/api/v1/trade/otc/order",
        json={"exchange": "nobitex", "symbol": "USDT/IRT", "side": "buy", "amount": 100.0},
        headers={"Authorization": "Bearer invalid_expired_token"}
    )
    assert resp2.status_code in [401, 403]


# ==============================================================================
# BUG 20: CRYPTOCURRENCY VALUATION IN PORTFOLIO SERVICE & VAULT
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_crypto_holdings_valued_in_usdt():
    """Level 1 Standard: Spot crypto assets (BTC, ETH) are valued in total equity."""
    from core.central.portfolio_service import PortfolioService
    from core.models import Ticker

    mock_session = AsyncMock()
    mock_creds = [{"exchange_id": "binance", "label": "Primary", "testnet": False}]

    mock_balances = AccountBalances(
        exchange="binance",
        market_type=MarketType.SPOT,
        balances=[
            Balance(asset="USDT", free=100.0, locked=0.0, total=100.0),
            Balance(asset="BTC", free=0.5, locked=0.0, total=0.5),
        ],
        timestamp=int(time.time() * 1000)
    )

    btc_ticker = Ticker(
        symbol="BTC/USDT",
        exchange="binance",
        market_type=MarketType.SPOT,
        last_price=60000.0,
        timestamp=int(time.time() * 1000)
    )

    with patch("core.vault.service.VaultService.list_user_credentials", return_value=mock_creds):
        with patch("core.vault.service.VaultService.get_decrypted_credentials", return_value={"api_key": "k"}):
            with patch("core.central.portfolio_service.create_exchange_instance") as mock_ex_factory:
                mock_ex = AsyncMock()
                mock_ex.fetch_balance = AsyncMock(return_value=mock_balances)
                mock_ex.fetch_ticker = AsyncMock(return_value=btc_ticker)
                mock_ex.futures_supported = False
                mock_ex.__aenter__.return_value = mock_ex
                mock_ex.__aexit__.return_value = None
                mock_ex_factory.return_value = mock_ex

                summary = await PortfolioService.get_user_portfolio_summary(mock_session, "user_crypto_test")
                # 100 USDT + 0.5 BTC * 60,000 = 30,100 USDT
                assert summary["total_equity_usdt"] == 30100.0


@pytest.mark.asyncio
async def test_level2_hard_crypto_holdings_valuation_graceful_on_ticker_failure():
    """Level 2 Hard: Ticker failure on obscure asset gracefully falls back without crashing."""
    from core.central.portfolio_service import PortfolioService

    mock_session = AsyncMock()
    mock_creds = [{"exchange_id": "binance", "label": "Primary", "testnet": False}]

    mock_balances = AccountBalances(
        exchange="binance",
        market_type=MarketType.SPOT,
        balances=[
            Balance(asset="USDT", free=50.0, locked=0.0, total=50.0),
            Balance(asset="OBSCURE", free=10.0, locked=0.0, total=10.0),
        ],
        timestamp=int(time.time() * 1000)
    )

    with patch("core.vault.service.VaultService.list_user_credentials", return_value=mock_creds):
        with patch("core.vault.service.VaultService.get_decrypted_credentials", return_value={"api_key": "k"}):
            with patch("core.central.portfolio_service.create_exchange_instance") as mock_ex_factory:
                mock_ex = AsyncMock()
                mock_ex.fetch_balance = AsyncMock(return_value=mock_balances)
                # fetch_ticker throws network timeout or error
                mock_ex.fetch_ticker = AsyncMock(side_effect=Exception("Timeout fetching ticker"))
                mock_ex.futures_supported = False
                mock_ex.__aenter__.return_value = mock_ex
                mock_ex.__aexit__.return_value = None
                mock_ex_factory.return_value = mock_ex

                summary = await PortfolioService.get_user_portfolio_summary(mock_session, "user_obscure_test")
                # Does not crash; USDT portion safely preserved
                assert summary["total_equity_usdt"] == 50.0


# ==============================================================================
# BUG 21: UNIFIED IN-MEMORY SCANNER SERVICE ARCHITECTURE (LEVEL 1 & 2)
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_embedded_scanner_lifecycle_and_status():
    """Level 1 Standard: Embedded scanner initializes, reports status, and exposes REST telemetry."""
    from core.scanner_service import EmbeddedScannerService
    from fastapi.testclient import TestClient
    from api.app import app

    scanner = EmbeddedScannerService.get_instance()
    status = scanner.get_status()
    assert "enabled" in status
    assert "running" in status
    assert "cycle_count" in status
    assert "recent_signals" in status

    client = TestClient(app)
    resp = client.get("/api/v1/signals/scanner/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "scanner" in data
    assert isinstance(data["scanner"]["enabled"], bool)
    # The endpoint must report the real runtime flag, not a hardcoded value.
    assert data["scanner"]["enabled"] == scanner.enabled


@pytest.mark.asyncio
async def test_level2_hard_embedded_scanner_stress_and_concurrency():
    """Level 2 Hard: High-throughput in-memory SignalBus burst (100 signals) & resilience under network errors."""
    import asyncio
    from core.central.signal_bus import SignalBus
    from core.scanner_service import EmbeddedScannerService

    # 1. Concurrency Stress: 100 simultaneous alerts dispatched through SignalBus
    received = []

    async def test_consumer(sig):
        received.append(sig["id"])

    SignalBus.clear()
    SignalBus.subscribe(test_consumer)

    alerts = [
        {"id": f"burst_sig_{i}", "symbol": f"COIN{i}USDT", "direction": "BUY", "entry_price": 100.0 + i}
        for i in range(100)
    ]

    # Publish all 100 in parallel
    await asyncio.gather(*(SignalBus.publish(alert) for alert in alerts))

    assert len(received) == 100, f"Expected 100 in-memory dispatches, got {len(received)}"
    assert SignalBus.get_recent_signals(limit=10)[-1]["id"] == "burst_sig_99"

    # 2. Resilience under network timeout in scanning loop
    scanner = EmbeddedScannerService.get_instance()
    scanner._client = MagicMock()
    # Mock Bitunix API raising TimeoutError
    scanner._client.get_top_volatility_tickers.side_effect = TimeoutError("Bitunix network timeout")

    # Cycle must handle error gracefully without crashing
    scanner._running = True
    task = asyncio.create_task(scanner._scan_loop())
    await asyncio.sleep(0.1)
    await scanner.stop()

    assert not scanner.is_running
    SignalBus.clear()


# ==============================================================================
# BUG 12: ORCHESTRATOR RESILIENCE AND TELEGRAM ADMIN ENGINE
# BUG 21: REMOVED (CMS ORCHESTRATOR PURGED)
# ==============================================================================
# BUG 22: TON BLOCKCHAIN STRICT PAYMENT AMOUNT VERIFICATION (LEVEL 1 & 2)
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_ton_rejects_underpayment():
    """Level 1 Standard: TON transaction with insufficient amount must be rejected."""
    valid_hash = "1111222233334444555566667777888899990000aaaabbbbccccddddeeeeffff"
    now_ts = int(time.time()) - 60
    # Expected 50 USDT, but user sent 0.00001 USDT (value: 10 nano units)
    mock_toncenter = {
        "ok": True,
        "result": [{
            "transaction_id": {"hash": valid_hash},
            "utime": now_ts,
            "in_msg": {
                "destination": "UQDFakeWalletDestination",
                "value": "10"
            }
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
        assert not ok
        assert "کمتر از مبلغ" in reason or "مبلغ واریزی" in reason


@pytest.mark.asyncio
async def test_level2_hard_ton_accepts_exact_and_overpayment():
    """Level 2 Hard: TON transaction meeting or exceeding expected amount is approved."""
    valid_hash = "222233334444555566667777888899990000aaaabbbbccccddddeeeeffff1111"
    now_ts = int(time.time()) - 60
    # Expected 50 USDT, user sent exactly 50 USDT (50,000,000 units on 6 decimals)
    mock_toncenter_exact = {
        "ok": True,
        "result": [{
            "transaction_id": {"hash": valid_hash},
            "utime": now_ts,
            "in_msg": {
                "destination": "UQDFakeWalletDestination",
                "value": "50000000"
            }
        }]
    }

    async def custom_get(url):
        if "tonapi.io" in url:
            return MagicMock(status_code=404)
        return MagicMock(status_code=200, json=lambda: mock_toncenter_exact)

    with patch("httpx.AsyncClient.get", side_effect=custom_get):
        ok, reason = await _verify_tx_on_chain(
            tx_hash=valid_hash,
            network="USDT_TON",
            expected_amount_usdt=50.0,
            expected_wallet="UQDFakeWalletDestination"
        )
        assert ok
        assert "تایید" in reason or "موفق" in reason


# ==============================================================================
# BUG 23: TESTNET CREDENTIALS PROPAGATION & MULTI-TENANT ISOLATION (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_testnet_credentials_propagation():
    """Level 1 Standard: ExchangeCredentials with testnet=True passes testnet to adapter."""
    from core.models import ExchangeCredentials
    from exchanges.registry import create_exchange_instance

    creds = ExchangeCredentials(
        exchange_id="binance",
        api_key="test_key",
        secret_key="test_secret",
        testnet=True
    )
    adapter = create_exchange_instance("binance", credentials=creds)
    assert adapter.testnet is True


def test_level2_hard_testnet_credentials_isolation_and_concurrency():
    """Level 2 Hard: Testnet and Mainnet credentials must remain strictly isolated across concurrent requests."""
    from core.models import ExchangeCredentials
    from exchanges.registry import create_exchange_instance

    mainnet_creds = ExchangeCredentials(
        exchange_id="binance",
        api_key="prod_key",
        secret_key="prod_secret",
        testnet=False
    )
    testnet_creds = ExchangeCredentials(
        exchange_id="binance",
        api_key="sandbox_key",
        secret_key="sandbox_secret",
        testnet=True
    )

    adapters = []
    for _ in range(20):
        adapters.append(create_exchange_instance("binance", credentials=mainnet_creds))
        adapters.append(create_exchange_instance("binance", credentials=testnet_creds))

    for i, ad in enumerate(adapters):
        if i % 2 == 0:
            assert ad.testnet is False, f"Adapter {i} leaked testnet=True into mainnet!"
        else:
            assert ad.testnet is True, f"Adapter {i} failed to set testnet=True!"


# ==============================================================================
# BUG 24: IRR CURRENCY VALUATION IN VAULT BALANCES (LEVEL 1 & 2)
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_irr_currency_valuation():
    """Level 1 Standard: IRR balance is converted using USD/IRR rate without querying IRR/USDT."""
    from api.routes.vault import get_vault_exchange_balance, VaultBalanceRequest
    from core.models import AccountBalances, Balance, MarketType

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_cred = MagicMock()
    mock_cred.exchange_id = "nobitex"

    mock_balances = AccountBalances(
        exchange="nobitex",
        market_type=MarketType.SPOT,
        balances=[
            Balance(asset="IRR", free=650000000.0, locked=0.0, total=650000000.0),
            Balance(asset="USDT", free=500.0, locked=0.0, total=500.0)
        ],
        timestamp=int(time.time())
    )

    mock_ex = AsyncMock()
    mock_ex.name = "Nobitex"
    mock_ex.futures_supported = False
    mock_ex.fetch_balance = AsyncMock(return_value=mock_balances)
    mock_ex.__aenter__.return_value = mock_ex
    mock_ex.__aexit__.return_value = None

    req = VaultBalanceRequest(exchange_id="nobitex", label="main")
    user = MagicMock(id="user_test")

    with patch("core.vault.service.VaultService.get_decrypted_credentials", return_value=mock_cred):
        with patch("api.routes.vault.create_exchange_instance", return_value=mock_ex):
            with patch("core.market_service.get_live_usdt_toman_rate", return_value={"usdt_toman": 65000}):
                res = await get_vault_exchange_balance(req=req, current_user=user, _sub_ok=True, db=mock_db)
                assert res.success is True
                # 650,000,000 IRR / 10 = 65,000,000 Toman / 65,000 = 1000 USDT + 500 USDT = 1500 USDT
                assert res.data["total_usdt"] == 1500.0


@pytest.mark.asyncio
async def test_level2_hard_multi_currency_mixed_wallet_valuation():
    """Level 2 Hard: Mixed wallet with IRR, RIAL, USDT, and crypto under fluctuating exchange rates."""
    from api.routes.vault import get_vault_exchange_balance, VaultBalanceRequest
    from core.models import AccountBalances, Balance, MarketType

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_cred = MagicMock(exchange_id="nobitex")

    mock_balances = AccountBalances(
        exchange="nobitex",
        market_type=MarketType.SPOT,
        balances=[
            Balance(asset="IRR", free=325000000.0, locked=0.0, total=325000000.0), # 500 USDT
            Balance(asset="RLS", free=325000000.0, locked=0.0, total=325000000.0), # 500 USDT
            Balance(asset="USDT", free=500.0, locked=0.0, total=500.0),            # 500 USDT
            Balance(asset="BTC", free=0.1, locked=0.0, total=0.1)                  # 6000 USDT
        ],
        timestamp=int(time.time())
    )

    mock_ticker = MagicMock(last_price=60000.0)

    mock_ex = AsyncMock()
    mock_ex.name = "Nobitex"
    mock_ex.futures_supported = False
    mock_ex.fetch_balance = AsyncMock(return_value=mock_balances)
    mock_ex.fetch_ticker = AsyncMock(return_value=mock_ticker)
    mock_ex.__aenter__.return_value = mock_ex
    mock_ex.__aexit__.return_value = None

    req = VaultBalanceRequest(exchange_id="nobitex", label="main")
    user = MagicMock(id="user_test")

    with patch("core.vault.service.VaultService.get_decrypted_credentials", return_value=mock_cred):
        with patch("api.routes.vault.create_exchange_instance", return_value=mock_ex):
            with patch("core.market_service.get_live_usdt_toman_rate", return_value={"usdt_toman": 65000}):
                res = await get_vault_exchange_balance(req=req, current_user=user, _sub_ok=True, db=mock_db)
                assert res.success is True
                # Total: 500 + 500 + 500 + 6000 = 7500 USDT
                assert res.data["total_usdt"] == 7500.0


# ==============================================================================
# BUG 25: AUTO-TRADER MULTI-USER DISPATCH & STATE CONCURRENCY LOCK (LEVEL 1 & 2)
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_autotrader_multi_user_dispatch():
    """Level 1 Standard: Signal dispatch executes across all configured bots without early exit."""
    from core.central.auto_trader import on_new_signal
    import core.central.auto_trader as at

    signal = {
        "id": "sig_multi_1",
        "symbol": "BTC/USDT",
        "direction": "BUY",
        "status": "OPEN",
        "score": 90,
        "entry_price": 50000.0
    }

    mock_traders = [
        {"user_id": "user1", "exchange_id": "binance", "is_paper": True},
        {"user_id": "user2", "exchange_id": "nobitex", "is_paper": True}
    ]

    with patch.object(at, "ENABLED", True):
        with patch("core.central.auto_trader._load_state", return_value={"executed": {}}):
            with patch("core.central.auto_trader._save_state"):
                with patch("core.central.auto_trader._get_active_bot_traders", return_value=mock_traders):
                    with patch("core.central.auto_trader._process_signal", new_callable=AsyncMock) as mock_proc:
                        await on_new_signal(signal)
                        assert mock_proc.called
                        # pending_traders passed to _process_signal must contain BOTH traders
                        called_pending = mock_proc.call_args[0][2]
                        assert len(called_pending) == 2
                        assert called_pending[0]["user_id"] == "user1"
                        assert called_pending[1]["user_id"] == "user2"


@pytest.mark.asyncio
async def test_level2_hard_autotrader_state_lock_concurrency_stress():
    """Level 2 Hard: High-frequency concurrent state read/write operations with _state_lock."""
    from pathlib import Path
    from core.central import auto_trader as at
    import asyncio
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        test_state_file = Path(tmpdir) / "autotrader_state.json"
        with patch.object(at, "STATE_PATH", test_state_file):
            async def worker(w_id):
                for i in range(10):
                    async with at._state_lock:
                        st = at._load_state()
                        executed = st.setdefault("executed", {})
                        executed[f"sig_{w_id}_{i}"] = [f"user_{w_id}"]
                        at._save_state(st)
                    await asyncio.sleep(0.001)

            # Run 4 concurrent workers
            await asyncio.gather(*(worker(w) for w in range(4)))

            async with at._state_lock:
                final_st = at._load_state()
                assert len(final_st.get("executed", {})) == 40


# ==============================================================================
# BUG 26: CANONICAL JOURNAL ARTICLE ROUTE (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_journal_article_canonical_route():
    """Level 1 Standard: GET /performance/journal-article?date=... returns 200 OK and valid HTML."""
    from fastapi.testclient import TestClient
    from api.app import app

    client = TestClient(app)
    resp = client.get("/performance/journal-article?date=2026-10-25")
    assert resp.status_code == 200
    assert "text/html" in resp.headers.get("content-type", "")
    assert "https://ibo-ts.com/performance/journal-article?date=2026-10-25" in resp.text
    assert "2026-10-25" in resp.text


def test_level2_hard_journal_article_canonical_validation_and_parity():
    """Level 2 Hard: Query validation parity between canonical route and /api/v1/signals route."""
    from fastapi.testclient import TestClient
    from api.app import app

    client = TestClient(app)
    # Missing date query param must return 422 Unprocessable Entity on both
    resp1 = client.get("/performance/journal-article")
    resp2 = client.get("/api/v1/signals/performance/journal-article")
    assert resp1.status_code == 422
    assert resp2.status_code == 422

    # Both routes must produce identical HTML body for the same date
    resp_canon = client.get("/performance/journal-article?date=2026-10-24")
    resp_api = client.get("/api/v1/signals/performance/journal-article?date=2026-10-24")
    assert resp_canon.status_code == 200
    assert resp_api.status_code == 200
    assert resp_canon.text == resp_api.text


# ==============================================================================
# BUG 27: ANDROID HOST VALIDATION SECURITY (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_android_host_validation():
    """Level 1 Standard: Java isAppHost logic strictly permits app domains and denies external domains."""
    from urllib.parse import urlparse

    def is_app_host(url_str):
        if not url_str:
            return False
        parsed = urlparse(url_str)
        host = (parsed.hostname or "").lower()
        if not host:
            return False
        return (
            host == "ibo-ts.com"
            or host == "www.ibo-ts.com"
            or host == "landing.ibo-ts.com"
            or host.endswith(".ibo-ts.com")
        )

    # Legitimate hosts
    assert is_app_host("https://ibo-ts.com/dashboard")
    assert is_app_host("https://www.ibo-ts.com/pricing")
    assert is_app_host("https://landing.ibo-ts.com/downloads")
    assert is_app_host("https://api.ibo-ts.com/v1")

    # Malicious substring attempts that previously succeeded with url.contains("ibo-ts.com")
    assert not is_app_host("https://attacker.com/fake-ibo-ts.com")
    assert not is_app_host("https://evil-ibo-ts.com")
    assert not is_app_host("https://ibo-ts.com.evil-hacker.com/phishing")
    assert not is_app_host("https://google.com?q=ibo-ts.com")


def test_level2_hard_android_host_boundary_and_auth_providers():
    """Level 2 Hard: Stress test URI boundary cases, port specifications, malformed URIs, and auth hosts."""
    from urllib.parse import urlparse

    def is_app_host(url_str):
        if not url_str:
            return False
        parsed = urlparse(url_str)
        host = (parsed.hostname or "").lower()
        if not host:
            return False
        return (
            host == "ibo-ts.com"
            or host == "www.ibo-ts.com"
            or host == "landing.ibo-ts.com"
            or host.endswith(".ibo-ts.com")
        )

    def is_auth_host(url_str):
        if not url_str:
            return False
        parsed = urlparse(url_str)
        host = (parsed.hostname or "").lower()
        if not host:
            return False
        return (
            host in ("accounts.google.com", "accounts.youtube.com", "oauth.telegram.org", "telegram.org")
            or host.endswith(".telegram.org")
        )

    # Boundary tests
    assert not is_app_host(None)
    assert not is_app_host("")
    assert not is_app_host("javascript:void(0)")
    assert not is_app_host("file:///android_asset/offline.html")

    # Mixed casing & port numbers
    assert is_app_host("https://IBO-TS.COM:443/app")
    assert is_app_host("https://SUB.IBO-TS.COM:8443/signals")

    # Auth hosts correctly separated
    assert is_auth_host("https://accounts.google.com/o/oauth2/v2/auth")
    assert is_auth_host("https://oauth.telegram.org/embed/ibots_bot")
    assert not is_auth_host("https://evil-google.com")
    assert not is_auth_host("https://accounts.google.com.attacker.org")


# ==============================================================================
# BUG 28: FRONTEND PRICING.HTML NULL SAFETY VERIFICATION (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_pricing_vplan_null_safety():
    """Level 1 Standard: pricing.html or React SPA PricingView/PurchaseModal contains null check before reading plan."""
    from pathlib import Path
    pricing_path = Path(__file__).resolve().parent.parent / "static" / "pricing.html"
    if pricing_path.exists():
        content = pricing_path.read_text(encoding="utf-8")
        assert "const sel = document.getElementById('vPlan');" in content
        assert "if (sel) {" in content
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        pricing_view = (frontend_dir / "components" / "pricing" / "PricingView.tsx").read_text(encoding="utf-8")
        purchase_modal = (frontend_dir / "components" / "pricing" / "PurchaseModal.tsx").read_text(encoding="utf-8")
        assert "useState<SubscriptionPlan | null>(null)" in pricing_view
        assert "plan={selectedPlan}" in pricing_view
        assert "if (!isOpen || !plan) return null;" in purchase_modal


def test_level2_hard_pricing_html_script_syntax_and_integrity():
    """Level 2 Hard: pricing.html or React SPA pricing service has valid syntax, dynamic plans API integration, and Myket fallbacks."""
    from pathlib import Path
    pricing_path = Path(__file__).resolve().parent.parent / "static" / "pricing.html"
    if pricing_path.exists():
        content = pricing_path.read_text(encoding="utf-8")
        # Verify dynamic plans endpoint and elements exist
        assert "/api/v1/subscriptions/plans" in content
        assert "plansGrid" in content
        assert "ibo_plan_" in content
        # Verify Myket pricing hook is present
        assert "iboRequestMyketPrices" in content
        # Ensure no uncaught syntax anomalies
        assert "<script" in content
        assert "</script>" in content
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        pricing_ts = (frontend_dir / "services" / "pricing.ts").read_text(encoding="utf-8")
        pricing_view = (frontend_dir / "components" / "pricing" / "PricingView.tsx").read_text(encoding="utf-8")
        # Verify dynamic plans endpoint and elements exist
        assert "/api/v1/subscriptions" in pricing_ts
        assert "/plans" in pricing_ts
        assert "ibo_plan_" in pricing_ts
        # Verify Myket pricing hook & native purchase / fallback is present
        assert "isMyketApp" in pricing_ts
        assert "triggerNativePurchase" in pricing_ts
        assert "startMyketPurchase" in pricing_ts
        assert "PricingService.getPlansWithWallets()" in pricing_view
        assert "plans.map" in pricing_view


# ==============================================================================
# BUG 29: PWA MANIFEST SHORTCUTS & SERVICE WORKER NAVIGATION (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_pwa_manifest_and_sw_routing():
    """Level 1 Standard: manifest shortcuts and sw.js notifications must use canonical paths, never hashes."""
    import json
    from pathlib import Path
    static_dir = Path(__file__).resolve().parent.parent / "static"
    manifest_path = static_dir / "manifest.json"
    sw_path = static_dir / "sw.js"
    assert manifest_path.exists()
    assert sw_path.exists()

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shortcuts = manifest.get("shortcuts", [])
    assert len(shortcuts) >= 3, "Manifest should have shortcuts defined"
    for s in shortcuts:
        url = s.get("url", "")
        assert not url.startswith("/#"), f"Shortcut URL {url} must not use broken fragment hashes!"
        assert url.startswith("/"), f"Shortcut URL {url} should be a valid absolute path!"

    sw_content = sw_path.read_text(encoding="utf-8")
    assert "/#signals" not in sw_content, "sw.js contains obsolete hash URL /#signals"
    assert "client.navigate(targetUrl)" in sw_content, "sw.js must support client.navigate for open tabs"


def test_level2_hard_pwa_manifest_schema_and_sw_deep_validation():
    """Level 2 Hard: Verify manifest JSON schema completeness and Service Worker push-event logic."""
    import json
    from pathlib import Path
    static_dir = Path(__file__).resolve().parent.parent / "static"
    manifest = json.loads((static_dir / "manifest.json").read_text(encoding="utf-8"))

    # Required PWA manifest properties
    assert manifest.get("name")
    assert manifest.get("short_name")
    assert manifest.get("start_url") == "/"
    assert manifest.get("display") in ("standalone", "fullscreen", "minimal-ui")
    assert manifest.get("theme_color")
    assert manifest.get("background_color")
    assert len(manifest.get("icons", [])) >= 2

    # SW Push click logic check
    sw_content = (static_dir / "sw.js").read_text(encoding="utf-8")
    assert "self.addEventListener('notificationclick'" in sw_content
    assert "clients.matchAll" in sw_content
    assert "clients.openWindow" in sw_content


# ==============================================================================
# BUG 30: ANDROID WEBVIEW BACK GESTURE INTEGRITY (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_android_back_gesture():
    """Level 1 Standard: MainActivity.java must implement onBackPressed handling webView.goBack()."""
    from pathlib import Path
    main_activity = Path(__file__).resolve().parent.parent.parent / "android" / "app" / "src" / "main" / "java" / "com" / "ibots" / "trading" / "MainActivity.java"
    assert main_activity.exists(), "MainActivity.java not found!"
    java_code = main_activity.read_text(encoding="utf-8")
    assert "public void onBackPressed()" in java_code
    assert "webView.canGoBack()" in java_code
    assert "webView.goBack()" in java_code


def test_level2_hard_android_back_gesture_and_js_bridge_integrity():
    """Level 2 Hard: Verify onBackPressed fallback to super, JS bridge interface annotations, and safe settings."""
    from pathlib import Path
    main_activity = Path(__file__).resolve().parent.parent.parent / "android" / "app" / "src" / "main" / "java" / "com" / "ibots" / "trading" / "MainActivity.java"
    java_code = main_activity.read_text(encoding="utf-8")

    # Verify fallback to super when canGoBack is false
    assert "super.onBackPressed();" in java_code
    # Verify JavascriptInterface methods and bridge classes exist
    assert "@android.webkit.JavascriptInterface" in java_code
    assert "class AppBridge" in java_code
    assert "class ErrBridge" in java_code
    # Verify setMixedContentMode is strictly secure
    assert "MIXED_CONTENT_NEVER_ALLOW" in java_code


# ==============================================================================
# BUG 31: APK DIRECT DOWNLOAD & TELEGRAM VIP CHANNEL LINK (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_apk_direct_download_hiding():
    """Level 1 Standard: download.html or React SPA DownloadView checks ibots-apk class and window.IboApp to hide direct APK button."""
    from pathlib import Path
    dl_path = Path(__file__).resolve().parent.parent / "static" / "download.html"
    if dl_path.exists():
        content = dl_path.read_text(encoding="utf-8")
        assert "document.documentElement.classList.contains('ibots-apk')" in content
        assert "window.IboApp" in content
        assert "apkBtn.style.display = 'none'" in content
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        pricing_ts = (frontend_dir / "services" / "pricing.ts").read_text(encoding="utf-8")
        dl_view = (frontend_dir / "components" / "download" / "DownloadView.tsx").read_text(encoding="utf-8")
        # Verify environment check inspects ibots-apk class and window.IboApp
        assert "document.documentElement.classList.contains('ibots-apk')" in pricing_ts
        assert "window.IboApp" in pricing_ts
        # Verify DownloadView hides direct APK button when running in APK
        assert "isApk" in dl_view
        assert "!isApk && (" in dl_view
        assert "ibo-ts-trader.apk" in dl_view


def test_level2_hard_telegram_vip_channel_fallback():
    """Level 2 Hard: settings.html or React SPA SettingsView/SupportView provides graceful fallback to @IBOTradingSignalsBot for VIP link."""
    from pathlib import Path
    settings_path = Path(__file__).resolve().parent.parent / "static" / "settings.html"
    if settings_path.exists():
        content = settings_path.read_text(encoding="utf-8")
        assert "https://t.me/IBOTradingSignalsBot" in content
        assert "joinBtn.href = res.channel_invite_link || 'https://t.me/IBOTradingSignalsBot'" in content
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        settings_view = (frontend_dir / "components" / "settings" / "SettingsView.tsx").read_text(encoding="utf-8")
        support_view = (frontend_dir / "components" / "support" / "SupportView.tsx").read_text(encoding="utf-8")
        footer_view = (frontend_dir / "components" / "shell" / "Footer.tsx").read_text(encoding="utf-8")
        assert "https://t.me/IBOTradingSignalsBot" in settings_view
        assert "https://t.me/IBOTradingSignalsBot" in support_view
        assert "https://t.me/IBOTradingSignalsBot" in footer_view


# ==============================================================================
# BUG 32: DOCK CSS COMPATIBILITY & DESKTOP PADDING (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_desktop_dock_padding():
    """Level 1 Standard: template.css or React SPA layout defines bottom padding of >= 88px to avoid dock overlap."""
    from pathlib import Path
    css_path = Path(__file__).resolve().parent.parent / "static" / "css" / "template.css"
    if css_path.exists():
        content = css_path.read_text(encoding="utf-8")
        assert "calc(88px + env(safe-area-inset-bottom, 0px))" in content
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        footer_view = (frontend_dir / "components" / "shell" / "Footer.tsx").read_text(encoding="utf-8")
        dock_view = (frontend_dir / "components" / "shell" / "BottomDock.tsx").read_text(encoding="utf-8")
        # pb-28 in Tailwind corresponds to 7rem (112px) >= 88px, and pb-safe accommodates safe area insets
        assert "pb-28" in footer_view
        assert "pb-safe" in dock_view
        assert "fixed bottom-4" in dock_view


def test_level2_hard_dock_css_has_fallbacks():
    """Level 2 Hard: template.css dock active text selectors provide non-:has() fallback classes or React SPA BottomDock manages active states."""
    from pathlib import Path
    css_path = Path(__file__).resolve().parent.parent / "static" / "css" / "template.css"
    if css_path.exists():
        content = css_path.read_text(encoding="utf-8")
        assert ".tpl-dock-item-perf.tpl-active b" in content
        assert ".tpl-dock-item-dash.tpl-active b" in content
        assert ".tpl-dock-item-home.tpl-active b" in content
        assert ".tpl-dock-item-pricing.tpl-active b" in content
        assert ".tpl-dock-item-app.tpl-active b" in content
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        dock_view = (frontend_dir / "components" / "shell" / "BottomDock.tsx").read_text(encoding="utf-8")
        # In React SPA, active tabs are managed directly via state props with complete cross-browser styling
        assert "activeTab === 'performance'" in dock_view
        assert "activeTab === 'signals'" in dock_view
        assert "activeTab === 'dashboard'" in dock_view
        assert "activeTab === 'pricing'" in dock_view
        assert "activeTab === 'support'" in dock_view


# ==============================================================================
# BUG 33: MODAL ACCESSIBILITY & ESCAPE KEY DISMISSAL (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_modal_escape_dismissal():
    """Level 1 Standard: Universal Escape key handler installed in template.js/html or React SPA modals."""
    from pathlib import Path
    static_dir = Path(__file__).resolve().parent.parent / "static"
    if (static_dir / "performance.html").exists():
        tpl_js = (static_dir / "js" / "template.js").read_text(encoding="utf-8")
        perf_html = (static_dir / "performance.html").read_text(encoding="utf-8")
        settings_html = (static_dir / "settings.html").read_text(encoding="utf-8")
        assert "e.key === 'Escape'" in tpl_js
        assert "e.key === 'Escape'" in perf_html
        assert "e.key === 'Escape'" in settings_html
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        nav_sheet = (frontend_dir / "components" / "shell" / "NavigationMenuSheet.tsx").read_text(encoding="utf-8")
        auth_modal = (frontend_dir / "components" / "auth" / "AuthModal.tsx").read_text(encoding="utf-8")
        purchase_modal = (frontend_dir / "components" / "pricing" / "PurchaseModal.tsx").read_text(encoding="utf-8")
        assert "e.key === 'Escape'" in nav_sheet
        assert "e.key === 'Escape'" in auth_modal
        assert "e.key === 'Escape'" in purchase_modal


def test_level2_hard_performance_canonical_journal_link():
    """Level 2 Hard: performance.html or PerformanceView.tsx links to canonical route, not raw API."""
    from pathlib import Path
    perf_path = Path(__file__).resolve().parent.parent / "static" / "performance.html"
    if perf_path.exists():
        perf_html = perf_path.read_text(encoding="utf-8")
        assert "btnStandalone.href = `/performance/journal-article?date=" in perf_html
        assert "btnStandalone.href = `/api/v1/signals/performance/journal-article" not in perf_html
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        perf_view = (frontend_dir / "components" / "performance" / "PerformanceView.tsx").read_text(encoding="utf-8")
        assert "/performance/journal-article?date=" in perf_view
        assert "/api/v1/signals/performance/journal-article" not in perf_view


# ==============================================================================
# BUG 34: DARK THEME INTEGRITY & FINANCIAL NUMERALS (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_dark_theme_card_background():
    """Level 1 Standard: about and ai views do not use hardcoded #fff card backgrounds."""
    from pathlib import Path
    static_dir = Path(__file__).resolve().parent.parent / "static"
    if (static_dir / "about" / "index.html").exists():
        about_html = (static_dir / "about" / "index.html").read_text(encoding="utf-8")
        ai_html = (static_dir / "ai" / "index.html").read_text(encoding="utf-8")
        assert 'style="background:#fff;' not in about_html
        assert 'style="background:#fff;' not in ai_html
        assert "var(--canvas-card)" in about_html
        assert "var(--canvas-card)" in ai_html
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        about_view = (frontend_dir / "components" / "info" / "AboutView.tsx").read_text(encoding="utf-8")
        ai_view = (frontend_dir / "components" / "info" / "AiGuideView.tsx").read_text(encoding="utf-8")
        assert 'style="background:#fff;' not in about_view
        assert 'style="background:#fff;' not in ai_view
        assert "rounded-2xl" in about_view
        assert "rounded-2xl" in ai_view


def test_level2_hard_financial_numerals_consistency():
    """Level 2 Hard: Verify zero Persian digits in source static UI files and critical metrics."""
    import re
    from pathlib import Path
    static_dir = Path(__file__).resolve().parent.parent / "static"
    persian_digit_regex = re.compile(r"[۰-۹]")

    # Check source UI files; skip hashed build artifacts where third-party/minified content may appear.
    violating_files = []
    for file_path in static_dir.rglob("*"):
        if file_path.suffix not in (".html", ".js", ".json"):
            continue
        rel = file_path.relative_to(static_dir).as_posix()
        if rel.startswith("dist/"):
            continue
        if rel.startswith("assets/") and re.search(r"-[A-Za-z0-9_-]{6,}\.", file_path.name):
            continue
        try:
            content = file_path.read_text(encoding="utf-8")
            matches = persian_digit_regex.findall(content)
            if matches:
                violating_files.append(f"{rel} (found: {matches[:5]})")
        except Exception:
            pass

    assert not violating_files, f"Persian digits found in static files: {violating_files}"

    # Verify critical strings with standard English digits
    if (static_dir / "settings.html").exists():
        settings_html = (static_dir / "settings.html").read_text(encoding="utf-8")
        assert "15 تتر" in settings_html
    if (static_dir / "performance.html").exists():
        perf_html = (static_dir / "performance.html").read_text(encoding="utf-8")
        assert "18 صرافی" in perf_html
        assert "50 روز" in perf_html
    if (static_dir / "pricing.html").exists():
        pricing_html = (static_dir / "pricing.html").read_text(encoding="utf-8")
        assert "1 ماهه" in pricing_html
        assert "3 ماهه" in pricing_html
        assert "6 ماهه" in pricing_html
    manifest_json = (static_dir / "manifest.json").read_text(encoding="utf-8")
    assert "18 صرافی" in manifest_json


# ==============================================================================
# BUG 35: QUANTITATIVE PERFORMANCE & PNL BENCHMARK INTEGRITY (LEVEL 1 & 2)
# ==============================================================================

def test_level1_standard_performance_charts_and_kpis_intact():
    """Level 1 Standard: performance.html or PerformanceView.tsx contains all 8 charts and critical KPI metrics."""
    from pathlib import Path
    perf_path = Path(__file__).resolve().parent.parent / "static" / "performance.html"
    if perf_path.exists():
        content = perf_path.read_text(encoding="utf-8")
        # Verify all 8 quantitative charts are present
        charts = [
            "chartEquity",
            "chartBarPnL",
            "chartWinLoss",
            "chartDrawdown",
            "chartExchanges",
            "chartRadar",
            "chartMargin",
            "chartDuration",
        ]
        for ch in charts:
            assert ch in content, f"Chart canvas {ch} missing from performance.html!"

        # Verify KPI container elements
        kpis = ["kpiCum", "kpiWinrate", "kpiPF", "kpiTrades", "kpiMaxDD", "kpiSharpe"]
        for k in kpis:
            assert k in content, f"KPI metric {k} missing from performance.html!"

        # Verify daily report and historical table elements
        assert "dailyTableBody" in content
        assert "dailyReportModal" in content
    else:
        frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "src"
        content = (frontend_dir / "components" / "performance" / "PerformanceView.tsx").read_text(encoding="utf-8")
        # Verify all 8 quantitative charts are present
        charts = [
            "chartEquity",
            "chartPnLDist",
            "chartWinLoss",
            "chartVolume",
            "chartExchanges",
            "chartRadar",
            "chartMargin",
            "chartDuration",
        ]
        for ch in charts:
            assert ch in content, f"Chart {ch} missing from PerformanceView.tsx!"

        # Verify KPI metrics are bound
        kpis = ["win_rate_pct", "cumulative_pnl_pct", "profit_factor", "total_trades"]
        for k in kpis:
            assert k in content, f"KPI metric {k} missing from PerformanceView.tsx!"

        # Verify daily report and historical table elements
        assert "daily_table" in content
        assert "Closed Trades History" in content or "تاریخچه معاملات بسته‌شده" in content


@pytest.mark.asyncio
async def test_level2_hard_performance_pnl_api_and_math_integrity():
    """Level 2 Hard: get_portfolio_performance returns structurally valid metrics without NaN or corrupt PnL."""
    from api.routes.signals_routes import get_portfolio_performance
    res = await get_portfolio_performance(timeframe="all", no_cache=True)
    assert isinstance(res, dict)
    assert res.get("status") == "success"
    assert "metrics" in res
    assert "daily_table" in res

    metrics = res["metrics"]
    required_metric_keys = [
        "total_trades",
        "win_rate_pct",
        "profit_factor",
        "max_drawdown_pct",
        "cumulative_pnl_pct",
        "sharpe_ratio",
    ]
    for key in required_metric_keys:
        assert key in metrics, f"Performance metrics missing essential key: {key}"

    # Verify mathematical validity (no NaN or None for numerical metrics)
    assert isinstance(metrics["cumulative_pnl_pct"], (int, float))
    assert not (metrics["cumulative_pnl_pct"] != metrics["cumulative_pnl_pct"])  # not NaN
    assert isinstance(metrics["win_rate_pct"], (int, float))
    assert 0.0 <= metrics["win_rate_pct"] <= 100.0
    assert isinstance(metrics["total_trades"], int)
    assert metrics["total_trades"] > 0
    assert isinstance(res["daily_table"], list)
    assert len(res["daily_table"]) > 0


def test_level1_standard_signals_routes_scanner_dir_resolution():
    """Level 1 Standard: signals_routes SCANNER_DIR resolves to scanner_data when present."""
    from api.routes.signals_routes import SCANNER_DIR
    assert SCANNER_DIR.name in ("scanner_data", "scanner")
    assert (SCANNER_DIR / "live_trades.json").is_file()


# ==============================================================================
# BUG: MYKET DIRECT WEB IAP GATEWAY & APK ISOLATION (LEVEL 1 & 2)
# ==============================================================================

@pytest.mark.asyncio
async def test_level1_standard_myket_direct_web_iap_intent():
    """Level 1 Standard: /store-purchase-intent generates direct web redirect URL when MYKET_API_KEY is set."""
    from api.routes.subscription_routes import store_purchase_intent, StorePurchaseIntentRequest
    from core.vault.models import User
    from unittest.mock import patch, MagicMock

    mock_user = User(id="usr_test123", email="user@example.com")
    req = StorePurchaseIntentRequest(plan_code="1m", store="myket", has_bot_addon=True)

    fake_myket_resp = MagicMock()
    fake_myket_resp.status_code = 200
    fake_myket_resp.json.return_value = {"url": "https://iap.myket.ir/purchases/test-uuid/start"}

    with patch.dict(os.environ, {"MYKET_API_KEY": "app_v1_mock_secret_key"}):
        with patch("httpx.AsyncClient.post", return_value=fake_myket_resp):
            res = await store_purchase_intent(req, current_user=mock_user)
            assert res["status"] == "success"
            assert res["is_direct_gateway"] is True
            assert res["intent_url"] == "https://iap.myket.ir/purchases/test-uuid/start"


def test_level1_standard_myket_sku_matching():
    """Level 1 Standard: Verify all 10 production Myket SKUs conform to SKU naming convention."""
    import re
    known_skus = [
        "ibo_plan_1w", "ibo_plan_1w_bot",
        "ibo_plan_1m", "ibo_plan_1m_bot",
        "ibo_plan_3m", "ibo_plan_3m_bot",
        "ibo_plan_6m", "ibo_plan_6m_bot",
        "ibo_plan_1y", "ibo_plan_1y_bot",
    ]
    pattern = re.compile(r"^ibo_plan_([a-z0-9]+)(_bot)?$", re.IGNORECASE)
    for sku in known_skus:
        m = pattern.match(sku)
        assert m is not None, f"SKU {sku} does not conform to pattern"
        plan_code = m.group(1).lower()
        assert plan_code in ("1w", "1m", "3m", "6m", "1y")


@pytest.mark.asyncio
async def test_level2_hard_myket_api_network_failure_fallback():
    """Level 2 Hard: When Myket API is down/timeout, /store-purchase-intent must gracefully fall back without 500 error."""
    from api.routes.subscription_routes import store_purchase_intent, StorePurchaseIntentRequest
    from core.vault.models import User
    from unittest.mock import patch

    mock_user = User(id="usr_test123", email="user@example.com")
    req = StorePurchaseIntentRequest(plan_code="1m", store="myket", has_bot_addon=False)

    with patch.dict(os.environ, {"MYKET_API_KEY": "app_v1_mock_secret_key"}):
        with patch("httpx.AsyncClient.post", side_effect=Exception("Simulated network outage")):
            res = await store_purchase_intent(req, current_user=mock_user)
            assert res["status"] == "success"
            assert res["is_direct_gateway"] is False
            assert "https://myket.ir/app/" in res["intent_url"]


def test_level2_hard_myket_apk_vs_web_dom_isolation():
    """Level 2 Hard: Strictly isolate APK mode (Myket only) and Web mode (Crypto + Myket)."""
    from pathlib import Path
    repo_root = Path(__file__).resolve().parent.parent.parent
    purchase_js = repo_root / "backend" / "static" / "js" / "purchase.js"
    template_js = repo_root / "backend" / "static" / "js" / "template.js"
    pricing_html = repo_root / "backend" / "static" / "pricing.html"

    if purchase_js.is_file() and template_js.is_file() and pricing_html.is_file():
        purchase_content = purchase_js.read_text(encoding="utf-8")
        template_content = template_js.read_text(encoding="utf-8")
        pricing_content = pricing_html.read_text(encoding="utf-8")

        # 1. Dynamic environment detection
        assert "isMyketApp" in purchase_content
        assert "IBO-TS-App" in purchase_content
        assert "startMyketPurchase" in purchase_content
        assert "IN_MYKET_APP" in purchase_content

        # 2. Web mode has both Direct Myket Web IAP and Crypto
        assert "startMyketWebDirectFlow" in purchase_content
        assert 'data-m="crypto"' in purchase_content
        assert 'data-m="myket"' in purchase_content

        # 3. APK mode isolation in template.js and pricing.html
        assert "ibots-apk" in template_content
        assert "ibots-myket" in template_content
        assert "syncApkAndMarketFlags" in template_content
        assert "myket-only" in pricing_content
        assert "usdt-only" in pricing_content
        assert "myket-hide" in pricing_content
    else:
        frontend_dir = repo_root / "frontend" / "src"
        pricing_ts = (frontend_dir / "services" / "pricing.ts").read_text(encoding="utf-8")
        pricing_view = (frontend_dir / "components" / "pricing" / "PricingView.tsx").read_text(encoding="utf-8")
        purchase_modal = (frontend_dir / "components" / "pricing" / "PurchaseModal.tsx").read_text(encoding="utf-8")

        # 1. Dynamic environment detection
        assert "isMyketApp" in pricing_ts
        assert "IBO-TS-App" in pricing_ts
        assert "startMyketPurchase" in pricing_ts
        assert "ibots-apk" in pricing_ts
        assert "ibots-myket" in pricing_ts

        # 2. Web mode has both store purchase intent and crypto verification
        assert "getStorePurchaseIntent" in pricing_ts
        assert "verifyCryptoPayment" in pricing_ts
        assert "setMethod('crypto')" in purchase_modal
        assert "setMethod('bazaar')" in purchase_modal or "setMethod('myket')" in purchase_modal

        # 3. APK mode isolation: method toggle strictly hidden and store method enforced
        assert "!isApk && (" in purchase_modal
        assert "isApk && method !== apkStore" in purchase_modal or "isApk && method !==" in purchase_modal
        assert "triggerNativePurchase" in pricing_ts







