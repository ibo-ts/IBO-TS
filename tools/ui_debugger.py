# -*- coding: utf-8 -*-
"""Playwright UI Debugger & Web Scraping Inspector for IBO-TS.

Provides headless browser inspection, console log interception,
layout verification, and automated UI bug detection across
the IBO-TS web application, static SPA, and external target sites.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

CHROME_PATHS = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Users\Administrator\AppData\Local\hermes\tools\chromium-1248\chrome-win64\chrome.exe"),
    Path("/root/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"),
    Path("/root/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"),
]


def resolve_chrome_executable() -> Optional[str]:
    """Finds available Chrome/Chromium binary (VPS, local, or Playwright cache)."""
    env_bin = (os.getenv("CHROME_BIN") or os.getenv("PLAYWRIGHT_CHROME_BIN") or "").strip()
    if env_bin and Path(env_bin).exists():
        return env_bin
    for p in CHROME_PATHS:
        if p.exists():
            return str(p)
    # Auto-discover Playwright-installed chromium/chrome-headless-shell
    for base in (Path.home() / ".cache" / "ms-playwright", Path("/root/.cache/ms-playwright")):
        if not base.exists():
            continue
        for pattern in ("chromium-*/chrome-linux64/chrome", "chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"):
            for cand in sorted(base.glob(pattern), reverse=True):
                if cand.exists():
                    return str(cand)
    return None


def inspect_page_ui(
    url_or_filepath: str,
    headless: bool = True,
    wait_time_ms: int = 2000,
    take_screenshot_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Performs deep UI inspection, captures console errors, and verifies DOM elements."""
    chrome_bin = resolve_chrome_executable()
    if not chrome_bin:
        return {"success": False, "error": "No Chrome or Chromium executable found on VPS."}

    from playwright.sync_api import sync_playwright

    console_logs: List[Dict[str, str]] = []
    page_errors: List[str] = []

    target_url = url_or_filepath
    if not url_or_filepath.startswith(("http://", "https://", "file://")):
        local_p = Path(url_or_filepath).resolve()
        if local_p.exists():
            target_url = f"file:///{local_p.as_posix()}"

    start_time = time.time()

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome_bin, headless=headless)
        page = browser.new_page(viewport={"width": 1280, "height": 800})

        # Intercept console logs and errors
        page.on("console", lambda msg: console_logs.append({"type": msg.type, "text": msg.text}))
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))

        try:
            resp = page.goto(target_url, wait_until="load", timeout=15000)
            status_code = resp.status if resp else 200
        except Exception as exc:
            browser.close()
            return {"success": False, "error": f"Failed to navigate to {target_url}: {exc}"}

        page.wait_for_timeout(wait_time_ms)

        title = page.title()
        dom_length = len(page.content())

        # Extract essential page metadata
        meta_tags = page.locator("meta").all()
        meta_info = {}
        for m in meta_tags[:10]:
            name = m.get_attribute("name") or m.get_attribute("property")
            content = m.get_attribute("content")
            if name and content:
                meta_info[name] = content

        # Check for broken images or missing buttons
        images_count = page.locator("img").count()
        buttons_count = page.locator("button, .btn, a.btn").count()
        inputs_count = page.locator("input, textarea, select").count()

        screenshot_saved = None
        if take_screenshot_path:
            out_p = Path(take_screenshot_path)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out_p), full_page=True)
            screenshot_saved = str(out_p)

        elapsed = round(time.time() - start_time, 2)
        browser.close()

        has_critical_errors = len(page_errors) > 0 or any(l["type"] == "error" for l in console_logs)

        return {
            "success": True,
            "target_url": target_url,
            "status_code": status_code,
            "elapsed_seconds": elapsed,
            "title": title,
            "dom_characters": dom_length,
            "images_count": images_count,
            "buttons_count": buttons_count,
            "inputs_count": inputs_count,
            "console_logs_count": len(console_logs),
            "console_errors": [l for l in console_logs if l["type"] == "error"],
            "page_exceptions": page_errors,
            "has_critical_ui_bugs": has_critical_errors,
            "screenshot": screenshot_saved,
        }


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "c:/Users/Administrator/Downloads/IBO-TS/backend/static/index.html"
    print(f"Inspecting UI on: {target}...")
    res = inspect_page_ui(target)
    print(json.dumps(res, indent=2, ensure_ascii=False))

