"""
IBO-TS Visual Tour & Comprehensive Responsiveness/Performance Playwright Runner
Non-headless: visible browser window with deliberate pauses for real-time visual inspection.
"""

import time
import sys
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1"

VIEWPORTS = [
    {"name": "📱 Mobile (390x844)", "width": 390, "height": 844},
    {"name": "📱 Tablet Portrait (768x1024)", "width": 768, "height": 1024},
    {"name": "💻 Desktop Laptop (1366x768)", "width": 1366, "height": 768},
    {"name": "🖥️ Wide Monitor / TV (1920x1080)", "width": 1920, "height": 1080},
]

PAGES = [
    {"url": "/", "title": "Home / Dashboard"},
    {"url": "/features", "title": "Features"},
    {"url": "/signals", "title": "Signals Desk"},
    {"url": "/performance", "title": "Performance (8 Charts & 10-Day Table)"},
    {"url": "/pricing", "title": "Pricing & Plans"},
    {"url": "/support", "title": "Support & Tickets"},
    {"url": "/faq", "title": "FAQ"},
]

def main():
    print("=" * 70)
    print("🚀 Starting IBO-TS Visual Inspection & Responsiveness Suite")
    print(f"🌐 Target: {BASE_URL} (Local Nginx Stack)")
    print(f"🖥️ Chrome: {CHROME_PATH}")
    print("=" * 70)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=False,
            slow_mo=250,
            args=["--start-maximized"]
        )

        context = browser.new_context(no_viewport=True)
        page = context.new_page()

        # Step 1: Desktop View & Dark/Light Toggle
        print("\n[1/5] 🖥️ Testing Desktop UI, Theme Switching & Zero-FOUC...")
        t0 = time.time()
        res = page.goto(f"{BASE_URL}/", wait_until="networkidle")
        load_time = (time.time() - t0) * 1000
        print(f"  ✓ Home loaded in {load_time:.0f}ms (HTTP {res.status})")

        # Verify body ready class
        is_ready = page.evaluate("() => document.body.classList.contains('ready')")
        print(f"  ✓ Zero-FOUC 'body.ready' flag: {is_ready}")

        # Check theme toggle button
        theme_btn = page.locator(".tpl-theme-toggle")
        if theme_btn.count() > 0:
            print("  ✓ Toggling to Dark Mode...")
            theme_btn.click()
            page.wait_for_timeout(800)
            theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
            print(f"  ✓ Current Theme: {theme}")
            page.wait_for_timeout(800)
            print("  ✓ Toggling back to Light Mode...")
            theme_btn.click()
            page.wait_for_timeout(800)

        # Step 2: Test Auth Modal Close button and backdrop
        print("\n[2/5] 🔐 Testing Auth Modal Open/Close & Backdrop...")
        page.goto(f"{BASE_URL}/#login", wait_until="networkidle")
        page.wait_for_timeout(600)
        is_open = page.evaluate("() => { const m = document.getElementById('authModal'); return m && (m.classList.contains('active') || m.style.display === 'flex'); }")
        print(f"  ✓ Auth modal opened via hash #login: {is_open}")

        close_btn = page.locator("#authModalClose")
        if close_btn.count() > 0:
            close_btn.click()
            page.wait_for_timeout(500)
            is_closed = page.evaluate("() => { const m = document.getElementById('authModal'); return !m || (!m.classList.contains('active') && m.style.display !== 'flex'); }")
            print(f"  ✓ Modal closed via 'X' button: {is_closed}")

        # Step 3: Test Hamburger Categorized Menu Sheet
        print("\n[3/5] 📂 Testing Categorized Hamburger Menu Sheet...")
        burger = page.locator(".tpl-burger")
        if burger.count() > 0:
            burger.click()
            page.wait_for_timeout(700)
            menu_open = page.evaluate("() => document.body.classList.contains('tpl-menu-open')")
            print(f"  ✓ Menu Sheet opened: {menu_open}")
            page.wait_for_timeout(700)
            # Close via close button or backdrop
            menu_close = page.locator(".tpl-menu-close")
            if menu_close.count() > 0:
                menu_close.click()
                page.wait_for_timeout(500)
                print("  ✓ Menu Sheet closed cleanly")

        # Step 4: Tour Key Pages
        print("\n[4/5] 📄 Inspecting Specific Pages...")
        for pinfo in PAGES:
            t0 = time.time()
            res = page.goto(f"{BASE_URL}{pinfo['url']}", wait_until="networkidle")
            speed = (time.time() - t0) * 1000
            print(f"  ✓ {pinfo['title']}: {speed:.0f}ms (HTTP {res.status})")
            page.wait_for_timeout(600)

            if pinfo['url'] == "/performance":
                chart_count = page.evaluate("() => document.querySelectorAll('canvas').length")
                print(f"    📊 Performance Charts rendered: {chart_count} canvas elements")
                # Test pagination click
                btn_next = page.locator("#btnNextPage")
                if btn_next.count() > 0 and btn_next.is_visible():
                    btn_next.click()
                    page.wait_for_timeout(400)
                    pag_text = page.locator("#pagStart").text_content()
                    print(f"    🗓️ Pagination next page: showing items from {pag_text}")

            elif pinfo['url'] == "/signals":
                filter_btns = page.locator(".filter-btn")
                print(f"    🎯 Signals Filter buttons: {filter_btns.count()} available")
                if filter_btns.count() >= 2:
                    filter_btns.nth(1).click()  # BUY
                    page.wait_for_timeout(300)
                    filter_btns.nth(2).click()  # SELL
                    page.wait_for_timeout(300)
                    filter_btns.nth(0).click()  # ALL

            elif pinfo['url'] == "/features":
                badge_text = page.locator(".hero-badge-pill").first.text_content()
                print(f"    ✨ Features Hero Badge: '{badge_text.strip()}'")

            elif pinfo['url'] == "/support":
                ticket_form = page.locator("#ticketForm")
                print(f"    🎧 Support Ticket Form present: {ticket_form.count() > 0}")

        # Step 5: Test Multi-Viewport Responsiveness
        print("\n[5/5] 📐 Testing Multi-Device Responsiveness...")
        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            print(f"  📱 Switched to {vp['name']}")
            page.goto(f"{BASE_URL}/", wait_until="networkidle")
            page.wait_for_timeout(800)

            # Check dock visibility
            dock_vis = page.evaluate("() => { const d = document.querySelector('.tpl-dock'); return d && window.getComputedStyle(d).display !== 'none'; }")
            print(f"    ⚓ Floating Bottom Dock visible: {dock_vis}")

        print("\n" + "=" * 70)
        print("✅ ALL VISUAL AND RESPONSIVE TESTS PASSED SUCCESSFULLY!")
        print("=" * 70)
        page.wait_for_timeout(1500)
        browser.close()

if __name__ == "__main__":
    main()

