import urllib.request
import ssl
import re

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
        return r.read()

def main():
    print("=== Scraping https://ibo-ts.com/ ===")
    html = fetch("https://ibo-ts.com/").decode("utf-8")
    print(f"HTML size: {len(html)} bytes")
    
    scripts = re.findall(r'<script[^>]*src=[\'"]([^\'"]+)[\'"]', html)
    print("Script tags on live site:")
    for s in scripts:
        print("  -", s)
        
    css_files = re.findall(r'<link[^>]*href=[\'"]([^\'"]+\.css[^\'"]*)[\'"]', html)
    print("CSS files on live site:")
    for c in css_files:
        print("  -", c)
        
    # Check live template.js
    tpl_url = "https://ibo-ts.com/static/js/template.js"
    try:
        tpl_js = fetch(tpl_url).decode("utf-8")
        print(f"\nLive template.js size: {len(tpl_js)} bytes")
        if "closeBtn" in tpl_js:
            lines = [l for l in tpl_js.split("\n") if "closeBtn" in l]
            print("Lines with closeBtn in live template.js:")
            for l in lines:
                print("   ", l.strip())
        if "buildHeader" in tpl_js:
            print("buildHeader exists in live template.js: YES")
        else:
            print("buildHeader exists in live template.js: NO")
    except Exception as e:
        print("Error fetching live template.js:", e)

    # Check live performance API
    perf_url = "https://ibo-ts.com/api/v1/signals/performance?timeframe=all"
    try:
        import json
        p_raw = fetch(perf_url).decode("utf-8")
        p_data = json.loads(p_raw)
        m = p_data.get("metrics", {})
        print("\nLive Performance API on ibo-ts.com:")
        print("  total_trades:", m.get("total_trades"))
        print("  cumulative_pnl_pct:", m.get("cumulative_pnl_pct"))
        print("  open_signals:", m.get("open_signals"))
        print("  win_rate_pct:", m.get("win_rate_pct"))
    except Exception as e:
        print("Error fetching live performance:", e)

if __name__ == "__main__":
    main()

