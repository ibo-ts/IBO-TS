import os
import glob
import http.server
import threading
import pytest
from playwright.sync_api import sync_playwright

REPO_ROOT = os.path.abspath(".")
STATIC_DIR = os.path.join(REPO_ROOT, "backend", "static")
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 8998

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
        browser = p.chromium.launch(executable_path=CHROME_PATH, headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        yield context
        browser.close()

def test_performance_page_structure(http_server, browser_context):
    page = browser_context.new_page()
    page.goto(f"{http_server}/performance.html")

    # 1. Check all 8 Chart.js canvas elements exist
    chart_ids = [
        "chartEquity", "chartBarPnL", "chartWinLoss", "chartDrawdown",
        "chartExchanges", "chartRadar", "chartMargin", "chartDuration"
    ]
    for cid in chart_ids:
        locator = page.locator(f"#{cid}")
        assert locator.count() == 1, f"Missing canvas chart: #{cid}"

    # 2. Wait for dailyTableBody to populate
    page.wait_for_selector("#dailyTableBody tr")
    rows = page.locator("#dailyTableBody tr")
    assert rows.count() == 10, f"Expected 10 rows on page 1, got {rows.count()}"

    # 3. Check first row label is "امروز"
    first_day = page.locator("#dailyTableBody tr:first-child td:first-child").inner_text()
    assert "امروز" in first_day

    # 4. Check pagination controls exist
    next_btn = page.locator("#btnNextPage")
    prev_btn = page.locator("#btnPrevPage")
    assert next_btn.count() == 1
    assert prev_btn.count() == 1

    # Click Next button to go to Page 2
    next_btn.click()
    page.wait_for_timeout(300)
    pag_start = page.locator("#pagStart").inner_text()
    assert pag_start == "11"
    rows_p2 = page.locator("#dailyTableBody tr")
    assert rows_p2.count() == 10, "Page 2 should also display 10 rows"

    page.close()

def test_index_cleaned_and_optimized(http_server, browser_context):
    page = browser_context.new_page()
    page.goto(f"{http_server}/index.html")

    # 1. Ensure no video splash exists
    video_splash = page.locator("#splashVideo")
    assert video_splash.count() == 0, "Video splash should be completely removed"

    # 2. Ensure pricing section is removed from index
    pricing_sec = page.locator("section#pricing")
    assert pricing_sec.count() == 0, "Pricing section should not be in index.html"

    # 3. Ensure ticket/contact form section is removed from index
    contact_sec = page.locator("section#contact")
    assert contact_sec.count() == 0, "Contact form section should not be in index.html"

    page.close()

def test_support_page_has_ticket_form(http_server, browser_context):
    page = browser_context.new_page()
    page.goto(f"{http_server}/support.html")

    # Check ticket form exists and has inputs
    ticket_form = page.locator("#ticketForm")
    assert ticket_form.count() == 1, "Support page must have #ticketForm"

    subject_input = page.locator("#ticketSubject")
    category_select = page.locator("#ticketCategory")
    msg_textarea = page.locator("#ticketMessage")
    submit_btn = page.locator("#ticketSubmitBtn")

    assert subject_input.count() == 1
    assert category_select.count() == 1
    assert msg_textarea.count() == 1
    assert submit_btn.count() == 1

    page.close()

def test_pricing_page_has_plans(http_server, browser_context):
    page = browser_context.new_page()
    page.goto(f"{http_server}/pricing.html")

    # Wait for plans to render
    page.wait_for_selector(".plan-card")
    plan_cards = page.locator(".plan-card")
    assert plan_cards.count() >= 3, "Pricing page must display subscription plans"

    page.close()

def test_no_persian_digits_in_html_files():
    persian_digit_chars = set("۰۱۲۳۴۵۶۷۸۹")
    for fpath in glob.glob(f"{STATIC_DIR}/*.html"):
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        found = [c for c in content if c in persian_digit_chars]
        assert len(found) == 0, f"Found Persian digits in {os.path.basename(fpath)}: {found[:5]}"
