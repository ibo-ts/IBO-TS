# -*- coding: utf-8 -*-
"""Validation suite for the new-engine -> IBO-TS bridge (staging only)."""
import os, sys, json, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from adapter import IboTsNewEngineAdapter, to_candles
from trailing_engine import TrailingEngine, TrailingPosition


def candles(prices):
    t0 = 1_700_000_000_000
    out = []
    for i, p in enumerate(prices):
        out.append({
            "timestamp": t0 + i * 60_000,
            "open": p * 0.999, "high": p * 1.003, "low": p * 0.997, "close": p,
            "base_volume": 1000.0, "quote_volume": 1000.0 * p,
        })
    return out


PRICES_BUY = [100.0 - (i % 3) * 0.2 - i * 0.15 for i in range(26)] + [
    96.0, 96.4, 96.3, 96.8, 97.1, 96.9, 97.4, 97.7, 97.5, 97.9, 97.7, 98.1, 97.9, 98.3]


class BridgeTest(unittest.TestCase):

    def test_01_to_candles(self):
        c = to_candles(candles(PRICES_BUY))
        self.assertEqual(len(c), len(PRICES_BUY))
        self.assertAlmostEqual(c[-1].close, PRICES_BUY[-1])

    def test_02_adapter_schema(self):
        a = IboTsNewEngineAdapter({"auto_tpsl": True, "scalp_swing_enabled": True})
        sig = a.analyze("BTCUSDT", PRICES_BUY[-1], 0.5, {"15m": candles(PRICES_BUY)})
        self.assertIsNotNone(sig, "adapter must emit a signal for the known BUY pattern")
        for k in ("id", "symbol", "direction", "entry_price", "tp_price", "tp_pct",
                  "sl_price", "sl_pct", "grade", "matched_timeframes",
                  "confidence_score", "reason", "source_engine"):
            self.assertIn(k, sig)
        self.assertIn(sig["direction"], ("BUY", "SELL"))
        self.assertGreater(sig["tp_pct"], 0)
        self.assertGreater(sig["sl_pct"], 0)

    def test_03_tpsl_table_15m(self):
        sig = IboTsNewEngineAdapter({"auto_tpsl": True}).analyze(
            "BTCUSDT", PRICES_BUY[-1], 0.5, {"15m": candles(PRICES_BUY)})
        self.assertIsNotNone(sig)
        self.assertEqual((sig["tp_pct"], sig["sl_pct"]), (1.25, 4.0))

    def test_04_scalp_toggle_off_blocks(self):
        a = IboTsNewEngineAdapter({"scalp_swing_enabled": False})
        sig = a.analyze("BTCUSDT", PRICES_BUY[-1], 0.5, {"15m": candles(PRICES_BUY)})
        self.assertIsNone(sig)

    def test_05_min_confidence_gate(self):
        a = IboTsNewEngineAdapter({"min_confidence": 99.9})
        self.assertIsNone(a.analyze("BTCUSDT", PRICES_BUY[-1], 0.5, {"15m": candles(PRICES_BUY)}))

    def test_06_trailing_long_ratchet(self):
        eng = TrailingEngine()
        pos = TrailingPosition("XUSDT", "BUY", 100.0, 101.25, 96.0, buffer_roe=1.0, leverage=1.0)
        eng.open(pos)
        self.assertIsNone(eng.update("XUSDT_BUY", 101.18))
        self.assertTrue(pos.trailing_active)
        locked = pos.sl_price
        self.assertGreater(locked, 100.0)
        self.assertEqual(pos.tp_price, 101.25)  # TP removed in trailing mode
        eng.update("XUSDT_BUY", 102.0)
        self.assertGreater(pos.sl_price, locked)
        self.assertEqual(eng.update("XUSDT_BUY", pos.sl_price - 0.01), "trailing_stop")
        self.assertIsNone(eng.update("XUSDT_BUY", 90.0))  # no double close

    def test_07_trailing_short(self):
        eng = TrailingEngine()
        pos = TrailingPosition("YUSDT", "SELL", 100.0, 98.75, 104.0, buffer_roe=1.0, leverage=1.0)
        eng.open(pos)
        eng.update("YUSDT_SELL", 98.82)
        self.assertTrue(pos.trailing_active)
        first = pos.sl_price
        eng.update("YUSDT_SELL", 97.5)
        self.assertLess(pos.sl_price, first)
        self.assertEqual(eng.update("YUSDT_SELL", pos.sl_price + 0.01), "trailing_stop")

    def test_08_sanitized_settings(self):
        with open(os.path.join(HERE, "settings.sanitized.json"), encoding="utf-8") as fh:
            s = json.load(fh)
        self.assertEqual(s["api_key"], "")
        self.assertEqual(s["api_secret"], "")
        self.assertFalse(s["live_trading"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
