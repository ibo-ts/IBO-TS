"""Unit tests for the Auto-Trader execution worker."""

import pytest
import asyncio
from core.central.auto_trader import _signal_key, _read_recent_signals, _tick


def test_signal_key_generation():
    sig1 = {"id": "sig_12345", "symbol": "BTC/USDT"}
    assert _signal_key(sig1) == "sig_12345"

    sig2 = {"symbol": "ETH/USDT", "timeframe": "15m", "timestamp": 1700000000}
    assert _signal_key(sig2) == "ETH/USDT_15m_1700000000"


@pytest.mark.asyncio
async def test_auto_trader_tick_execution():
    state = {"executed": {}}
    # Running tick with no signals or clean state shouldn't raise any exceptions
    await _tick(state, first_run=True)
    assert isinstance(state["executed"], dict)

