"""
Scanner Engine Module
Coordinates market fetching, volatility ranking, multi-timeframe analysis,
signal detection, and continuous non-stop scanning cycles.
"""

import sys
import time
import json
import logging
import importlib.util
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime


def _load_scanner_config():
    """Loads the scanner's own config.py even if another package injected a
    different top-level `config` module (the Myket guardian does exactly that).
    """
    current = sys.modules.get("config")
    if current is not None and hasattr(current, "REQUEST_DELAY_SECONDS"):
        return current

    config_path = Path(__file__).resolve().parent.parent / "config.py"
    spec = importlib.util.spec_from_file_location("_ibo_scanner_config", config_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.modules["config"] = module
    return module


_cfg = _load_scanner_config()
REQUEST_DELAY_SECONDS = _cfg.REQUEST_DELAY_SECONDS
SIGNALS_FILE_PATH = _cfg.SIGNALS_FILE_PATH
LOG_FILE_PATH = _cfg.LOG_FILE_PATH
from models import Ticker, Candle, Signal, SignalDirection, MultiTimeframeSignal
try:
    from scanner.api.bitunix_client import BitunixClient
except ImportError:
    from api.bitunix_client import BitunixClient
from engine.base_strategy import BaseStrategy
from ui.terminal_ui import render_scan_status, render_signal_box, console

# Setup logger
logging.basicConfig(
    filename=LOG_FILE_PATH,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("ScannerEngine")


class BitunixScanner:
    """
    Continuous Multi-Timeframe Scanner for Bitunix Futures Markets.
    """

    def __init__(
        self,
        strategy: BaseStrategy,
        selected_timeframes: List[str],
        client: Optional[BitunixClient] = None,
        kline_limit: int = 100,
        request_delay: float = REQUEST_DELAY_SECONDS
    ):
        self.strategy = strategy
        self.selected_timeframes = selected_timeframes
        self.client = client or BitunixClient(request_delay=request_delay)
        self.kline_limit = kline_limit
        self.is_running = False
        self.total_signals_detected = 0
        self.cycle_count = 0

    def save_signal_to_file(self, mtf_signal: MultiTimeframeSignal):
        """Append detected signal to JSON history file."""
        try:
            signal_entry = {
                "timestamp": datetime.now().isoformat(),
                "symbol": mtf_signal.symbol,
                "direction": mtf_signal.primary_direction.value,
                "price": mtf_signal.current_price,
                "pct_change_24h": mtf_signal.pct_change_24h,
                "strategy": self.strategy.name,
                "signals": [
                    {
                        "timeframe": s.timeframe,
                        "direction": s.direction.value,
                        "price": s.price,
                        "reason": s.reason,
                        "indicators": s.indicators
                    }
                    for s in mtf_signal.signals
                ]
            }
            with open(SIGNALS_FILE_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(signal_entry, ensure_ascii=False) + "\n")
        except Exception as e:
            logger.error(f"Failed to save signal to file: {e}")

    def scan_symbol(self, ticker: Ticker) -> Optional[MultiTimeframeSignal]:
        """
        Scan a single symbol across all selected timeframes.
        """
        timeframe_candles: Dict[str, List[Candle]] = {}
        
        for tf in self.selected_timeframes:
            candles = self.client.get_klines(
                symbol=ticker.symbol,
                interval=tf,
                limit=self.kline_limit
            )
            if candles:
                timeframe_candles[tf] = candles

        if not timeframe_candles:
            return None

        # Evaluate strategy across timeframes
        mtf_signal = self.strategy.evaluate_multi_timeframe(
            symbol=ticker.symbol,
            current_price=ticker.last_price,
            pct_change_24h=ticker.pct_change_24h,
            timeframe_candles_map=timeframe_candles
        )

        return mtf_signal if mtf_signal.has_signal else None

    def start(self):
        """
        Start continuous non-stop scanning loop.
        Immediately loops from the beginning upon finishing all markets.
        """
        self.is_running = True
        self.cycle_count = 0

        console.print(f"\n[bold green]🚀 Shoroo-e scan-e market-haye futures-e Bitunix ba strategy '{self.strategy.name}'...[/bold green]")
        console.print(f"[bold cyan]⏱ Timeframe-haye Fa'al: {', '.join(self.selected_timeframes)}[/bold cyan]\n")

        try:
            while self.is_running:
                self.cycle_count += 1
                cycle_start_time = time.time()
                cycle_signals = 0

                console.print(f"\n[bold bright_yellow]════════════════════════════════════════════════════════════════════════════[/bold bright_yellow]")
                console.print(f"[bold bright_yellow]  🔄 Shoroo-e Dore #{self.cycle_count} - Daryaft va morattab-sazi-e zendeh-ye por-navasan-tarin market-ha...[/bold bright_yellow]")
                console.print(f"[bold bright_yellow]════════════════════════════════════════════════════════════════════════════[/bold bright_yellow]\n")

                # 1. Fetch and sort all futures tickers by 24h volatility (gainers + losers)
                tickers = self.client.get_futures_tickers(sort_by_volatility=True)
                total_markets = len(tickers)

                if total_markets == 0:
                    console.print("[bold red]⚠️ Khata dar daryafte liste market-ha az Bitunix. Talashe mojadad pas az 3 sanieh...[/bold red]")
                    time.sleep(3)
                    continue

                console.print(f"[bold green]✔ Tedade {total_markets} market-e futures be tartibe navasan morattab shod.[/bold green]\n")

                # 2. Iterate through markets sequentially from #1 to #total_markets
                for idx, ticker in enumerate(tickers, start=1):
                    if not self.is_running:
                        break

                    # Display real-time live scan status: Symbol name, current live price, rank, 24h change
                    render_scan_status(
                        cycle=self.cycle_count,
                        market_index=idx,
                        total_markets=total_markets,
                        symbol=ticker.symbol,
                        price=ticker.last_price,
                        pct_change=ticker.pct_change_24h,
                        timeframes=self.selected_timeframes
                    )

                    # Scan symbol across selected timeframes
                    mtf_signal = self.scan_symbol(ticker)

                    # If signal detected, display the signal box
                    if mtf_signal and mtf_signal.has_signal:
                        self.total_signals_detected += 1
                        cycle_signals += 1
                        render_signal_box(mtf_signal, strategy_name=self.strategy.name)
                        self.save_signal_to_file(mtf_signal)
                        logger.info(f"Signal detected for {ticker.symbol}: {mtf_signal.primary_direction} on {mtf_signal.buy_timeframes or mtf_signal.sell_timeframes}")

                elapsed = time.time() - cycle_start_time
                console.print(f"\n[bold cyan]🏁 Payane Dore #{self.cycle_count} dar {elapsed:.1f} sanieh | Signal-haye in dor: {cycle_signals} | Majmoo-e signal-ha: {self.total_signals_detected}[/bold cyan]")
                console.print("[dim green]Bela-faseleh va bedoone moattali dore jadid aghaz mishavad...[/dim green]\n")

        except KeyboardInterrupt:
            console.print("\n[bold yellow]🛑 Scanner tavassote karbar motovaghef shod.[/bold yellow]")
        finally:
            self.stop()

    def stop(self):
        """Stop the scanner and close network connections."""
        self.is_running = False
        self.client.close()
