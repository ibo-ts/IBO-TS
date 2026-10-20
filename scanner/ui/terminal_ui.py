"""
Lightweight terminal UI helpers for the IBO-TS scanner.

No third-party dependencies (the scanner runs headless in Docker and
`rich` is not part of the scanner requirements). Markup tags like
"[bold green]" that the engine embeds in its messages are stripped.

If stdout is not a real terminal (e.g. `docker logs`) scan-status lines
are throttled so they do not flood the container log.
"""

import re
import sys

_TAG_RE = re.compile(r"\[[^\]]*\]")


def _plain(text) -> str:
    return _TAG_RE.sub("", str(text))


class Console:
    def print(self, text: str = "", **kwargs) -> None:
        try:
            sys.stdout.write(_plain(text) + "\n")
            sys.stdout.flush()
        except Exception:
            pass

    def status(self, text: str) -> None:
        try:
            sys.stdout.write("\r" + _plain(text) + "\x1b[K")
            sys.stdout.flush()
        except Exception:
            pass


console = Console()


def render_banner() -> None:
    console.print("\n=== IBO-TS Bitunix Futures Scanner ===")
    console.print("Multi-timeframe signal engine starting...\n")


def render_scan_status(
    cycle: int,
    market_index: int,
    total_markets: int,
    symbol: str,
    price: float,
    pct_change: float,
    timeframes=None,
) -> None:
    interactive = sys.stdout.isatty()
    if not interactive:
        if market_index % 10 != 0 and market_index != total_markets:
            return
    arrow = "▲" if pct_change >= 0 else "▼"
    line = (
        f"[dore {cycle}] {market_index}/{total_markets}  "
        f"{symbol:<16} {price:>14,.6g}  {arrow} {pct_change:+.2f}%"
    )
    if interactive:
        console.status(line)
    else:
        console.print(line)


def render_signal_box(mtf_signal, strategy_name: str = "") -> None:
    try:
        direction = getattr(mtf_signal, "primary_direction", "")
        direction = getattr(direction, "value", direction)
        buys = ", ".join(mtf_signal.buy_timeframes) or "-"
        sells = ", ".join(mtf_signal.sell_timeframes) or "-"
        price = float(getattr(mtf_signal, "current_price", 0.0) or 0.0)
        pct = float(getattr(mtf_signal, "pct_change_24h", 0.0) or 0.0)
        confidence = max(
            (float(getattr(s, "confidence", 0.0) or 0.0) for s in mtf_signal.signals),
            default=0.0,
        )
        console.print("+" + "-" * 62 + "+")
        console.print(f"| SIGNAL  {mtf_signal.symbol:<10} {direction:<5} "
                      f"price={price:,.6g}  24h={pct:+.2f}%")
        console.print(f"| strategy: {strategy_name}")
        console.print(f"| BUY timeframes:  {buys}")
        console.print(f"| SELL timeframes: {sells}")
        if confidence:
            console.print(f"| confidence: {confidence:.2f}")
        console.print("+" + "-" * 62 + "+")
    except Exception as exc:  # never let UI formatting kill the scan loop
        console.print(f"[signal] {getattr(mtf_signal, 'symbol', '?')} ({_plain(exc)})")


def interactive_timeframe_selector(default_selected=None) -> list:
    default = list(default_selected or [])
    try:
        raw = input(
            "Enter comma-separated timeframes (e.g. 5m,15m,1h,4h)"
            f" [{','.join(default)}]: "
        ).strip()
    except (EOFError, KeyboardInterrupt):
        raw = ""
    if not raw:
        return default
    return [t.strip() for t in raw.split(",") if t.strip()] or default
