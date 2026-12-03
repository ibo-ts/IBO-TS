from __future__ import annotations
import logging
"""
Google Sheets & External Portfolio Exporter for IBO-TS.
======================================================
Provides institutional formatting and synchronization tools for Google Sheets,
Excel, and external accounting platforms.

Features:
- Formats live signals, closed trade journal, and performance KPIs into:
  1. 2D Value Arrays (for Google Sheets API spreadsheets.values.update)
  2. RFC 4180 compliant CSV / TSV text streams (for Google Sheets File -> Import)
  3. Structured JSON summary objects for automated sheets sync workers
"""


import csv
import io
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
logger = logging.getLogger(__name__)

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_REPO_ROOT = _BACKEND_DIR.parent
_SCANNER_DATA = _REPO_ROOT / "scanner_data"
_DATA_DIR = Path(os.getenv("SCANNER_DATA_DIR", "").strip() or (_SCANNER_DATA if _SCANNER_DATA.is_dir() else _BACKEND_DIR))


class GoogleSheetsExporter:
    """Exports trading data formatted for Google Sheets."""

    def __init__(self, data_dir: Optional[Union[str, Path]] = None):
        self.data_dir = Path(data_dir) if data_dir else _DATA_DIR

    @property
    def live_trades_csv_path(self) -> Path:
        return self.data_dir / "live_trades.csv"

    @property
    def live_trades_json_path(self) -> Path:
        return self.data_dir / "live_trades.json"

    @property
    def detected_signals_path(self) -> Path:
        return self.data_dir / "detected_signals.json"

    def read_live_trades(self) -> List[Dict[str, Any]]:
        """Reads trades from live_trades.csv and live_trades.json safely."""
        trades: List[Dict[str, Any]] = []
        seen_ids = set()

        if self.live_trades_csv_path.exists():
            try:
                with open(self.live_trades_csv_path, "r", encoding="utf-8", errors="replace") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if not row or not row.get("id"):
                            continue
                        tid = str(row.get("id"))
                        if tid not in seen_ids:
                            seen_ids.add(tid)
                            trades.append(dict(row))
            except Exception as exc:
                logger.debug("suppressed exception in gsheets_exporter.py: %s", exc)
                pass

        if self.live_trades_json_path.exists():
            try:
                with open(self.live_trades_json_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read().strip()
                    if content:
                        data = json.loads(content)
                        if isinstance(data, list):
                            for item in data:
                                if isinstance(item, dict) and item.get("id"):
                                    tid = str(item.get("id"))
                                    if tid not in seen_ids:
                                        seen_ids.add(tid)
                                        trades.append(item)
            except Exception as exc:
                logger.debug("suppressed exception in gsheets_exporter.py: %s", exc)
                pass

        return trades

    def read_detected_signals(self, limit: int = 200) -> List[Dict[str, Any]]:
        """Reads recent signals from detected_signals.json without loading entire huge files."""
        signals: List[Dict[str, Any]] = []
        if not self.detected_signals_path.exists():
            return signals

        try:
            with open(self.detected_signals_path, "rb") as fh:
                fh.seek(0, os.SEEK_END)
                size = fh.tell()
                chunk_size = min(size, 262144)
                fh.seek(max(0, size - chunk_size), os.SEEK_SET)
                chunk = fh.read().decode("utf-8", errors="replace")

            lines = chunk.strip().splitlines()
            for line in reversed(lines):
                line = line.strip()
                if not line:
                    continue
                try:
                    payload = json.loads(line)
                    if isinstance(payload, dict) and payload.get("symbol"):
                        signals.append(payload)
                        if len(signals) >= limit:
                            break
                except Exception as exc:
                    logger.debug("suppressed exception in gsheets_exporter.py: %s", exc)
                    continue
        except Exception as exc:
            logger.debug("suppressed exception in gsheets_exporter.py: %s", exc)
            pass

        return list(reversed(signals))

    def compute_summary_kpis(self, trades: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculates performance KPIs for the executive Google Sheets summary tab."""
        closed_trades = [t for t in trades if str(t.get("status", "")).upper() == "CLOSED"]
        total_closed = len(closed_trades)

        winning_trades = 0
        losing_trades = 0
        total_pnl = 0.0
        gross_profit = 0.0
        gross_loss = 0.0

        for t in closed_trades:
            try:
                pnl = float(t.get("pnl_pct", 0.0) or 0.0)
            except Exception as exc:
                logger.debug("suppressed exception in gsheets_exporter.py: %s", exc)
                pnl = 0.0

            total_pnl += pnl
            if pnl > 0:
                winning_trades += 1
                gross_profit += pnl
            elif pnl < 0:
                losing_trades += 1
                gross_loss += abs(pnl)

        win_rate = (winning_trades / total_closed * 100.0) if total_closed > 0 else 0.0
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (gross_profit if gross_profit > 0 else 1.0)

        return {
            "total_trades": len(trades),
            "closed_trades": total_closed,
            "open_trades": len(trades) - total_closed,
            "win_rate_pct": round(win_rate, 2),
            "total_pnl_pct": round(total_pnl, 2),
            "profit_factor": round(profit_factor, 2),
            "gross_profit_pct": round(gross_profit, 2),
            "gross_loss_pct": round(gross_loss, 2),
        }

    def format_kpis_for_sheets(self, kpis: Dict[str, Any]) -> List[List[Any]]:
        """Prepares 2D rows for the 'Executive Summary' tab in Google Sheets."""
        return [
            ["IBO-TS Institutional Executive Summary", ""],
            ["Metric Name", "Value"],
            ["Win Rate (%)", f"{kpis['win_rate_pct']}%"],
            ["Total Net PnL (%)", f"{kpis['total_pnl_pct']}%"],
            ["Profit Factor", kpis["profit_factor"]],
            ["Total Closed Trades", kpis["closed_trades"]],
            ["Currently Open Trades", kpis["open_trades"]],
            ["Gross Profit (%)", f"{kpis['gross_profit_pct']}%"],
            ["Gross Loss (%)", f"{kpis['gross_loss_pct']}%"],
            ["Total Tracked Operations", kpis["total_trades"]],
        ]

    def format_trades_for_sheets(self, trades: List[Dict[str, Any]]) -> List[List[Any]]:
        """Prepares 2D rows for the 'Live Trades Journal' tab in Google Sheets."""
        headers = [
            "ID", "Symbol", "Direction", "Timeframe", "Entry Price",
            "Exit Price", "TP Price", "SL Price", "PnL %", "Status",
            "Grade", "Reason", "Entry Time", "Exit Time"
        ]
        rows: List[List[Any]] = [headers]

        for t in trades:
            rows.append([
                t.get("id", ""),
                t.get("symbol", ""),
                str(t.get("direction", "")).upper(),
                t.get("timeframe", ""),
                t.get("entry_price", ""),
                t.get("exit_price", ""),
                t.get("tp_price", ""),
                t.get("sl_price", ""),
                t.get("pnl_pct", "0.0"),
                str(t.get("status", "")).upper(),
                t.get("grade", ""),
                t.get("reason", ""),
                t.get("entry_time", ""),
                t.get("exit_time", ""),
            ])
        return rows

    def format_signals_for_sheets(self, signals: List[Dict[str, Any]]) -> List[List[Any]]:
        """Prepares 2D rows for the 'Active Signals Feed' tab in Google Sheets."""
        headers = [
            "ID", "Symbol", "Direction", "Confidence Score", "Grade",
            "Current Price", "TP %", "SL %", "Strictness", "Reason", "Timestamp"
        ]
        rows: List[List[Any]] = [headers]

        for s in signals:
            rows.append([
                s.get("id", ""),
                s.get("symbol", ""),
                str(s.get("direction", "")).upper(),
                s.get("confidence_score", ""),
                s.get("grade", ""),
                s.get("current_price", s.get("entry_price", "")),
                s.get("tp_pct", ""),
                s.get("sl_pct", ""),
                s.get("strictness_level", ""),
                s.get("reason", ""),
                s.get("timestamp", ""),
            ])
        return rows

    def export_to_csv(self, table_data: List[List[Any]]) -> str:
        """Converts a 2D sheet row matrix to standard CSV text."""
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerows(table_data)
        return output.getvalue()

    def export_to_tsv(self, table_data: List[List[Any]]) -> str:
        """Converts a 2D sheet row matrix to tab-delimited text for instant clipboard pasting."""
        output = io.StringIO()
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerows(table_data)
        return output.getvalue()
