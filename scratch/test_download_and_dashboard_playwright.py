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

        print("\n--- [TEST 1] Navigation to Download Page from Homepage & Direct Download Link ---", flush=True)
        # 1. Test via Port 80 (Nginx reverse proxy)
        page.goto("http://localhost/")
        page.wait_for_timeout(1000)

        # Click dock download button or footer link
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
        assert "دانلود اپلیکیشن" in title, f"Expected download in page title, got {title}"

        # Check APK download button
        apk_btn = page.locator("a[href='/download/ibo-ts-trader.apk']")
        assert apk_btn.is_visible(), "Direct APK download button should be visible"
        btn_text = apk_btn.inner_text()
        print(f"APK Button text: {btn_text}", flush=True)
        assert "(" not in btn_text and ")" not in btn_text, "No parentheses in button text"

        # 2. Test direct download response
        response = page.request.get("http://localhost/download/ibo-ts-trader.apk")
        print(f"APK download HTTP status: {response.status}", flush=True)
        assert response.status == 200, f"Expected 200, got {response.status}"
        content_type = response.headers.get("content-type", "")
        print(f"APK Content-Type: {content_type}", flush=True)
        assert "application/vnd.android.package-archive" in content_type
        body_bytes = response.body()
        print(f"APK file size: {len(body_bytes)} bytes", flush=True)
        assert len(body_bytes) > 200000, "APK size should be > 200KB"
        print("PASS: Download page & APK download work seamlessly without any redirect to 3001!", flush=True)

        print("\n--- [TEST 2] Dashboard View Cleanliness for Active Subscriber ---", flush=True)
        page.goto("http://localhost/#dashboard")
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_withbot}')")
        page.reload()
        page.wait_for_selector("#dashboardSection", state="visible", timeout=10000)

        dash = page.locator("#dashboardSection")
        assert dash.is_visible(), "Dashboard section should be visible"

        # Check that settings clutter is GONE
        tg_card = page.locator("#dashboardSection #telegramCard")
        assert tg_card.count() == 0, "telegramCard must NOT exist inside dashboardSection"
        print("Confirmed: #telegramCard is NOT inside dashboard", flush=True)

        slider = page.locator("#dashboardSection #capitalPctSlider")
        assert slider.count() == 0, "capitalPctSlider must NOT exist inside dashboardSection"
        print("Confirmed: Trading Settings Slider is NOT inside dashboard", flush=True)

        # Wait for subscription load and unlocked content
        page.wait_for_selector("#dashTotalBalance", state="visible", timeout=10000)

        # Check that clean trading overview KPI cards exist
        kpi_balance = page.locator("#dashTotalBalance")
        assert kpi_balance.is_visible(), "Dashboard balance card should be visible"
        kpi_signals = page.locator("#dashActiveSignalsCount")
        assert kpi_signals.is_visible(), "Dashboard active signals count card should be visible"

        # Check that settings button is present and links to dedicated /settings page
        settings_link = page.locator("#dashboardSection a[href='/settings']").first
        assert settings_link.is_visible(), "Link to /settings must be present in dashboard header"
        print("PASS: Dashboard is a pure trading workspace with zero settings clutter!", flush=True)

        print("\n--- [TEST 3] Dashboard View for Unsubscribed User ---", flush=True)
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_unsub}')")
        page.reload()
        page.wait_for_selector("#dashboardLockScreen", state="visible", timeout=10000)

        lock_screen = page.locator("#dashboardLockScreen")
        assert lock_screen.is_visible(), "Lock screen should be visible for unsubscribed user"

        # Verify no 4-step tutorial with settings clutter on lock screen
        lock_text = lock_screen.inner_text()
        assert "API Key" not in lock_text, "Lock screen should not contain API Key instructions"
        assert "Secret" not in lock_text, "Lock screen should not contain Secret Key instructions"
        print("PASS: Unsubscribed user sees a clean lock screen without settings instructions!", flush=True)

        browser.close()
        print("\n==========================================", flush=True)
        print(" ALL VERIFICATION TESTS PASSED SUCCESSFULLY! ", flush=True)
        print("==========================================", flush=True)

if __name__ == "__main__":
    run_tests()
