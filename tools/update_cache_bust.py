import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "backend" / "static"
PAGES_DIR = ROOT / "pages"
ROUTES_FILE = ROOT / "backend" / "api" / "routes" / "signals_routes.py"

OLD_PATTERNS = [
    r'template\.js\?v=[a-zA-Z0-9_\-]+',
    r'template\.css\?v=[a-zA-Z0-9_\-]+',
    r'purchase\.js\?v=[a-zA-Z0-9_\-]+',
    r'app\.js\?v=[a-zA-Z0-9_\-]+',
]

NEW_V = "20261109_rev6"

def update_file(p: Path):
    if not p.exists():
        return
    text = p.read_text(encoding="utf-8")
    orig = text
    text = re.sub(r'template\.js\?v=[a-zA-Z0-9_\-]+', f'template.js?v={NEW_V}', text)
    text = re.sub(r'template\.css\?v=[a-zA-Z0-9_\-]+', f'template.css?v={NEW_V}', text)
    text = re.sub(r'purchase\.js\?v=[a-zA-Z0-9_\-]+', f'purchase.js?v={NEW_V}', text)
    text = re.sub(r'app\.js\?v=[a-zA-Z0-9_\-]+', f'app.js?v={NEW_V}', text)
    if text != orig:
        p.write_text(text, encoding="utf-8")
        print(f"Updated cache-bust in: {p.relative_to(ROOT)}")

for html_file in STATIC_DIR.glob("*.html"):
    update_file(html_file)

if PAGES_DIR.exists():
    for html_file in PAGES_DIR.glob("*.html"):
        update_file(html_file)

update_file(ROUTES_FILE)
print("Finished cache-bust updates!")

