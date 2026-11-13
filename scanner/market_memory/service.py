"""Versioned, failure-isolated signal snapshots and outcome observations.

This module deliberately has no dependency on strategy decisions. Its JSONL
files are append-only sidecar records and never replace the scanner journal.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

SCHEMA_VERSION = "1.0"
EXTRACTOR_VERSION = "1.0"
FEATURE_VERSION = "1.0"


def _utc(value: Any = None) -> str:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), tz=timezone.utc).isoformat()
    return datetime.now(timezone.utc).isoformat()


def _value(value: Any) -> Any:
    """Return JSON-safe scalar, preserving a genuine zero."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _candles(tf_candles: Dict[str, Iterable[Any]]) -> Dict[str, List[Dict[str, Any]]]:
    result: Dict[str, List[Dict[str, Any]]] = {}
    for timeframe, candles in (tf_candles or {}).items():
        rows = []
        for candle in candles or []:
            rows.append({
                "timestamp": _value(getattr(candle, "timestamp", None)),
                "open": _value(getattr(candle, "open", None)),
                "high": _value(getattr(candle, "high", None)),
                "low": _value(getattr(candle, "low", None)),
                "close": _value(getattr(candle, "close", None)),
                "base_volume": _value(getattr(candle, "base_volume", None)),
                "quote_volume": _value(getattr(candle, "quote_volume", None)),
                "candle_state": "unknown",
            })
        result[str(timeframe)] = rows
    return result


