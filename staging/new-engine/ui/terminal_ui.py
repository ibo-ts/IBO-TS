"""
Terminal UI Module
Provides rich, stylish, interactive terminal menus and formatted signal boxes.
"""

import os
import sys
import time
from typing import List, Set, Optional, Dict, Any
from datetime import datetime

try:
    import msvcrt  # Windows console keyboard handler
    IS_WINDOWS = True
except ImportError:
    import termios
    import tty
    import select
    IS_WINDOWS = False

try:
    import winsound
    HAS_SOUND = True
except ImportError:
    HAS_SOUND = False

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich.align import Align
from rich.box import ROUNDED, DOUBLE, HEAVY

from config import TIMEFRAME_CONFIG, TIMEFRAME_MAP
from models import Signal, SignalDirection, MultiTimeframeSignal, Ticker

console = Console()


def clear_screen():
    """Clear terminal screen."""
    os.system("cls" if os.name == "nt" else "clear")


def play_alert_sound(is_buy: bool = True):
    """Play subtle acoustic alert when a signal is detected (Windows)."""
    if not HAS_SOUND:
        return
    try:
        if is_buy:
            winsound.Beep(1200, 150)
            winsound.Beep(1600, 200)
        else:
            winsound.Beep(1600, 150)
            winsound.Beep(1100, 200)
    except Exception:
        pass


def render_banner():
    """Render a stylish header banner."""
    title_text = Text()
    title_text.append("⚡ BITUNIX FUTURES SCANNER & TRADING SIGNALS ⚡\n", style="bold cyan")
    title_text.append("High-Precision Multi-Timeframe Volatility-Ranked Engine\n", style="italic bright_white")
    title_text.append("Bitunix Public API  •  Fully Modular Architecture  •  Real-Time Scanner", style="dim green")
    
    panel = Panel(
        Align.center(title_text),
        box=ROUNDED,
        border_style="bright_blue",
        padding=(0, 2)
    )
    console.print(panel)


