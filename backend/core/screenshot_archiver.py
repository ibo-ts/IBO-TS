from __future__ import annotations
import logging
"""Real TradingView 1m Light-Theme Native Long/Short Position Screenshot & /gdrive Archiver."""

import hashlib
import io
import os
import shutil
import subprocess
import threading
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
logger = logging.getLogger(__name__)
try:
    from PIL import Image, ImageDraw, ImageFont
except Exception as exc:  # optional dependency in some CI/test envs
    logger.debug("PIL unavailable: %s", exc)
    Image = ImageDraw = ImageFont = None

SCREENSHOT_DIR = Path(__file__).resolve().parents[1] / "data" / "trade_screenshots"
ARCHIVE_OUTBOX = Path(__file__).resolve().parents[1] / "data" / "gdrive_archive_outbox"
_TV_SYMBOL_CACHE: Dict[str, str] = {}
PREFERRED_EXCHANGES = (
    "BINANCE",
    "BYBIT",
    "OKX",
    "MEXC",
    "BITGET",
    "KUCOIN",
    "GATEIO",
    "HTX",
    "BINGX",
    "COINBASE",
)


def _resolve_tradingview_symbol(symbol: str) -> str:
    """Resolve the exact valid EXCHANGE:SYMBOL on TradingView via official symbol search."""
    clean = str(symbol or "BTCUSDT").upper().strip()
    if ":" in clean:
        return clean
    if not clean.endswith("USDT"):
        clean = f"{clean}USDT"
    if clean in _TV_SYMBOL_CACHE:
        return _TV_SYMBOL_CACHE[clean]

    try:
        resp = httpx.get(
            "https://symbol-search.tradingview.com/symbol_search/v3/",
            params={"text": clean, "lang": "en", "domain": "production"},
            headers={
                "Origin": "https://www.tradingview.com",
                "Referer": "https://www.tradingview.com/",
                "User-Agent": "Mozilla/5.0",
            },
            timeout=6.0,
        )
        if resp.status_code == 200:
            items = resp.json().get("symbols") or []
            exact = [
                s for s in items
                if str(s.get("symbol", "")).upper().replace(".P", "") == clean
            ] or items
            for pref in PREFERRED_EXCHANGES:
                for item in exact:
                    ex = str(item.get("exchange", "")).upper()
                    if ex == pref:
                        resolved = f"{ex}:{item.get('symbol')}"
                        _TV_SYMBOL_CACHE[clean] = resolved
                        return resolved
            if exact:
                ex = str(exact[0].get("exchange", "BINANCE")).upper()
                resolved = f"{ex}:{exact[0].get('symbol', clean)}"
                _TV_SYMBOL_CACHE[clean] = resolved
                return resolved
    except Exception as exc:
        logger.debug("suppressed exception in screenshot_archiver.py: %s", exc)
        pass

    return f"BINANCE:{clean}"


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
        except Exception as exc:
            logger.debug("suppressed exception in screenshot_archiver.py: %s", exc)
            pass
    global_str = dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    tehran_dt = dt + timedelta(hours=3, minutes=30)
    jy, jm, jd = _gregorian_to_jalali(tehran_dt.year, tehran_dt.month, tehran_dt.day)
    iran_str = f"IRAN (SHAMSI): {jy:04d}/{jm:02d}/{jd:02d} {tehran_dt:%H:%M:%S} IRST"
    return global_str, iran_str


def _load_font(size: int):
    for candidate in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size)
            except Exception as exc:
                logger.debug("suppressed exception in screenshot_archiver.py: %s", exc)
                pass
    if ImageFont is None:
        return None
    return ImageFont.load_default()


