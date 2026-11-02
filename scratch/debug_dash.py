import sys
sys.path.insert(0, "backend")
from dotenv import load_dotenv
load_dotenv("backend/.env")
from core.auth_utils import create_access_token
from playwright.sync_api import sync_playwright

token_withbot = create_access_token(103, "sub_withbot@example.com")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe", headless=True)
    page = browser.new_page()
    page.on("console", lambda msg: print(f"CONSOLE [{msg.type}]: {msg.text}"))
    page.on("pageerror", lambda err: print(f"PAGEERROR: {err}"))
    page.goto("http://localhost/#dashboard")
    page.evaluate(f"localStorage.setItem('ibots_token', '{token_withbot}')")
    page.reload()
    page.wait_for_timeout(3000)
    
    lock_disp = page.evaluate("document.getElementById('dashboardLockScreen') ? document.getElementById('dashboardLockScreen').style.display : null")
    unlocked_disp = page.evaluate("document.getElementById('dashboardUnlockedContent') ? document.getElementById('dashboardUnlockedContent').style.display : null")
    sub_state = page.evaluate("typeof state !== 'undefined' ? JSON.stringify(state.subscription) : 'no state'")
    print("Lock display:", lock_disp)
    print("Unlocked display:", unlocked_disp)
    print("State subscription:", sub_state)
    browser.close()

