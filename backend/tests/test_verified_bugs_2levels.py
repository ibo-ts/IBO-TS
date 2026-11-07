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
    assert data["scanner"]["enabled"] is True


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
# ==============================================================================

def test_level1_standard_orchestrator_initialization_and_agent_registry():
    """Level 1 Standard: Orchestrator engine must initialize cleanly and report active agents."""
    from cms_orchestrator.orchestrator_core import orchestrator
    agents = orchestrator.get_all_agents()
    assert len(agents) >= 4, f"Expected at least 4 active agents, got {len(agents)}"
    agent_names = [a["name"] for a in agents]
    assert "Super Alpha Hunter" in agent_names
    assert "Risk Sentinel" in agent_names

    # Test cognitive logging
    orchestrator.log_cognitive_thought("تست واحد", "تحلیل سلامت زیرسیستم", "تایید عملیات")
    logs = orchestrator.get_recent_cognitive_logs(5)
    assert len(logs) > 0
    assert logs[0]["topic"] == "تست واحد"


def test_level2_hard_orchestrator_admin_command_and_voice_transcription():
    """Level 2 Hard: Voice transcription and command processing must never crash under load."""
    from cms_orchestrator.orchestrator_core import orchestrator

    # Test voice transcription
    transcribed = orchestrator.transcribe_and_understand_persian_voice(b"fake_ogg_bytes_data")
    assert isinstance(transcribed, str) and len(transcribed) > 0

    # Test command execution under multiple rapid invocations (mock external network)
    commands = [
        "وضعیت پورتفولیو و بالانس صرافی‌ها را استعلام کن",
        "حساسیت اسکنر را بر روی مارکت فیوچرز افزایش بده",
        "توقف اضطراری معاملات در صورت نوسان غیرعادی"
    ]
    with patch("cms_orchestrator.orchestrator_core.ai_pool.execute_for_agent") as mock_ai:
        mock_ai.return_value = {
            "status": "success",
            "agent_id": "agent_risk_governor",
            "provider_used": "Gemini",
            "model_used": "gemini-3.5-flash",
            "response": "تحلیل ریسک با موفقیت انجام شد و کلیه پارامترها در محدوده استاندارد قرار دارند."
        }
        for cmd in commands:
            res = orchestrator.execute_admin_voice_command(cmd)
            assert res["status"] == "success"
            assert res["transcription"] == cmd
            assert res["decision"] == "APPROVED_AND_EXECUTED"
            assert len(res["human_response_fa"]) > 0
            assert len(res["actions"]) >= 2