def read_key() -> str:
    """Cross-platform non-blocking key reader."""
    if IS_WINDOWS:
        ch = msvcrt.getch()
        if ch in (b"\x00", b"\xe0"):  # Special keys prefix
            ch2 = msvcrt.getch()
            if ch2 == b"H":
                return "UP"
            elif ch2 == b"P":
                return "DOWN"
            elif ch2 == b"K":
                return "LEFT"
            elif ch2 == b"M":
                return "RIGHT"
            return "SPECIAL"
        elif ch == b"\r":
            return "ENTER"
        elif ch == b" ":
            return "SPACE"
        elif ch == b"\x1b":
            return "ESC"
        elif ch == b"\x08":
            return "BACKSPACE"
        try:
            return ch.decode("utf-8", errors="ignore")
        except Exception:
            return ""
    else:
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            rlist, _, _ = select.select([sys.stdin], [], [], 0.1)
            if rlist:
                ch = sys.stdin.read(1)
                if ch == "\x1b":
                    # Escape sequence
                    ch2 = sys.stdin.read(2)
                    if ch2 == "[A":
                        return "UP"
                    elif ch2 == "[B":
                        return "DOWN"
                    elif ch2 == "[D":
                        return "LEFT"
                    elif ch2 == "[C":
                        return "RIGHT"
                    return "ESC"
                elif ch == "\r" or ch == "\n":
                    return "ENTER"
                elif ch == " ":
                    return "SPACE"
                return ch
            return ""
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def interactive_timeframe_selector(default_selected: Optional[List[str]] = None) -> List[str]:
    """
    Interactive terminal menu for selecting 1 or N timeframes.
    Supports Up/Down/Left/Right arrows, Spacebar toggle, Number shortcuts, 'a' for All, 'c' for Clear, Enter to Confirm.
    """
    selected_codes: Set[str] = set(default_selected or ["5m", "15m", "1h", "4h"])
    cursor_idx = 0
    total_items = len(TIMEFRAME_CONFIG)
    
    number_buffer = ""
    last_num_time = 0.0

    while True:
        clear_screen()
        render_banner()

        menu_header = Text()
        menu_header.append("📋 Entekhabe Timeframe-haye Tahlil (Timeframe Selection)\n", style="bold yellow")
        menu_header.append("Az [Space] baraye tick zadan, [Arrow Keys / A'dad 1-15] baraye harekat va [Enter] baraye shoroo estefadeh konid.\n", style="white")
        menu_header.append("Shortcuts: [A] = Entekhabe Hame (All)  •  [C] = Pak Kardane Hame (Clear)  •  [1-15] = Toggle Mostaghim", style="dim cyan")
        
        console.print(Panel(menu_header, box=ROUNDED, border_style="yellow"))

        # Create two-column layout for timeframes
        table = Table(box=ROUNDED, border_style="blue", show_header=True, header_style="bold bright_cyan", expand=True)
        table.add_column("Shomare (No)", justify="center", style="bold", width=12)
        table.add_column("Vaziat (Status)", justify="center", width=14)
        table.add_column("Code (TF)", justify="center", style="bold", width=12)
        table.add_column("Tozihat (Description)", justify="left")

        for idx, tf in enumerate(TIMEFRAME_CONFIG):
            tf_code = tf["code"]
            tf_num = tf["id"]
            is_selected = tf_code in selected_codes
            is_cursor = (idx == cursor_idx)

            # Checkbox display
            if is_selected:
                checkbox = "[bold bright_green][ ✔ FA'AL ][/bold bright_green]"
            else:
                checkbox = "[dim][  KHAMOOSH  ][/dim]"

            # Number display
            num_str = f"#{tf_num:2d}"

            # Timeframe code with badge color
            tf_color = tf["color"]
            code_str = f"[{tf_color} bold]{tf_code:>4}[/{tf_color} bold]"

            # Description
            desc_str = f"{tf['fa_name']}  ({tf['name']})"

            if is_cursor:
                row_style = "on dark_blue bold"
                num_str = f"👉 {num_str}"
            else:
                row_style = ""

            table.add_row(num_str, checkbox, code_str, desc_str, style=row_style)

        console.print(table)

        # Selected summary line
        selected_display = Text("Timeframe-haye Entekhab Shodeh: ", style="bold white")
        if selected_codes:
            for tf_code in [tf["code"] for tf in TIMEFRAME_CONFIG if tf["code"] in selected_codes]:
                tf_info = TIMEFRAME_MAP.get(tf_code, {})
                color = tf_info.get("color", "green")
                selected_display.append(f"[{tf_code}] ", style=f"bold {color}")
        else:
            selected_display.append("(Hich timeframe-i entekhab nashodeh ast!)", style="bold red")

        console.print(Panel(selected_display, box=ROUNDED, border_style="green" if selected_codes else "red"))

        # Wait for key press
        key = read_key()
        if not key:
            time.sleep(0.05)
            continue

        if key == "UP":
            cursor_idx = (cursor_idx - 1) % total_items
        elif key == "DOWN":
            cursor_idx = (cursor_idx + 1) % total_items
        elif key == "LEFT":
            cursor_idx = max(0, cursor_idx - 5)
        elif key == "RIGHT":
            cursor_idx = min(total_items - 1, cursor_idx + 5)
        elif key == "SPACE":
            tf_code = TIMEFRAME_CONFIG[cursor_idx]["code"]
            if tf_code in selected_codes:
                selected_codes.remove(tf_code)
            else:
                selected_codes.add(tf_code)
        elif key.lower() == "a":
            # Select All
            selected_codes = {tf["code"] for tf in TIMEFRAME_CONFIG}
        elif key.lower() == "c":
            # Clear All
            selected_codes.clear()
        elif key == "ENTER":
            if not selected_codes:
                console.print("\n[bold red]⚠️ Lotfan hadeaghal yek timeframe ra ba dokmeye Space entekhab konid![/bold red]")
                time.sleep(1.2)
                continue
            break
        elif key.isdigit():
            # Handle multi-digit number input (e.g. 15)
            now = time.time()
            if now - last_num_time > 1.0:
                number_buffer = key
            else:
                number_buffer += key
            last_num_time = now

            target_id = int(number_buffer)
            if 1 <= target_id <= total_items:
                target_tf = TIMEFRAME_CONFIG[target_id - 1]["code"]
                cursor_idx = target_id - 1
                if target_tf in selected_codes:
                    selected_codes.remove(target_tf)
                else:
                    selected_codes.add(target_tf)
        elif key == "ESC" or key.lower() == "q":
            console.print("\n[yellow]Scan laghv shod.[/yellow]")
            sys.exit(0)

    # Return ordered list based on config sequence
    ordered_selected = [tf["code"] for tf in TIMEFRAME_CONFIG if tf["code"] in selected_codes]
    return ordered_selected


