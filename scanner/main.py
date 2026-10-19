"""
Bitunix Futures Scanner & Trading Signals Engine
Main CLI Entry Point

Run directly:
    python main.py

Or with command-line arguments:
    python main.py --tf 5m,15m,1h,4h --strategy demo_trend_breakout
"""

import sys
import os
import argparse
from typing import List

# Ensure UTF-8 output encoding for Windows terminal
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

from config import TIMEFRAME_MAP

try:
    from ui.terminal_ui import render_banner, interactive_timeframe_selector, console
except ImportError:
    # Optional rich UI — falls back to plain text when missing
    from engine.scanner import BitunixScanner  # noqa

    class console:
        @staticmethod
        def print(text: str):
            import re
            print(re.sub(r"\[[^\]]*\]", "", text))

    def render_banner():
        print("\n=== IBO-TS Bitunix Futures Scanner (CLI) ===\n")

    def interactive_timeframe_selector(default_selected=None):
        raw = input("Enter comma-separated timeframes (e.g. 5m,15m,1h,4h): ").strip()
        return [t.strip() for t in raw.split(",") if t.strip()] or list(default_selected or [])

from engine.base_strategy import get_registered_strategy, STRATEGY_REGISTRY
from engine.scanner import BitunixScanner
import strategies  # Registers all strategies


def parse_args():
    parser = argparse.ArgumentParser(
        description="Bitunix Futures Real-Time Multi-Timeframe Volatility-Ranked Scanner"
    )
    parser.add_argument(
        "--tf",
        type=str,
        default="",
        help="Comma-separated timeframes (e.g. 1m,5m,15m,1h). If omitted, interactive UI is shown."
    )
    parser.add_argument(
        "--strategy",
        type=str,
        default="bollinger_tip_strategy",
        help=f"Strategy name to run. Available: {', '.join(STRATEGY_REGISTRY.keys())}"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.03,
        help="Delay in seconds between API calls to prevent rate limits (default: 0.03s)"
    )
    parser.add_argument(
        "--candles",
        type=int,
        default=100,
        help="Number of klines/candles to fetch per timeframe (default: 100)"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    
    # 1. Resolve Timeframes
    if args.tf:
        raw_tfs = [t.strip() for t in args.tf.split(",") if t.strip()]
        selected_timeframes = [t for t in raw_tfs if t in TIMEFRAME_MAP]
        if not selected_timeframes:
            console.print(f"[bold red]❌ Hichkodam az timeframe-haye vared shodeh motabar nistand: {args.tf}[/bold red]")
            sys.exit(1)
    else:
        # Interactive UI Mode
        selected_timeframes = interactive_timeframe_selector(default_selected=["5m", "15m", "1h", "4h"])

    if not selected_timeframes:
        console.print("[bold red]❌ Hich timeframe-i entekhab nashod. Khorooj az barnameh.[/bold red]")
        sys.exit(1)

    # 2. Resolve Strategy
    strategy_name = args.strategy
    strategy = get_registered_strategy(strategy_name)
    if not strategy:
        console.print(f"[bold yellow]⚠️ Strategy '{strategy_name}' yaft nashod. Az demo_trend_breakout estefadeh mishavad.[/bold yellow]")
        strategy = get_registered_strategy("demo_trend_breakout")

    # 3. Initialize and Start Scanner
    scanner = BitunixScanner(
        strategy=strategy,
        selected_timeframes=selected_timeframes,
        kline_limit=args.candles,
        request_delay=args.delay
    )

    scanner.start()


if __name__ == "__main__":
    main()