def _capture_native_tradingview_position(
    tv_symbol: str,
    is_long: bool,
    entry_price: float,
    tp_price: float,
    sl_price: float,
    duration_minutes: float = 15.0,
):
    """Open real TradingView 1m Light chart, place official Long/Short Position tool aligned to Entry->Exit bars, enable Always show stats, and capture."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return None
    try:
        from playwright.sync_api import sync_playwright

        url = (
            "https://s.tradingview.com/widgetembed/"
            f"?symbol={tv_symbol}&interval=1&theme=light&style=1"
            "&studies=%5B%5D&hide_side_toolbar=0&hidevolume=1&withdateranges=0"
        )
        tool_name = "LineToolRiskRewardLong" if is_long else "LineToolRiskRewardShort"
        # Rightmost active candle on TradingView widgetembed sits near ~0.87 width; place entry left of it by duration
        bars_ratio = min(0.55, max(0.08, (duration_minutes / 90.0) * 0.55))
        entry_x_ratio = round(0.86 - bars_ratio, 3)

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            try:
                pg = browser.new_page(viewport={"width": 1200, "height": 540})
                pg.goto(url, wait_until="domcontentloaded", timeout=20000)
                canvas = pg.locator('[data-name="pane-canvas"]').first
                canvas.wait_for(timeout=15000)
                pg.wait_for_timeout(2500)

                # Remove Volume indicator cleanly so chart has 0 indicators
                vol_item = pg.locator('[data-name="legend-source-item"]').nth(1)
                if vol_item.count() > 0:
                    vol_item.hover(force=True)
                    pg.wait_for_timeout(150)
                    del_btn = vol_item.locator('[data-name="legend-delete-action"]').first
                    if del_btn.count() > 0:
                        del_btn.click(force=True)
                        pg.wait_for_timeout(200)

                # Select official TradingView Long or Short Position tool
                grp = pg.locator('[data-name="linetool-group-prediction-and-measurement"]')
                grp.hover()
                pg.wait_for_timeout(150)
                grp.locator('[class*="arrow"]').first.click(force=True)
                pg.wait_for_timeout(350)
                pg.locator(f'[data-name="{tool_name}"]').click()
                pg.wait_for_timeout(350)

                box = canvas.bounding_box()
                if box:
                    start_x = box["x"] + box["width"] * entry_x_ratio
                    mid_y = box["y"] + box["height"] * 0.5
                    target_end_x = box["x"] + box["width"] * 0.905
                    pg.mouse.click(start_x, mid_y)
                    pg.wait_for_timeout(500)

                    # Find exact right-edge handle (cursor becomes 'ew-resize') and stretch to rightmost TP/SL candle
                    handle_x = start_x + 165
                    for dx in range(130, 220, 4):
                        pg.mouse.move(start_x + dx, mid_y)
                        cur = pg.evaluate("() => getComputedStyle(document.querySelector('[data-name=\"pane-canvas\"]')).cursor")
                        if cur == "ew-resize":
                            handle_x = start_x + dx
                            break
                    pg.mouse.move(handle_x, mid_y)
                    pg.mouse.down()
                    pg.mouse.move(target_end_x, mid_y, steps=15)
                    pg.mouse.up()
                    pg.wait_for_timeout(400)

                # Open Position Properties dialog -> commit Entry/TP/SL in safe order + turn on Always show stats
                settings_btn = pg.locator('[data-name="settings"]').first
                if settings_btn.count() > 0:
                    settings_btn.click(timeout=4000)
                    pg.wait_for_timeout(500)
                    dlg_inputs = pg.locator('[role="dialog"] input[type="text"], [data-dialog-name] input[type="text"]')
                    cnt = dlg_inputs.count()
                    if cnt >= 9:
                        order = ((6, tp_price), (8, sl_price), (3, entry_price), (6, tp_price), (8, sl_price)) if is_long else ((8, sl_price), (6, tp_price), (3, entry_price), (8, sl_price), (6, tp_price))
                        for idx, val in order:
                            inp = dlg_inputs.nth(idx)
                            inp.click()
                            pg.keyboard.press("Control+a")
                            pg.keyboard.press("Backspace")
                            pg.keyboard.type(f"{val:g}")
                            pg.keyboard.press("Tab")
                            pg.wait_for_timeout(120)
                    # Enable 'Always show stats' in Style tab so Target/PnL/Stop stay visible on chart
                    style_tab = pg.locator('[role="dialog"]').get_by_text("Style", exact=True).first
                    if style_tab.count() > 0:
                        style_tab.click()
                        pg.wait_for_timeout(300)
                        always_lbl = pg.locator('[role="dialog"] label').filter(has_text="Always show stats").first
                        if always_lbl.count() > 0:
                            cb = always_lbl.locator("input[type='checkbox']").first
                            if cb.count() > 0 and not cb.is_checked():
                                always_lbl.click()
                                pg.wait_for_timeout(200)
                    ok_btn = pg.locator('[data-name="submit-button"], button[name="submit"]').first
                    if ok_btn.count() > 0:
                        ok_btn.click()
                    else:
                        pg.keyboard.press("Enter")
                    pg.wait_for_timeout(500)

                if box:
                    pg.mouse.click(box["x"] + box["width"] * 0.15, box["y"] + box["height"] * 0.85)
                    pg.wait_for_timeout(250)
                pg.keyboard.press("Alt+r")
                pg.wait_for_timeout(600)

                shot = pg.screenshot()
                return Image.open(io.BytesIO(shot)).convert("RGB")
            finally:
                browser.close()
    except Exception as exc:
        logger.debug("suppressed exception in screenshot_archiver.py: %s", exc)
        return None


def render_trade_screenshot_png(trade: Dict[str, Any]) -> bytes:
    """Capture real TradingView 1m chart + official Long/Short Position tool and add IBO-TS branding."""
    width, height = 1200, 700
    if Image is None:
        return b""
    img = Image.new("RGB", (width, height), (255, 255, 255))

    raw_symbol = str(trade.get("symbol") or "BTCUSDT").upper()
    tv_symbol = _resolve_tradingview_symbol(raw_symbol)
    direction = str(trade.get("direction") or "BUY").upper()
    is_long = direction != "SELL"
    status = str(trade.get("status") or "").upper()
    try:
        pnl = float(trade.get("pnl_pct") or 0.0)
    except Exception as exc:
        logger.debug("suppressed exception in screenshot_archiver.py: %s", exc)
        pnl = 0.0
    is_sl = "SL" in status or (pnl < 0 and "TP" not in status)
    is_tp = not is_sl

    entry_price = float(trade.get("entry_price") or 100.0)
    exit_price = float(trade.get("exit_price") or entry_price)
    tp_price = float(
        trade.get("tp_price")
        or trade.get("tp1")
        or (exit_price if is_tp else entry_price * (1.02 if is_long else 0.98))
    )
    sl_price = float(
        trade.get("sl_price")
        or trade.get("stop_loss")
        or (exit_price if is_sl else entry_price * (0.99 if is_long else 1.01))
    )
    trade_id = str(trade.get("id") or "0")

    duration_minutes = 15.0
    try:
        t_en = trade.get("entry_time")
        t_ex = trade.get("exit_time") or trade.get("time")
        if t_en and t_ex:
            dt_en = datetime.fromisoformat(str(t_en).replace("Z", "+00:00"))
            dt_ex = datetime.fromisoformat(str(t_ex).replace("Z", "+00:00"))
            diff_m = (dt_ex - dt_en).total_seconds() / 60.0
            if diff_m > 0:
                duration_minutes = diff_m
    except Exception as exc:
        logger.debug("suppressed exception in screenshot_archiver.py: %s", exc)
        pass

    tv_img = _capture_native_tradingview_position(
        tv_symbol=tv_symbol,
        is_long=is_long,
        entry_price=entry_price,
        tp_price=tp_price,
        sl_price=sl_price,
        duration_minutes=duration_minutes,
    )
    if tv_img is not None:
        img.paste(tv_img, (0, 68))

    draw = ImageDraw.Draw(img, "RGBA")
    f_title = _load_font(24)
    f_badge = _load_font(28)
    f_bold = _load_font(16)
    f_small = _load_font(13)

    # Top IBO-TS branding bar + bold promotional TP/SL result
    draw.rectangle([0, 0, width, 68], fill=(248, 250, 252, 255))
    draw.line([(0, 68), (width, 68)], fill=(226, 232, 240, 255), width=2)
    pos_label = "LONG POSITION" if is_long else "SHORT POSITION"
    draw.text(
        (28, 20),
        f"IBO-TS  |  {tv_symbol} · 1m · {pos_label}",
        fill=(15, 23, 42, 255),
        font=f_title,
    )

    pnl_text = f"{pnl:+.2f}% TP" if is_tp else f"{-abs(pnl):.2f}% SL"
    pill_bg = (209, 250, 229, 255) if is_tp else (255, 228, 230, 255)
    pill_fg = (4, 120, 87, 255) if is_tp else (190, 18, 60, 255)
    draw.rounded_rectangle([880, 10, 1175, 58], radius=12, fill=pill_bg, outline=pill_fg, width=2)
    draw.text((905, 18), pnl_text, fill=pill_fg, font=f_badge)

    # Bottom dual Global + Iran Jalali entry bar & anti-abuse hash (never overlaps chart)
    global_ts, iran_ts = _format_dual_timestamps(trade.get("entry_time") or trade.get("time"))
    draw.rectangle([0, 608, width, height], fill=(248, 250, 252, 255))
    draw.line([(0, 608), (width, 608)], fill=(226, 232, 240, 255), width=2)
    draw.text(
        (28, 618),
        f"ENTRY: {entry_price:g} | TP: {tp_price:g} | SL: {sl_price:g} | GLOBAL: {global_ts}",
        fill=(15, 23, 42, 255),
        font=f_bold,
    )
    draw.text((28, 654), iran_ts, fill=(51, 65, 85, 255), font=f_bold)

    verify_tag = hashlib.sha256(f"{trade_id}:{tv_symbol}:{global_ts}".encode()).hexdigest()[:10].upper()
    draw.text(
        (760, 656),
        f"IBO-TS VERIFIED #{trade_id} [{verify_tag}]",
        fill=(100, 116, 139, 255),
        font=f_small,
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


_ARCHIVE_LOCK = threading.Lock()
_GDRIVE_BIN_DIR = Path(r"C:\Users\Administrator\.gemini\antigravity\plugin_data\gdrive\bin")
_GDRIVE_CANDIDATES = (
    r"C:\Users\Administrator\.gemini\config\plugins\gdrive\skills\gdrive\scripts\gdrive.cmd",
    r"C:\Users\Administrator\.gemini\antigravity\bin\gdrive.cmd",
)


def _find_gdrive_cmd() -> Optional[str]:
    if _GDRIVE_BIN_DIR.exists():
        exes = sorted(_GDRIVE_BIN_DIR.glob("gdrive-*.exe"), reverse=True)
        if exes:
            return str(exes[0])
    for cand in _GDRIVE_CANDIDATES:
        if Path(cand).exists():
            return cand
    return shutil.which("gdrive")


def _upload_to_gdrive(zip_path: Path) -> bool:
    """Upload archive zip to connected Google Drive account standalone (works under LocalSystem too)."""
    cmd_path = _find_gdrive_cmd()
    if not cmd_path:
        return False
    env = os.environ.copy()
    # Ensure LocalSystem service resolves the Administrator plugin credentials
    if os.name == "nt" and Path(r"C:\Users\Administrator").exists():
        env.setdefault("USERPROFILE", r"C:\Users\Administrator")
        env["HOME"] = r"C:\Users\Administrator"
        env["USERPROFILE"] = r"C:\Users\Administrator"
        env["APPDATA"] = r"C:\Users\Administrator\AppData\Roaming"
        env["LOCALAPPDATA"] = r"C:\Users\Administrator\AppData\Local"
    try:
        res = subprocess.run(
            [cmd_path, "mutate", "upload", str(zip_path)],
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
            check=False,
        )
        return res.returncode == 0
    except Exception as exc:
        logger.debug("suppressed exception in screenshot_archiver.py: %s", exc)
        return False


def archive_if_needed(batch_size: int = 100) -> Dict[str, Any]:
    """Thread-safe batch archiver: when screenshots >= batch_size, zip, upload to /gdrive, and delete local originals ONLY on confirmed upload."""
    with _ARCHIVE_LOCK:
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
        if uploaded:
            for f in batch:
                f.unlink(missing_ok=True)
            zip_path.unlink(missing_ok=True)

        return {
            "archived": True,
            "gdrive_uploaded": uploaded,
            "count": len(batch),
            "deleted_from_backend": len(batch) if uploaded else 0,
        }


def trigger_background_archive(batch_size: int = 100) -> None:
    """Non-blocking fire-and-forget trigger so screenshot serving never lags."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return
    if not SCREENSHOT_DIR.exists():
        return
    count = sum(1 for p in SCREENSHOT_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".webp"})
    if count < batch_size:
        return
    threading.Thread(target=archive_if_needed, args=(batch_size,), daemon=True).start()