def render_scan_status(
    cycle: int,
    market_index: int,
    total_markets: int,
    symbol: str,
    price: float,
    pct_change: float,
    timeframes: List[str]
):
    """
    Render active scanning status bar in terminal.
    """
    chg_direction = "📈" if pct_change >= 0 else "📉"
    chg_color = "bright_green" if pct_change >= 0 else "bright_red"
    
    status_text = Text()
    status_text.append(f"🔁 Dore #{cycle}  ", style="bold cyan")
    status_text.append(f"|  🔍 Market {market_index}/{total_markets}  ", style="bold bright_white")
    status_text.append(f"|  ⚡ Namad: ", style="bold yellow")
    status_text.append(f"{symbol:<12} ", style="bold bright_yellow")
    status_text.append(f"|  💰 Gheymate Zendeh: ", style="bold white")
    status_text.append(f"{price:<12.4f} USDT  ", style="bold bright_white")
    status_text.append(f"|  {chg_direction} Navasane 24h: ", style="bold white")
    status_text.append(f"{pct_change:+.2f}%", style=f"bold {chg_color}")

    console.print(status_text)


def render_signal_box(signal_data: MultiTimeframeSignal, strategy_name: str = "Strategy"):
    """
    Render a stunning signal box when one or multiple timeframes trigger.
    """
    is_buy = (signal_data.primary_direction == SignalDirection.BUY)
    border_color = "bright_green" if is_buy else "bright_red"
    direction_badge = "🟢 BUY / LONG" if is_buy else "🔴 SELL / SHORT"
    bg_style = "on dark_green" if is_buy else "on dark_red"

    # Play alert sound
    play_alert_sound(is_buy=is_buy)

    header = Text()
    header.append(f"  🚨 {direction_badge}  |  {signal_data.symbol}  🚨  \n", style=f"bold white {bg_style}")

    body = Table.grid(padding=(0, 2))
    body.add_column(style="bold bright_white", justify="right")
    body.add_column(style="white", justify="left")

    body.add_row("🔸 Namade Moamelati (Symbol):", f"[bold yellow]{signal_data.symbol}[/bold yellow]")
    body.add_row("🔸 Jahate Position (Direction):", f"[{border_color} bold]{direction_badge}[/{border_color} bold]")
    body.add_row("🔸 Gheymate Lahze-i (Live Price):", f"[bold white]{signal_data.current_price:.4f} USDT[/bold white]")
    
    chg_sign = "+" if signal_data.pct_change_24h >= 0 else ""
    chg_color = "bright_green" if signal_data.pct_change_24h >= 0 else "bright_red"
    body.add_row("🔸 Navasane 24 Sa'ate (24h Change):", f"[{chg_color} bold]{chg_sign}{signal_data.pct_change_24h:.2f}%[/{chg_color} bold]")

    # Build colored timeframe badges
    tf_badges = Text()
    for sig in signal_data.signals:
        tf_info = TIMEFRAME_MAP.get(sig.timeframe, {})
        tf_color = tf_info.get("color", "bright_cyan")
        sig_dir_icon = "▲" if sig.direction == SignalDirection.BUY else "▼"
        tf_badges.append(f"[{sig.timeframe} {sig_dir_icon}] ", style=f"bold {tf_color}")

    body.add_row("⏱ Timeframe-haye Signal:", tf_badges)
    body.add_row("🎯 Tedade Timeframe-haye Taeed-konandeh:", f"[bold bright_cyan]{len(signal_data.signals)} Timeframe[/bold bright_cyan]")
    body.add_row("🧠 Strategy Name:", f"[bold bright_magenta]{strategy_name}[/bold bright_magenta]")
    
    # Show reasons from signals
    reasons = [f"[{s.timeframe}]: {s.reason}" for s in signal_data.signals if s.reason]
    if reasons:
        body.add_row("📝 Joz'iyate Dalayele Signal:", "\n".join(reasons))

    body.add_row("⏰ Zamane Sabt (Timestamp):", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    panel = Panel(
        body,
        title=f"[{border_color} bold]⚡ SIGNAL-E JADID PEYDA SHOD - {signal_data.symbol} ⚡[/{border_color} bold]",
        box=DOUBLE,
        border_style=border_color,
        padding=(1, 2)
    )
    
    console.print("\n")
    console.print(panel)
    console.print("\n")
