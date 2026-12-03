# -*- coding: utf-8 -*-
"""Tests for Playwright UI Debugger & Web Scraping Inspector."""

import pytest
from pathlib import Path

from tools.ui_debugger import resolve_chrome_executable, inspect_page_ui


def test_chrome_executable_resolution():
    """Verifies Chrome/Chromium resolution helper returns an existing path when available."""
    executable = resolve_chrome_executable()
    if executable is None:
        pytest.skip("Chrome/Chromium executable not available in this environment")
    assert Path(executable).exists(), f"Path {executable} must physically exist."


def test_ui_inspection_on_local_html(tmp_path):
    """Verifies headless UI inspection, DOM counting, and title extraction."""
    test_html = tmp_path / "test_ui.html"
    test_html.write_text(
        """<!DOCTYPE html>
        <html lang="fa" dir="rtl">
        <head>
            <meta charset="utf-8">
            <title>تست واسط کاربری IBO-TS</title>
        </head>
        <body class="bg-white">
            <h1 class="text-xl font-bold">داشبورد سیستم معاملاتی</h1>
            <button class="btn btn-primary" id="btn-trade">شروع ترید</button>
            <input type="text" placeholder="حجم معامله" id="volume-input" />
            <img src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxMCIgaGVpZ2h0PSIxMCI+PC9zdmc+" alt="icon" />
        </body>
        </html>""",
        encoding="utf-8",
    )

    res = inspect_page_ui(str(test_html), headless=True, wait_time_ms=500)
    if not res.get("success") and "No Chrome or Chromium executable found" in str(res.get("error", "")):
        pytest.skip("Chrome/Chromium executable not available in this environment")

    assert res["success"] is True
    assert "تست واسط کاربری IBO-TS" in res["title"]
    assert res["buttons_count"] == 1
    assert res["inputs_count"] == 1
    assert res["images_count"] == 1
    assert res["has_critical_ui_bugs"] is False
    assert len(res["console_errors"]) == 0

