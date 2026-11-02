# -*- coding: utf-8 -*-
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, "backend")
from dotenv import load_dotenv
load_dotenv("backend/.env")
from core.auth_utils import create_access_token

def run_tests():
    token_withbot = create_access_token(103, "sub_withbot@example.com")
    token_unsub = create_access_token(101, "unsub@example.com")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = browser.new_page()

        print("\n--- [TEST 1] Navigation to Download Page & Direct APK Download ---", flush=True)
        page.goto("http://localhost/")
        page.wait_for_timeout(1000)

        dl_link = page.locator(".tpl-dock a[href='/download'], .site-footer a[href='/download']").first
        dl_link.scroll_into_view_if_needed()
        dl_link.click()
        page.wait_for_timeout(1000)

        current_url = page.url
        print(f"Navigated URL: {current_url}", flush=True)
        assert "/download" in current_url, f"Expected /download in URL, got {current_url}"
        assert ":3001" not in current_url, f"URL should NOT redirect to :3001, got {current_url}"

        title = page.title()
        print(f"Page Title: {title}", flush=True)
        assert "دانلود اپلیکیشن" in title

        apk_btn = page.locator("a[href='/download/ibo-ts-trader.apk']")
        assert apk_btn.is_visible()
        btn_text = apk_btn.inner_text()
        print(f"APK Button text: {btn_text}", flush=True)
        assert "(" not in btn_text and ")" not in btn_text

        response = page.request.get("http://localhost/download/ibo-ts-trader.apk")
        print(f"APK download HTTP status: {response.status}", flush=True)
        assert response.status == 200
        content_type = response.headers.get("content-type", "")
        assert "application/vnd.android.package-archive" in content_type
        body_bytes = response.body()
        print(f"APK file size: {len(body_bytes)} bytes", flush=True)
        assert len(body_bytes) > 200000
        print("PASS: Download page & APK download work seamlessly without any redirect to 3001!", flush=True)

        print("\n--- [TEST 2] Dashboard View Cleanliness for Active Subscriber ---", flush=True)
        page.goto("http://localhost/#dashboard")
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_withbot}')")
        page.reload()
        page.wait_for_selector("#dashboardSection", state="visible", timeout=10000)

        dash = page.locator("#dashboardSection")
        assert dash.is_visible()

        # Check that settings clutter is GONE
        assert page.locator("#dashboardSection #telegramCard").count() == 0, "telegramCard must NOT exist inside dashboard"
        assert page.locator("#dashboardSection #capitalPctSlider").count() == 0, "capitalPctSlider must NOT exist inside dashboard"
        print("Confirmed: Settings clutter is completely removed from dashboard", flush=True)

        # Check that embedded signals table is GONE from dashboard (per user instruction)
        assert page.locator("#dashboardSection #unlockedSignalsTableBody").count() == 0, "Live signals table must NOT be embedded in dashboard"
        print("Confirmed: Embedded signals table is GONE from dashboard (signals belong to /signals)", flush=True)

        # Wait for subscription load and unlocked content
        page.wait_for_selector("#dashTotalBalance", state="visible", timeout=10000)

        # Check KPI cards
        kpi_balance = page.locator("#dashTotalBalance")
        assert kpi_balance.is_visible()
        kpi_signals = page.locator("#dashActiveSignalsCount")
        assert kpi_signals.is_visible()
        kpi_sub = page.locator("#dashSubPlanName")
        assert kpi_sub.is_visible()

        # Check Hub navigation cards linking to dedicated pages
        assert page.locator("#dashboardSection a[href='/signals']").count() >= 1, "Must link to /signals"
        assert page.locator("#dashboardSection a[href='/performance']").count() >= 1, "Must link to /performance"
        assert page.locator("#dashboardSection a[href='/settings']").count() >= 1, "Must link to /settings"
        print("PASS: Dashboard is a pure modular executive hub with zero settings or signal table clutter!", flush=True)

        print("\n--- [TEST 3] Dashboard View for Unsubscribed User ---", flush=True)
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_unsub}')")
        page.reload()
        page.wait_for_selector("#dashboardLockScreen", state="visible", timeout=10000)

        lock_screen = page.locator("#dashboardLockScreen")
        assert lock_screen.is_visible()

        # Verify unlocked content is hidden
        unlocked_disp = page.evaluate("document.getElementById('dashboardUnlockedContent').style.display")
        assert unlocked_disp == "none", "Unlocked content must be hidden for unsubscribed user"

        # Verify no 4-step tutorial or settings instructions on lock screen
        lock_text = lock_screen.inner_text()
        assert "API Key" not in lock_text
        assert "Secret" not in lock_text
        print("PASS: Unsubscribed user sees a clean lock screen with zero settings clutter!", flush=True)

        print("\n--- [TEST 4] Dedicated /signals Page for Unsubscribed User (Gated Access) ---", flush=True)
        page.goto("http://localhost/signals")
        page.wait_for_selector("#signalsLockOverlay", state="visible", timeout=10000)
        overlay = page.locator("#signalsLockOverlay")
        assert overlay.is_visible(), "Signals lock overlay must be visible for unsubscribed user"
        print("PASS: Unsubscribed user cannot view live open signals on /signals page!", flush=True)

        print("\n--- [TEST 5] Dedicated /signals Page for Subscribed User (Full Access) ---", flush=True)
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_withbot}')")
        page.reload()
        page.wait_for_timeout(2500)
        overlay_disp = page.evaluate("document.getElementById('signalsLockOverlay').style.display")
        assert overlay_disp == "none", "Signals lock overlay must be hidden for subscribed user"
        open_signals_count = page.locator("#liveSignalsTbody tr").count()
        print(f"Subscribed user sees {open_signals_count} live signals on /signals page", flush=True)
        assert open_signals_count > 0, "Subscribed user should see live open signals"
        print("PASS: Subscribed user has full live stream access on dedicated /signals page!", flush=True)

        browser.close()
        print("\n==========================================", flush=True)
        print(" ALL 5 PLAYWRIGHT SUITE TESTS PASSED 100%! ", flush=True)
        print("==========================================", flush=True)

if __name__ == "__main__":
    run_tests()
