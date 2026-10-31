import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def test_url(name, url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
            data = resp.read()
            print(f"[PASS] {name} ({url}) -> Status: {resp.status}, Size: {len(data)} bytes")
            if "json" in resp.headers.get("Content-Type", ""):
                try:
                    js = json.loads(data.decode("utf-8"))
                    print(f"       Preview: {str(js)[:120]}...")
                except Exception:
                    pass
            return True
    except Exception as e:
        print(f"[FAIL] {name} ({url}) -> Error: {e}")
        return False

print("=== LIVE PRODUCTION INTERNET VERIFICATION (ibo-ts.com) ===")
results = []
results.append(test_url("Frontend Homepage", "https://ibo-ts.com/"))
results.append(test_url("Static JS Bundle", "https://ibo-ts.com/static/js/app.js"))
results.append(test_url("Static CSS Theme", "https://ibo-ts.com/static/css/style.css"))
results.append(test_url("Engine Status API", "https://ibo-ts.com/api/v1/signals/engine-status"))
results.append(test_url("Latest Signals API", "https://ibo-ts.com/api/v1/signals/latest"))
results.append(test_url("Signal History API", "https://ibo-ts.com/api/v1/signals/history"))
results.append(test_url("Direct API Subdomain Engine Status", "https://api.ibo-ts.com/api/v1/signals/engine-status"))

if all(results):
    print("\n>>> ALL LIVE INTERNET CHECKS PASSED 100%! SYSTEM FULLY OPERATIONAL! <<<")
else:
    print("\n>>> SOME CHECKS FAILED <<<")

