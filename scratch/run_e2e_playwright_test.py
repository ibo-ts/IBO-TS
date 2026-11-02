# -*- coding: utf-8 -*-
import os
import sys
import time
import sqlite3
from datetime import datetime, timedelta

from dotenv import load_dotenv
load_dotenv("backend/.env")

sys.path.insert(0, "backend")
from core.auth_utils import create_access_token

def run_tests():
    print("Starting Playwright...", flush=True)
    
    token_unsub = create_access_token(101, "unsub@example.com")
    token_nobot = create_access_token(102, "sub_nobot@example.com")
    token_withbot = create_access_token(103, "sub_withbot@example.com")
    
    from playwright.sync_api import sync_playwright
    
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe", headless=True)
        page = browser.new_page()
        
        print("\n--- [TEST 1] Signals Page Gating for Unsubscribed User ---", flush=True)
        page.goto("http://localhost:3001/signals")
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_unsub}')")
        page.reload()
        page.wait_for_timeout(2000)
        
        # Overlay check
        overlay = page.locator("#signalsLockOverlay")
        print("Overlay count:", overlay.count(), flush=True)
        assert overlay.is_visible(), "Signals lock overlay should be visible for unsubscribed user"
        overlay_text = overlay.inner_text()
        print("Overlay text snippet:", overlay_text[:100].replace('\n', ' '), flush=True)
        assert "اشتراک" in overlay_text, "Overlay must explain subscription requirement"
        btn_pricing = page.locator("#signalsLockOverlay a[href='/pricing']")
        assert btn_pricing.is_visible(), "Lock button linking to /pricing should be visible"
        print("PASS: Unsubscribed user on /signals sees locked overlay with /pricing CTA", flush=True)
        
        print("\n--- [TEST 2] Settings Page for Unsubscribed User ---", flush=True)
        page.goto("http://localhost:3001/settings")
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_unsub}')")
        page.reload()
        page.wait_for_timeout(2000)
        
        sub_status = page.locator("#subStatus").inner_text()
        print("Subscription status text:", sub_status, flush=True)
        assert "غیرفعال" in sub_status, "Expected subStatus to be غیرفعال"
        
        banner = page.locator("#subNoticeBanner")
        assert banner.is_visible(), "Notice banner should be visible for unsubscribed user"
        banner_class = banner.get_attribute("class")
        assert "alert-no-sub" in banner_class, f"Expected alert-no-sub in class, got {banner_class}"
        
        # Click test button -> modal should pop up
        page.locator("#testBtn").click()
        page.wait_for_timeout(500)
        modal = page.locator("#botAddonModal")
        assert "show" in modal.get_attribute("class"), "Modal should have 'show' class after test click"
        modal_title = page.locator("#modalTitle").inner_text()
        print("Modal title on test click:", modal_title, flush=True)
        assert "اشتراک فعال" in modal_title, "Modal title must indicate subscription required"
        
        # Close modal
        page.locator("#botAddonModal button:has-text('متوجه شدم')").click()
        page.wait_for_timeout(300)
        assert "show" not in modal.get_attribute("class"), "Modal should be closed after clicking متوجه شدم"
        print("PASS: Unsubscribed user on /settings sees alert banner and modal on test connection click", flush=True)
        
        print("\n--- [TEST 3] Settings Page for Subscribed User WITHOUT Bot Addon ---", flush=True)
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_nobot}')")
        page.reload()
        page.wait_for_timeout(2000)
        
        sub_status = page.locator("#subStatus").inner_text()
        print("Subscription status:", sub_status, flush=True)
        assert "فعال" in sub_status, "Expected subStatus to be فعال"
        
        sub_bot = page.locator("#subBot").inner_text()
        print("Bot addon status:", sub_bot, flush=True)
        assert "افزونه ربات" in sub_bot, "Expected subBot to show requirement for bot addon"
        
        banner = page.locator("#subNoticeBanner")
        assert banner.is_visible(), "Notice banner must be visible when bot addon is missing"
        banner_class = banner.get_attribute("class")
        assert "alert-bot-needed" in banner_class, f"Expected alert-bot-needed in banner class, got {banner_class}"
        banner_text = banner.inner_text()
        print("Banner text snippet:", banner_text[:120].replace('\n', ' '), flush=True)
        assert "۱۵ تتر" in banner_text, "Banner must mention 15 USDT addon fee"
        assert "هزینه اشتراک پرداخت شده است" in banner_text or "چون هزینه اشتراک پرداخت شده است" in banner_text
        
        # Click test connection -> modal triggers
        page.locator("#testBtn").click()
        page.wait_for_timeout(500)
        assert "show" in modal.get_attribute("class"), "Modal should open on test connection click"
        modal_desc = page.locator("#modalDesc").inner_text()
        print("Modal desc snippet:", modal_desc[:120].replace('\n', ' '), flush=True)
        assert "۱۵ تتر" in modal_desc, "Modal must mention 15 USDT addon fee"
        page.locator("#botAddonModal button:has-text('متوجه شدم')").click()
        page.wait_for_timeout(300)
        
        # Click test and save -> modal triggers
        page.locator("#testSaveBtn").click()
        page.wait_for_timeout(500)
        assert "show" in modal.get_attribute("class"), "Modal should open on test and save click"
        page.locator("#botAddonModal button:has-text('متوجه شدم')").click()
        page.wait_for_timeout(300)
        
        # Click start bot -> modal triggers
        page.locator("#startBotBtn").click()
        page.wait_for_timeout(500)
        assert "show" in modal.get_attribute("class"), "Modal should open on start bot click"
        page.locator("#botAddonModal button:has-text('متوجه شدم')").click()
        page.wait_for_timeout(300)
        print("PASS: Subscribed user without bot addon is gated from exchange keys & bot start with informative modal", flush=True)
        
        print("\n--- [TEST 4] Settings Page for Subscribed User WITH Bot Addon ---", flush=True)
        page.evaluate(f"localStorage.setItem('ibots_token', '{token_withbot}')")
        page.reload()
        page.wait_for_timeout(2000)
        
        sub_status = page.locator("#subStatus").inner_text()
        print("Subscription status:", sub_status, flush=True)
        assert "فعال" in sub_status
        
        sub_bot = page.locator("#subBot").inner_text()
        print("Bot addon status:", sub_bot, flush=True)
        assert sub_bot.strip() == "فعال", f"Expected subBot to be فعال, got {sub_bot}"
        
        banner = page.locator("#subNoticeBanner")
        assert not banner.is_visible(), "Notice banner should be hidden when bot addon is active"
        print("PASS: Subscribed user with bot addon sees active status and no alert banner", flush=True)
        
        browser.close()
        print("\n==========================================", flush=True)
        print(" ALL PLAYWRIGHT END-TO-END TESTS PASSED!", flush=True)
        print("==========================================", flush=True)

if __name__ == "__main__":
    run_tests()
