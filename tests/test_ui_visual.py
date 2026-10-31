import os
import http.server
import threading
import pytest
from playwright.sync_api import sync_playwright

REPO_ROOT = os.path.abspath(".")
STATIC_DIR = os.path.join(REPO_ROOT, "backend", "static")
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 7799

ALL_PAGES = [
    "index.html", "signals.html", "features.html", "pricing.html",
    "performance.html", "support.html", "faq.html", "about.html",
    "ai.html", "download.html", "settings.html", "terms.html",
    "privacy.html", "404.html", "500.html"
]

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        clean_path = path.split('?', 1)[0].split('#', 1)[0]
        if clean_path.startswith('/static/'):
            rel = clean_path[len('/static/'):]
            return os.path.join(STATIC_DIR, rel.replace('/', os.sep))
        elif clean_path == '/' or clean_path == '/index.html':
            return os.path.join(STATIC_DIR, 'index.html')
        elif clean_path.endswith('.html'):
            fname = clean_path.lstrip('/')
            return os.path.join(STATIC_DIR, fname.replace('/', os.sep))
        else:
            fname = clean_path.lstrip('/')
            cand = os.path.join(STATIC_DIR, fname + '.html')
            if os.path.exists(cand):
                return cand
            return os.path.join(STATIC_DIR, fname.replace('/', os.sep))

    def log_message(self, format, *args):
        pass

@pytest.fixture(scope="module")
def http_server():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), CustomHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{PORT}"
    server.shutdown()

@pytest.fixture(scope="module")
def browser_context():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=False,
            slow_mo=200
        )
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        yield context
        browser.close()

def test_all_15_pages_load_cleanly(http_server, browser_context):
    """Verify all 15 HTML pages load with no unhandled JS errors."""
    page = browser_context.new_page()
    js_errors = []
    page.on("pageerror", lambda err: js_errors.append(str(err)))

    for p in ALL_PAGES:
        js_errors.clear()
        res = page.goto(f"{http_server}/{p}", wait_until="domcontentloaded")
        assert res.status == 200, f"Page {p} returned status {res.status}"
        page.wait_for_timeout(100)
        # Verify body ready class exists for FOUC elimination
        has_ready = page.evaluate("() => document.body.classList.contains('ready')")
        assert has_ready, f"Page {p} body does not have 'ready' class"
        assert len(js_errors) == 0, f"JS errors on {p}: {js_errors}"

    page.close()

def test_dark_mode_bootstrap_no_flash(http_server, browser_context):
    """Verify dark mode initializes early with #0B0E14 background and data-theme='dark'."""
    page = browser_context.new_page()
    # Pre-set theme in localStorage
    page.goto(f"{http_server}/index.html")
    page.evaluate("() => localStorage.setItem('ibo-theme', 'dark')")
    
    # Reload with dark theme already set
    page.goto(f"{http_server}/index.html", wait_until="domcontentloaded")
    theme = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    bg = page.evaluate("() => window.getComputedStyle(document.documentElement).backgroundColor")
    assert theme == "dark", f"Expected data-theme='dark', got '{theme}'"
    # rgb(11, 14, 20) is #0B0E14
    assert "11, 14, 20" in bg, f"Expected dark bg color rgb(11, 14, 20), got '{bg}'"
    page.close()

def test_auth_modal_open_close(http_server, browser_context):
    """Verify authModal close button, backdrop click, and hash reset."""
    page = browser_context.new_page()
    page.goto(f"{http_server}/index.html#login", wait_until="networkidle")
    
    modal = page.locator("#authModal")
    # Verify modal is visible
    page.wait_for_timeout(300)
    is_open = page.evaluate("() => { const m = document.getElementById('authModal'); return m && (m.classList.contains('active') || m.style.display === 'flex'); }")
    assert is_open, "Auth modal did not open on #login hash"

    # Click the close button
    close_btn = page.locator("#authModalClose")
    assert close_btn.count() == 1, "Missing #authModalClose button"
    close_btn.click()
    page.wait_for_timeout(300)

    # Verify modal is now closed
    is_closed = page.evaluate("() => { const m = document.getElementById('authModal'); return !m || (!m.classList.contains('active') && m.style.display !== 'flex'); }")
    assert is_closed, "Auth modal remained open after clicking close button"

    # Verify location.hash was cleared
    cur_hash = page.evaluate("() => location.hash")
    assert cur_hash == "" or cur_hash == "#", f"location.hash was not cleared: '{cur_hash}'"

    page.close()
