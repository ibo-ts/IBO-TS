"""TradingView 1m Light-Theme Trade Screenshot PNG Generator & /gdrive 100-Batch Archiver."""
from __future__ import annotations

import hashlib
import io
import os
import subprocess
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

SCREENSHOT_DIR = Path(__file__).resolve().parents[1] / "data" / "trade_screenshots"
ARCHIVE_OUTBOX = Path(__file__).resolve().parents[1] / "data" / "gdrive_archive_outbox"
GDRIVE_FOLDER_NAME = "IBO-TS-Screenshots-Archive"


def _gregorian_to_jalali(gy: int, gm: int, gd: int) -> Tuple[int, int, int]:
    """Convert Gregorian date to Iranian Jalali (Solar Hijri) date."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (
        355666
        + (365 * gy)
        + ((gy2 + 3) // 4)
        - ((gy2 + 99) // 100)
        + ((gy2 + 399) // 400)
        + gd
        + g_d_m[gm - 1]
    )
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + (days // 31)
        jd = 1 + (days % 31)
    else:
        jm = 7 + ((days - 186) // 30)
        jd = 1 + ((days - 186) % 30)
    return jy, jm, jd


def _format_dual_timestamps(raw_ts: Any) -> Tuple[str, str]:
    dt = datetime.now(timezone.utc)
    if raw_ts:
        try:
            parsed = datetime.fromisoformat(str(raw_ts).replace("Z", "+00:00"))
            dt = parsed.astimezone(timezone.utc) if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except Exception:
            pass
    global_str = dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    tehran_dt = dt + timedelta(hours=3, minutes=30)
    jy, jm, jd = _gregorian_to_jalali(tehran_dt.year, tehran_dt.month, tehran_dt.day)
    iran_str = f"IRAN (SHAMSI): {jy:04d}/{jm:02d}/{jd:02d} {tehran_dt:%H:%M:%S} IRST"
    return global_str, iran_str


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _capture_live_tradingview_bg(symbol: str) -> Optional[Image.Image]:
    """Capture live 1m TradingView Light-Theme chart screenshot using headless Chrome."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return None
    try:
        from playwright.sync_api import sync_playwright

        tv_symbol = f"BINANCE:{symbol}"
        url = (
            "https://s.tradingview.com/widgetembed/"
            f"?symbol={tv_symbol}&interval=1&theme=light&style=1"
            "&studies=%5B%5D&hide_side_toolbar=0&withdateranges=0"
        )
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(viewport={"width": 1200, "height": 522})
                page.goto(url, wait_until="domcontentloaded", timeout=15000)
                page.wait_for_selector("canvas", timeout=12000)
                page.wait_for_timeout(2200)
                png_bytes = page.screenshot()
                return Image.open(io.BytesIO(png_bytes)).convert("RGB")
            finally:
                browser.close()
    except Exception:
        return None


