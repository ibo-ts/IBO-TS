# -*- coding: utf-8 -*-
"""Standalone extraction of the new engine's dynamic trailing-stop logic.

Mirrors web_ui.py `_sync_live_trailing_sl` / `check_open_positions` semantics:
activate near TP, then ratchet SL only in the profitable direction, never loosen.
"""
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class TrailingPosition:
    symbol: str
    direction: str                 # BUY / SELL
    entry_price: float
    tp_price: float
    sl_price: float
    buffer_roe: float = 5.0
    leverage: float = 1.0
    trailing_active: bool = False
    peak_price: float = 0.0

    @property
    def delta_pct(self) -> float:
        """Price-distance equivalent of the ROE buffer."""
        return self.buffer_roe / max(self.leverage, 1.0)


class TrailingEngine:
    def __init__(self, positions: Optional[Dict[str, TrailingPosition]] = None):
        self.positions = positions or {}

    def open(self, pos: TrailingPosition) -> None:
        pos.peak_price = pos.entry_price
        self.positions[pos.symbol + "_" + pos.direction] = pos

    def update(self, key: str, price: float) -> Optional[str]:
        """Return 'trailing_stop' when the position closed, else None."""
        pos = self.positions.get(key)
        if not pos:
            return None
        d = pos.delta_pct
        if pos.direction == "BUY":
            if not pos.trailing_active and price >= pos.tp_price * (1 - d / 100.0):
                pos.trailing_active = True
                pos.peak_price = price
                pos.sl_price = max(pos.sl_price, price * (1 - d / 100.0))
            elif pos.trailing_active:
                pos.peak_price = max(pos.peak_price, price)
                pos.sl_price = max(pos.sl_price, pos.peak_price * (1 - d / 100.0))
                if price <= pos.sl_price:
                    self.positions.pop(key, None)
                    return "trailing_stop"
        else:
            if not pos.trailing_active and price <= pos.tp_price * (1 + d / 100.0):
                pos.trailing_active = True
                pos.peak_price = price
                pos.sl_price = min(pos.sl_price, price * (1 + d / 100.0))
            elif pos.trailing_active:
                pos.peak_price = min(pos.peak_price, price)
                pos.sl_price = min(pos.sl_price, pos.peak_price * (1 + d / 100.0))
                if price >= pos.sl_price:
                    self.positions.pop(key, None)
                    return "trailing_stop"
        return None

    def pnl_pct(self, key: str) -> Optional[float]:
        pos = self.positions.get(key)
        if not pos:
            return None
        if pos.direction == "BUY":
            return (pos.peak_price - pos.entry_price) / pos.entry_price * 100.0
        return (pos.entry_price - pos.peak_price) / pos.entry_price * 100.0
