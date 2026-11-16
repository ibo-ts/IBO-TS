import glob
import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

LAST_3_PHRASES = {
    "سرور در حال دریاافت آخرین وظیفه از. .. لطفن صبر کنید. ..": "Server fetching latest background tasks... Please wait...",
    "سرور در حال دریاافت آخرین وظیفه از... لطفن صبر کنید...": "Server fetching latest background tasks... Please wait...",
    "سرور در حال دریاافت آخرین وظیفه از. ..": "Server fetching latest background tasks...",
    "لطفن صبر کنید. ..": "Please wait...",
    "در حال تجزیه و تحلیل. ..": "Analyzing in progress...",
    "در حال تجزیه و تحلیل...": "Analyzing in progress...",
    "در حال تجزیه و تحلیل": "Analyzing in progress",
}

en_dirs = [repo_root / "backend" / "static" / "en", repo_root / "pages" / "en"]

for d in en_dirs:
    for p in d.rglob("*.html"):
        c = p.read_text(encoding="utf-8", errors="ignore")
        orig = c
        for fa, en in LAST_3_PHRASES.items():
            c = c.replace(fa, en)
        if c != orig:
            p.write_text(c, encoding="utf-8")
            print(f"Purged residual phrases in {p.name}")

