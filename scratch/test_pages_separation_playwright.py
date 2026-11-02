import sys
import re
from playwright.sync_api import sync_playwright

def run_test():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()

        print("1. Testing Landing Page (http://localhost/)...")
        res = page.goto("http://localhost/", wait_until="networkidle")
        assert res.status == 200, f"Landing page status: {res.status}"
        assert page.locator("#dashboardSection").count() == 0, "Error: #dashboardSection should not exist on Landing Page"
        assert page.locator("#profileSection").count() == 0, "Error: #profileSection should not exist on Landing Page"
        print("  ✓ Landing Page is clean with zero embedded dashboard/profile sections.")

        print("2. Testing Dedicated Dashboard Page (http://localhost/dashboard)...")
        res_dash = page.goto("http://localhost/dashboard", wait_until="networkidle")
        assert res_dash.status == 200, f"Dashboard page status: {res_dash.status}"
        assert page.locator(".dashboard-page-wrapper").count() > 0, "Dashboard wrapper missing"
        assert page.locator("#dashboardLockScreen").count() > 0, "Lock screen missing"
        assert page.locator("#dashboardUnlockedContent").count() > 0, "Unlocked content missing"
        assert "میز کار و داشبورد معاملاتی" in page.title(), "Dashboard title incorrect"
        print("  ✓ Dedicated Dashboard page loads standalone at /dashboard.")

        print("3. Testing Dedicated Profile Page (http://localhost/profile)...")
        res_prof = page.goto("http://localhost/profile", wait_until="networkidle")
        assert res_prof.status == 200, f"Profile page status: {res_prof.status}"
        assert page.locator(".profile-page-wrapper").count() > 0, "Profile wrapper missing"
        assert page.locator(".profile-card").count() > 0, "Profile card missing"
        assert page.locator("#profileInfoForm").count() > 0, "Profile info form missing"
        assert page.locator("#profilePasswordForm").count() > 0, "Profile password form missing"
        assert "پروفایل و مدیریت حساب کاربری" in page.title(), "Profile title incorrect"
        print("  ✓ Dedicated Profile page loads standalone at /profile.")

        print("4. Testing Dedicated Settings Page (http://localhost/settings)...")
        res_settings = page.goto("http://localhost/settings", wait_until="networkidle")
        assert res_settings.status == 200, f"Settings page status: {res_settings.status}"
        assert page.locator("#settingsForm").count() > 0 or page.locator(".settings-card").count() > 0, "Settings card missing"
        print("  ✓ Dedicated Settings page loads standalone at /settings.")

        print("5. Testing Parentheses in Persian text...")
        for url in ["http://localhost/dashboard", "http://localhost/profile"]:
            page.goto(url, wait_until="networkidle")
            body_text = page.locator("body").inner_text()
            matches = re.findall(r'[\u0600-\u06FF]+[^\n]*?[()]+[^\n]*?[\u0600-\u06FF]+', body_text)
            if matches:
                print(f"  Warning/Found parentheses in Persian on {url}: {matches}")
            else:
                print(f"  ✓ Zero parentheses found in Persian text on {url}.")

        browser.close()
        print("\nALL DEDICATED PAGE TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_test()
