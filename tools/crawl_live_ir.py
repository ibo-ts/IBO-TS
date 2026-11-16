import urllib.request
import re

pages = [
    '',
    'dashboard',
    'performance',
    'signals',
    'pricing',
    'settings',
    'profile',
    'about',
    'faq',
    'download',
    'support',
    'terms',
    'privacy',
    'offline',
    '404'
]

print("=== AUDITING LIVE NGINX SERVED PAGES FOR IBO-TS.IR ===")
total_fa_pages = 0
for p in pages:
    url = f"http://127.0.0.1/{p}"
    req = urllib.request.Request(url, headers={"Host": "ibo-ts.ir"})
    try:
        with urllib.request.urlopen(req) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
            c_no_code = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
            fa_count = len(re.findall(r'[\u0600-\u06FF]', c_no_code))
            title = re.search(r'<title>(.*?)</title>', html)
            t_text = title.group(1).strip() if title else 'NONE'
            page_name = p if p else "index"
            dir_attr = "dir=\"rtl\"" in html or "dir='rtl'" in html
            print(f"[LIVE .IR] {page_name}: fa_chars={fa_count}, RTL={dir_attr}. Title: {t_text[:45]}...")
            total_fa_pages += 1
    except Exception as e:
        print(f"[ERROR] {p}: {e}")

print(f"\nAUDITED {total_fa_pages} PAGES SUCCESSFULLY ON IBO-TS.IR")
