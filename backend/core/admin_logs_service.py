"""
IBO-TS Admin Logs Service
Executes latest_details.py with intelligent caching, captures ANSI terminal output,
converts it to stylized HTML, and provides live service status.
"""

import sys
import os
import re
import html
import time
import subprocess
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Dict, Any

TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))
BASE_DIR = Path(__file__).resolve().parent.parent.parent
SCRIPT_PATH = BASE_DIR / "latest_details.py"

_CACHE: Dict[str, Any] = {
    "timestamp": 0.0,
    "data": None,
}
CACHE_TTL_SECONDS = 3.0  # 3 second TTL to prevent subprocess saturation on live polling


def ansi_to_html(raw_ansi: str) -> str:
    """Converts terminal ANSI color and style escape codes to web-safe styled HTML spans."""
    escaped = html.escape(raw_ansi)

    # ANSI code mappings to sleek modern terminal CSS
    color_map = {
        "1": 'font-weight:700;',
        "2": 'opacity:0.75;',
        "31": 'color:#f87171;',  # Red
        "32": 'color:#4ade80;',  # Green
        "33": 'color:#facc15;',  # Yellow
        "35": 'color:#c084fc;',  # Magenta
        "36": 'color:#38bdf8;',  # Cyan
        "37": 'color:#f8fafc;',  # White
        "40": 'background-color:#0f172a;padding:1px 3px;border-radius:2px;',
        "44": 'background-color:#1e3a8a;padding:1px 3px;border-radius:2px;',
    }

    current_open_spans = 0

    def replace_ansi(match: re.Match) -> str:
        nonlocal current_open_spans
        codes_str = match.group(1)
        if not codes_str or codes_str == "0":
            # Reset all styles
            closing = "</span>" * current_open_spans
            current_open_spans = 0
            return closing

        codes = [c.strip() for c in codes_str.split(";")]
        styles = []
        for code in codes:
            if code in ("0", ""):
                closing = "</span>" * current_open_spans
                current_open_spans = 0
                return closing
            if code in color_map:
                styles.append(color_map[code])

        if styles:
            current_open_spans += 1
            return f'<span style="{"".join(styles)}">'
        return ""

    html_out = re.sub(r"\x1b\[([0-9;]*)m", replace_ansi, escaped)
    if current_open_spans > 0:
        html_out += "</span>" * current_open_spans
    return html_out


def get_tehran_now_str() -> str:
    return datetime.now(TEHRAN_TZ).strftime("%Y-%m-%d %H:%M:%S")


def execute_latest_details(force: bool = False) -> Dict[str, Any]:
    """Executes latest_details.py and returns structured live status and HTML."""
    now = time.time()
    if not force and _CACHE["data"] and (now - _CACHE["timestamp"] < CACHE_TTL_SECONDS):
        cached_result = dict(_CACHE["data"])
        cached_result["cached"] = True
        return cached_result

    start_t = time.perf_counter()
    status_label = "STOPPED"
    raw_output = ""
    error_msg = ""
    returncode = -1

    try:
        # Execute latest_details.py using the active python interpreter
        py_exec = sys.executable
        res = subprocess.run(
            [py_exec, str(SCRIPT_PATH)],
            capture_output=True,
            text=True,
            cwd=str(BASE_DIR),
            timeout=12.0,
        )
        returncode = res.returncode
        raw_output = res.stdout
        if res.stderr:
            error_msg = res.stderr

        if returncode == 0 and "IBO-TS MASTER SYSTEM" in raw_output:
            status_label = "RUNNING"
        else:
            status_label = "STOPPED"
    except subprocess.TimeoutExpired:
        status_label = "STOPPED"
        error_msg = "Execution timed out after 12 seconds."
        raw_output = f"[ERROR] Timeout: {error_msg}"
    except Exception as exc:
        status_label = "STOPPED"
        error_msg = str(exc)
        raw_output = f"[ERROR] Failed to run latest_details.py: {error_msg}"

    elapsed_ms = round((time.perf_counter() - start_t) * 1000, 1)
    tehran_time = get_tehran_now_str()

    html_content = ansi_to_html(raw_output)

    result = {
        "status": status_label,
        "returncode": returncode,
        "tehran_time": tehran_time,
        "elapsed_ms": elapsed_ms,
        "error": error_msg,
        "html_output": html_content,
        "raw_output": raw_output,
        "cached": False,
    }

    _CACHE["timestamp"] = now
    _CACHE["data"] = result
    return result

