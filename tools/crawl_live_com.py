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

print("=== AUDITING LIVE NGINX SERVED PAGES FOR IBO-TS.COM ===")
total_leaks = 0
for p in pages:
    url = f"http://127.0.0.1/{p}"
    req = urllib.request.Request(url, headers={"Host": "ibo-ts.com"})
    try:
        with urllib.request.urlopen(req) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
            c_no_code = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
            fa_count = len(re.findall(r'[\u0600-\u06FF]', c_no_code))
            title = re.search(r'<title>(.*?)</title>', html)
            t_text = title.group(1).strip() if title else 'NONE'
            page_name = p if p else "index"
            if fa_count > 0:
                print(f"[FAIL] {page_name}: {fa_count} Persian chars! Title: {t_text}")
                total_leaks += 1
            else:
                print(f"[PASS] {page_name}: 100% PURE ENGLISH (0 Persian chars). Title: {t_text[:45]}...")
    except Exception as e:
        print(f"[ERROR] {p}: {e}")

print(f"\nTOTAL FAILED PAGES: {total_leaks}/{len(pages)}")
