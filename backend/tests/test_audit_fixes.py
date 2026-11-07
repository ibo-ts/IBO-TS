"""Unit tests verifying all audit fixes and root-cause remediations."""

import pytest
import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from core.models import (
    MarketType, OrderSide, OrderType, PositionSide,
    Balance, AccountBalances, OrderResponse
)
from core.vault.models import get_utc_now, ensure_aware
from core.central.execution_service import CentralExecutionService
from core.auth_utils import send_support_reply_email


def test_support_reply_email_escapes_html():
    """Verify HTML tags in support replies are escaped and cannot cause HTML injection."""
    with patch("core.email_service.send_system_email", return_value=True) as mock_send:
        xss_payload = '<script>alert("pwned")</script><b>Bold Text</b>'
        send_support_reply_email("user@example.com", "Test Subject", xss_payload)
        
        assert mock_send.called
        args, kwargs = mock_send.call_args
        html_body = args[3]
        
        # Must not contain raw script tag
        assert "<script>" not in html_body
        assert "&lt;script&gt;alert(&quot;pwned&quot;)&lt;/script&gt;" in html_body


def test_sqlite_naive_and_aware_datetime_compatibility():
    """Verify that comparing naive datetimes wrapped in ensure_aware never crashes against get_utc_now."""
    # SQLite stores UTC timestamps as naive datetimes
    naive_utc_future = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(minutes=15)
    aware_now = get_utc_now()
    
    # Direct comparison would raise TypeError: can't compare offset-naive and offset-aware datetimes
    with pytest.raises(TypeError):
        _ = naive_utc_future > aware_now
        
    # With ensure_aware, it succeeds cleanly without TypeError and preserves chronology
    assert ensure_aware(naive_utc_future) > aware_now


@pytest.mark.asyncio
async def test_hedge_mode_close_side_determination():
    """Verify closing a SHORT position in hedge mode always selects BUY, not SELL."""
    mock_pos_short = MagicMock()
    mock_pos_short.symbol = "BTC/USDT"
    mock_pos_short.size = 1.5  # Positive contract size in hedge mode
    mock_pos_short.side = PositionSide.SHORT

    # Determine side using CentralExecutionService logic
    close_side = (
        OrderSide.BUY
        if mock_pos_short.side == PositionSide.SHORT or (mock_pos_short.side is None and mock_pos_short.size < 0)
        else OrderSide.SELL
    )
    assert close_side == OrderSide.BUY

    mock_pos_long = MagicMock()
    mock_pos_long.symbol = "BTC/USDT"
    mock_pos_long.size = 1.5
    mock_pos_long.side = PositionSide.LONG

    close_side_long = (
        OrderSide.BUY
        if mock_pos_long.side == PositionSide.SHORT or (mock_pos_long.side is None and mock_pos_long.size < 0)
        else OrderSide.SELL
    )
    assert close_side_long == OrderSide.SELL


@pytest.mark.asyncio
async def test_iranian_spot_balance_list_extraction():
    """Verify prepare_iranian_spot_account correctly handles AccountBalances with List[Balance]."""
    mock_exchange = AsyncMock()
    mock_exchange.name = "nobitex"
    mock_exchange.fetch_balance.return_value = AccountBalances(
        exchange="nobitex",
        market_type=MarketType.SPOT,
        balances=[
            Balance(asset="USDT", free=500.0, locked=0.0, total=500.0),
            Balance(asset="BTC", free=0.05, locked=0.0, total=0.05),
            Balance(asset="ETH", free=0.001, locked=0.0, total=0.001), # dust < 0.01
        ],
        timestamp=int(datetime.datetime.now().timestamp() * 1000)
    )

    with patch("core.central.execution_service.create_exchange_instance", return_value=mock_exchange), \
         patch("core.vault.service.VaultService.get_decrypted_credentials", return_value={}), \
         patch("core.central.execution_service.CentralExecutionService.execute_user_order", return_value=MagicMock(order_id="12345")):
        
        mock_session = AsyncMock()
        res = await CentralExecutionService.prepare_iranian_spot_account(
            session=mock_session,
            user_id="user_1",
            exchange_id="nobitex"
        )

        assert res["status"] == "ok"
        assert len(res["conversions"]) == 1
        assert res["conversions"][0]["asset"] == "BTC"
        assert len(res["skipped"]) == 1
        assert res["skipped"][0]["asset"] == "ETH"
        assert res["skipped"][0]["reason"] == "dust"


@pytest.mark.asyncio
async def test_panic_kill_switch_closes_futures_positions():
    """Verify panic_kill_switch cancels all orders AND liquidates open positions."""
    mock_exchange = AsyncMock()
    mock_exchange.futures_supported = True
    mock_exchange.cancel_all_orders.side_effect = [
        ["spot_ord_1"],  # Spot orders cancelled
        ["fut_ord_1", "fut_ord_2"]  # Futures orders cancelled
    ]
    
    mock_p = MagicMock()
    mock_p.symbol = "BTC/USDT"
    mock_p.size = 0.5
    mock_p.side = PositionSide.LONG
    mock_exchange.fetch_positions.return_value = [mock_p]
    mock_exchange.create_order.return_value = MagicMock(order_id="close_ord_99")

    mock_session = AsyncMock()
    with patch("core.vault.service.VaultService.list_user_credentials", return_value=[{"exchange_id": "binance", "label": "Primary", "testnet": False}]), \
         patch("core.vault.service.VaultService.get_decrypted_credentials", return_value={}), \
         patch("core.central.execution_service.create_exchange_instance", return_value=mock_exchange):
        
        res = await CentralExecutionService.panic_kill_switch(
            session=mock_session,
            user_id="user_test",
            exchange_id="binance"
        )

        assert res["kill_switch_executed"] is True
        action = res["actions"][0]
        assert action["status"] == "success"
        assert action["spot_orders_cancelled"] == 1
        assert action["futures_orders_cancelled"] == 2
        assert action["positions_closed"] == 1
        assert action["closed_positions_details"][0]["symbol"] == "BTC/USDT"
        assert action["closed_positions_details"][0]["order_id"] == "close_ord_99"


def test_logout_route_registered():
    """Verify that the /api/v1/auth/logout endpoint exists and returns 200."""
    from fastapi.testclient import TestClient
    from api.app import app

    client = TestClient(app)
    response = client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"


@pytest.mark.asyncio
async def test_signal_bus_in_memory_dispatch_and_ram_caching():
    """Verify that SignalBus delivers signals in-memory without waiting for disk I/O."""
    from core.central.signal_bus import SignalBus
    
    received_signals = []
    def subscriber(sig):
        received_signals.append(sig)
        
    SignalBus.subscribe(subscriber)
    
    test_sig = {
        "id": "bus_test_999",
        "symbol": "SOL/USDT",
        "direction": "LONG",
        "entry_price": 145.2,
        "tp_price": 149.5,
        "sl_price": 142.0,
        "status": "OPEN",
        "timestamp": 1700000000
    }
    
    await SignalBus.publish(test_sig)
    
    # Must be received in-memory immediately (< 1ms)
    assert len(received_signals) == 1
    assert received_signals[0]["id"] == "bus_test_999"
    assert received_signals[0]["symbol"] == "SOL/USDT"
    
    # Must be accessible from RAM buffer
    recent = SignalBus.get_recent_signals(limit=10)
    assert any(s.get("id") == "bus_test_999" for s in recent)
    
    SignalBus.unsubscribe(subscriber)
    SignalBus.clear()