class MarketMemoryService:
    def __init__(self, data_dir: Optional[str] = None, enabled: Optional[bool] = None):
        self.enabled = (enabled if enabled is not None else os.getenv("MARKET_MEMORY_ENABLED", "false").lower() in {"1", "true", "yes"})
        self.shadow_enabled = os.getenv("MARKET_MEMORY_SHADOW_ENABLED", "false").lower() in {"1", "true", "yes"}
        root = data_dir or os.getenv("MARKET_MEMORY_DIR") or os.getenv("SCANNER_DATA_DIR") or "scanner_data"
        self.root = Path(root) / "market_memory"
        self.snapshots_path = self.root / "snapshots.v1.jsonl"
        self.outcomes_path = self.root / "outcomes.v1.jsonl"
        self.unmatched_path = self.root / "unmatched_outcomes.v1.jsonl"
        self._lock = threading.RLock()
        self._snapshot_keys: Dict[str, str] = {}
        self._outcome_fingerprints: set[str] = set()
        if self.enabled:
            self.root.mkdir(parents=True, exist_ok=True)
            self._load_index()

    def _load_index(self) -> None:
        for record in self._read(self.snapshots_path):
            key = record.get("signal_identity", {}).get("deduplication_key")
            if key:
                self._snapshot_keys[key] = record["snapshot_id"]
        for record in self._read(self.outcomes_path):
            self._outcome_fingerprints.add(record.get("observation_fingerprint", ""))

    @staticmethod
    def _read(path: Path) -> Iterable[Dict[str, Any]]:
        if not path.exists():
            return []
        rows = []
        try:
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        except OSError:
            return []
        return rows

    @staticmethod
    def _append(path: Path, record: Dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")

    @staticmethod
    def _identity(engine: str, alert: Any) -> Dict[str, Any]:
        existing = getattr(alert, "id", None)
        key = f"{engine}:{existing}" if existing is not None else ""
        return {"existing_signal_id": existing, "source_engine": engine, "deduplication_key": key or None}

    def capture(self, engine: str, alert: Any, tf_candles: Dict[str, Iterable[Any]], current_price: Any = None, pct_change_24h: Any = None) -> Optional[str]:
        """Capture exactly the candles already evaluated; errors are contained."""
        if not self.enabled:
            return None
        try:
            identity = self._identity(engine, alert)
            key = identity["deduplication_key"]
            if not key:
                return None
            with self._lock:
                if key in self._snapshot_keys:
                    return self._snapshot_keys[key]
                candle_rows = _candles(tf_candles)
                strategy = {
                    "grade": _value(getattr(alert, "grade", None)), "confidence_score": _value(getattr(alert, "confidence_score", None)),
                    "matched_grades": list(getattr(alert, "matched_grades", []) or []), "matched_timeframes": list(getattr(alert, "matched_timeframes", []) or []),
                    "entry_price": _value(getattr(alert, "entry_price", None)), "tp_price": _value(getattr(alert, "tp_price", None)),
                    "sl_price": _value(getattr(alert, "sl_price", None)), "tp_pct": _value(getattr(alert, "tp_pct", None)),
                    "sl_pct": _value(getattr(alert, "sl_pct", None)), "reason": _value(getattr(alert, "reason", None)),
                    "background_summary": _value(getattr(alert, "background_summary", None)),
                }
                optional = {"last_price": current_price, "pct_change_24h": pct_change_24h}
                missing = [name for name, value in {**strategy, **optional}.items() if value is None]
                snapshot_id = str(uuid.uuid4())
                record = {
                    "schema_version": SCHEMA_VERSION, "snapshot_id": snapshot_id, "signal_identity": identity,
                    "scanner_engine": engine, "captured_at_utc": _utc(), "evaluation_timestamp": _utc(getattr(alert, "timestamp", None)),
                    "cycle": _value(getattr(alert, "cycle", None)), "extractor_version": EXTRACTOR_VERSION,
                    "market_context": {"symbol": _value(getattr(alert, "symbol", None)), "direction": _value(getattr(alert, "direction", None)), "primary_timeframe": (getattr(alert, "matched_timeframes", []) or [None])[0], **optional},
                    "strategy_context": strategy, "candles": candle_rows,
                    "data_quality": {"missing_fields": missing, "available_timeframes": list(candle_rows), "candle_counts": {k: len(v) for k, v in candle_rows.items()}},
                    "provenance": {"source": "scanner.market_memory", "extractor_version": EXTRACTOR_VERSION},
                }
                self._append(self.snapshots_path, record)
                self._snapshot_keys[key] = snapshot_id
                return snapshot_id
        except Exception:
            return None

    def observe_outcomes(self, rows: Iterable[Dict[str, Any]], engine: str = "standalone") -> int:
        """Append authoritative journal observations separately from snapshots."""
        if not self.enabled:
            return 0
        written = 0
        for row in rows or []:
            existing = row.get("id")
            row_engine = str(row.get("source_engine") or engine)
            key = f"{row_engine}:{existing}" if existing not in (None, "") else ""
            snapshot_id = self._snapshot_keys.get(key)
            payload = {name: _value(row.get(name)) for name in ("status", "entry_price", "exit_price", "entry_time", "exit_time", "pnl_pct", "reason")}
            fingerprint = hashlib.sha256(json.dumps([key, payload], sort_keys=True).encode()).hexdigest()
            with self._lock:
                if fingerprint in self._outcome_fingerprints:
                    continue
                record = {"outcome_schema_version": SCHEMA_VERSION, "snapshot_id": snapshot_id, "signal_identity": {"existing_signal_id": existing, "source_engine": row_engine, "deduplication_key": key or None}, "outcome_observed_at_utc": _utc(), "resolution_source": "live_trades_journal", "outcome": payload, "observation_fingerprint": fingerprint}
                self._append(self.outcomes_path if snapshot_id else self.unmatched_path, record)
                self._outcome_fingerprints.add(fingerprint)
                written += 1
        return written

    @staticmethod
    def features(snapshot: Dict[str, Any]) -> Dict[str, Optional[float]]:
        """Strict snapshot-time allowlist; outcome fields are intentionally absent."""
        source = {**snapshot.get("market_context", {}), **snapshot.get("strategy_context", {})}
        names = ("last_price", "pct_change_24h", "confidence_score", "tp_pct", "sl_pct")
        return {name: (float(source[name]) if source.get(name) is not None else None) for name in names}

    def similar(self, snapshot: Dict[str, Any], limit: int = 5) -> List[Dict[str, Any]]:
        """Deterministic normalized L1 baseline over prior snapshots only."""
        target = self.features(snapshot)
        candidates = []
        for item in self._read(self.snapshots_path):
            if item.get("snapshot_id") == snapshot.get("snapshot_id") or item.get("captured_at_utc", "") >= snapshot.get("captured_at_utc", ""):
                continue
            other = self.features(item); values = [(abs(target[k] - other[k]) / max(abs(target[k]), abs(other[k]), 1.0)) for k in target if target[k] is not None and other[k] is not None]
            if values:
                candidates.append({"snapshot_id": item["snapshot_id"], "distance": round(sum(values) / len(values), 8), "feature_version": FEATURE_VERSION})
        return sorted(candidates, key=lambda x: (x["distance"], x["snapshot_id"]))[:limit]

    def shadow_report(self, snapshot: Dict[str, Any], limit: int = 5) -> Dict[str, Any]:
        """Read-only evaluation output; never mutates a live alert or strategy."""
        if not self.enabled or not self.shadow_enabled:
            return {"enabled": False, "reason": "shadow_mode_disabled", "matches": []}
        matches = self.similar(snapshot, limit)
        return {"enabled": True, "feature_version": FEATURE_VERSION, "matches": matches,
                "sample_count": len(matches), "warning": "observational_only"}


_services: Dict[str, MarketMemoryService] = {}
def get_market_memory(data_dir: Optional[str] = None) -> MarketMemoryService:
    key = data_dir or os.getenv("SCANNER_DATA_DIR") or "default"
    if key not in _services:
        _services[key] = MarketMemoryService(data_dir)
    return _services[key]