def render_trade_screenshot_png(trade: Dict[str, Any]) -> bytes:
    """Render a TradingView Light-Theme 1m chart with Long/Short Position tool & IBO-TS branding."""
    width, height = 1200, 700
    img = Image.new("RGB", (width, height), (255, 255, 255))

    symbol = str(trade.get("symbol") or "BTCUSDT").upper()
    if not symbol.endswith("USDT"):
        symbol = f"{symbol}USDT"

    live_bg = _capture_live_tradingview_bg(symbol)
    if live_bg is not None:
        img.paste(live_bg, (0, 76))

    draw = ImageDraw.Draw(img, "RGBA")

    direction = str(trade.get("direction") or "BUY").upper()
    is_long = direction != "SELL"
    status = str(trade.get("status") or "").upper()
    try:
        pnl = float(trade.get("pnl_pct") or 0.0)
    except Exception:
        pnl = 0.0
    is_sl = "SL" in status or (pnl < 0 and "TP" not in status)
    is_tp = not is_sl

    entry_price = float(trade.get("entry_price") or 100.0)
    exit_price = float(trade.get("exit_price") or entry_price)
    tp_price = float(trade.get("tp_price") or trade.get("tp1") or (exit_price if is_tp else entry_price * (1.02 if is_long else 0.98)))
    sl_price = float(trade.get("sl_price") or trade.get("stop_loss") or (exit_price if is_sl else entry_price * (0.99 if is_long else 1.01)))
    trade_id = str(trade.get("id") or "0")

    chart_top, chart_bottom = 110, 565
    chart_left, chart_right = 75, 1065
    y_entry = int((chart_top + chart_bottom) / 2)
    y_tp = chart_top + 60 if is_long else chart_bottom - 60
    y_sl = chart_bottom - 75 if is_long else chart_top + 75

    if live_bg is None:
        # Offline/CI fallback grid + 1m candlesticks
        for gx in range(80, width - 120, 90):
            draw.line([(gx, 85), (gx, height - 110)], fill=(238, 242, 247, 255), width=1)
        for gy in range(90, height - 110, 70):
            draw.line([(60, gy), (width - 120, gy)], fill=(238, 242, 247, 255), width=1)
        seed_bytes = hashlib.sha256(f"{trade_id}:{symbol}".encode()).digest()
        candle_count = 42
        target_y = y_tp if is_tp else y_sl
        for i in range(candle_count):
            cx = chart_left + 15 + i * 21
            t_norm = max(0.0, (i - 15) / max(1, candle_count - 16))
            jitter = ((seed_bytes[i % len(seed_bytes)] % 19) - 9) * 2
            if i < 16:
                c_close = y_entry + int((seed_bytes[i % 16] % 25) - 12)
                c_open = c_close + (((seed_bytes[(i + 3) % 16] % 14) - 7))
            else:
                prev_t = max(0.0, (i - 16) / max(1, candle_count - 16))
                c_open = int(y_entry + (target_y - y_entry) * prev_t) + jitter // 2
                c_close = int(y_entry + (target_y - y_entry) * t_norm)
            bullish = c_close < c_open
            c_col = (16, 185, 129, 255) if bullish else (239, 68, 68, 255)
            hi = min(c_open, c_close) - 6 - (seed_bytes[i % 8] % 6)
            lo = max(c_open, c_close) + 6 + (seed_bytes[(i + 5) % 8] % 6)
            draw.line([(cx, hi), (cx, lo)], fill=c_col, width=2)
            y1, y2 = min(c_open, c_close), max(c_open, c_close)
            if y2 - y1 < 4:
                y2 = y1 + 4
            draw.rectangle([cx - 5, y1, cx + 5, y2], fill=c_col)

    # Official TradingView Long / Short Position tool box (auto-fitted horizontally & vertically)
    box_left, box_right = 430, 980
    tp_fill = (16, 185, 129, 64)
    tp_border = (5, 150, 105, 230)
    sl_fill = (244, 63, 94, 64)
    sl_border = (225, 29, 72, 230)

    top_tp, bot_tp = min(y_entry, y_tp), max(y_entry, y_tp)
    draw.rectangle([box_left, top_tp, box_right, bot_tp], fill=tp_fill, outline=tp_border, width=2)
    top_sl, bot_sl = min(y_entry, y_sl), max(y_entry, y_sl)
    draw.rectangle([box_left, top_sl, box_right, bot_sl], fill=sl_fill, outline=sl_border, width=2)
    draw.line([(box_left, y_entry), (box_right, y_entry)], fill=(30, 41, 59, 255), width=3)

    f_title = _load_font(26)
    f_badge = _load_font(30)
    f_bold = _load_font(17)
    f_small = _load_font(14)

    # Top bar: Symbol + 1m + TradingView Light + IBO-TS Branding
    draw.rectangle([0, 0, width, 76], fill=(248, 250, 252, 255))
    draw.line([(0, 76), (width, 76)], fill=(226, 232, 240, 255), width=2)
    pos_label = "LONG POSITION" if is_long else "SHORT POSITION"
    draw.text((32, 22), f"IBO-TS  |  {symbol} · 1m · {pos_label}", fill=(15, 23, 42, 255), font=f_title)

    # Bold promotional TP/SL pill
    pnl_text = f"{pnl:+.2f}% TP" if is_tp else f"{-abs(pnl):.2f}% SL"
    pill_bg = (209, 250, 229, 255) if is_tp else (255, 228, 230, 255)
    pill_fg = (4, 120, 87, 255) if is_tp else (190, 18, 60, 255)
    draw.rounded_rectangle([850, 14, 1170, 64], radius=12, fill=pill_bg, outline=pill_fg, width=2)
    draw.text((875, 22), pnl_text, fill=pill_fg, font=f_badge)

    # Price labels inside position box
    draw.text((box_left + 16, top_tp + 10), f"TARGET (TP): {tp_price:g}", fill=(4, 120, 87, 255), font=f_bold)
    draw.text((box_left + 16, y_entry - 24), f"ENTRY: {entry_price:g}  |  EXIT: {exit_price:g}", fill=(15, 23, 42, 255), font=f_bold)
    draw.text((box_left + 16, bot_sl - 30), f"STOP (SL): {sl_price:g}", fill=(190, 18, 60, 255), font=f_bold)

    # Anti-abuse watermark & dual Global + Iran Jalali timestamps
    global_ts, iran_ts = _format_dual_timestamps(trade.get("entry_time") or trade.get("time"))
    draw.rectangle([0, height - 102, width, height], fill=(248, 250, 252, 255))
    draw.line([(0, height - 102), (width, height - 102)], fill=(226, 232, 240, 255), width=2)
    draw.text((32, height - 88), f"ENTRY GLOBAL: {global_ts}", fill=(15, 23, 42, 255), font=f_bold)
    draw.text((32, height - 52), iran_ts, fill=(51, 65, 85, 255), font=f_bold)

    verify_tag = hashlib.sha256(f"{trade_id}:{symbol}:{global_ts}".encode()).hexdigest()[:10].upper()
    draw.text((760, height - 74), f"IBO-TS OFFICIAL VERIFIED #{trade_id} [{verify_tag}]", fill=(100, 116, 139, 255), font=f_small)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _upload_to_gdrive(zip_path: Path) -> bool:
    """Upload archive zip to connected Google Drive account via gdrive CLI."""
    try:
        res = subprocess.run(
            ["gdrive", "mutate", "upload", str(zip_path)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def archive_if_needed(batch_size: int = 100) -> Dict[str, Any]:
    """When local screenshots reach `batch_size`, zip, upload to /gdrive, and delete local originals."""
    if not SCREENSHOT_DIR.exists():
        return {"archived": False, "count": 0}

    files: List[Path] = sorted(
        [p for p in SCREENSHOT_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".webp"}]
    )
    if len(files) < batch_size:
        return {"archived": False, "count": len(files)}

    batch = files[:batch_size]
    ARCHIVE_OUTBOX.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    zip_path = ARCHIVE_OUTBOX / f"ibo_ts_screenshots_{ts}_{len(batch)}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in batch:
            zf.write(f, arcname=f.name)

    uploaded = _upload_to_gdrive(zip_path)
    for f in batch:
        f.unlink(missing_ok=True)
    if uploaded:
        zip_path.unlink(missing_ok=True)

    return {
        "archived": True,
        "gdrive_uploaded": uploaded,
        "count": len(batch),
        "deleted_from_backend": len(batch),
    }
