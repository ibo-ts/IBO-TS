import urllib.request
import ssl
import json
import time

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

domains = ["ibo-ts.com", "ibo-ts.ir"]
endpoints = [
    ("/", "HTML Landing Page"),
    ("/health", "Backend Health Probe"),
    ("/api/v1/signals/live", "Live Signals JSON"),
    ("/api/v1/signals/performance?timeframe=all", "Performance All-Time Analytics"),
    ("/api/v1/signals/performance?timeframe=24h", "Performance 24h Analytics"),
    ("/api/v1/subscriptions/plans", "Subscription Plans Pricing"),
    ("/api/v1/signals/engine-status", "Engine Status & Phase"),
    ("/dist/assets/main-Cr--TFI3.css", "Vite Production CSS Bundle"),
    ("/dist/assets/main-7s4yGGv4.js", "Vite Production JS Bundle"),
]

report = {}

for dom in domains:
    report[dom] = []
    print(f"\n=======================================================")
    print(f"  RUNNING HEALTH VERIFICATION: https://{dom}")
    print(f"=======================================================")
    for path, desc in endpoints:
        url = f"https://{dom}{path}"
        t0 = time.time()
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) IBO-TS-HealthProbe/2.4"}
            )
            res = urllib.request.urlopen(req, context=ctx, timeout=10)
            data = res.read()
            latency = (time.time() - t0) * 1000
            status = res.status
            report[dom].append({
                "path": path,
                "desc": desc,
                "status": status,
                "bytes": len(data),
                "latency_ms": round(latency, 1),
                "ok": True
            })
            print(f"  [PASS] {desc:32} | {status} OK | {len(data):6} B | {latency:6.1f} ms")
        except urllib.error.HTTPError as e:
            latency = (time.time() - t0) * 1000
            print(f"  [HTTP {e.code}] {desc:32} | {e.reason} | {latency:6.1f} ms")
            report[dom].append({
                "path": path,
                "desc": desc,
                "status": e.code,
                "bytes": 0,
                "latency_ms": round(latency, 1),
                "ok": e.code in [200, 304]
            })
        except Exception as e:
            latency = (time.time() - t0) * 1000
            print(f"  [FAIL] {desc:32} | Error: {e}")
            report[dom].append({
                "path": path,
                "desc": desc,
                "status": 0,
                "bytes": 0,
                "latency_ms": round(latency, 1),
                "ok": False,
                "error": str(e)
            })

# Meta check:
print("\n" + "="*55)
print("  DUAL-DOMAIN SEO & LOCALIZATION VERIFICATION")
print("="*55)
for dom in domains:
    req = urllib.request.Request(f"https://{dom}/", headers={"User-Agent": "Mozilla/5.0"})
    res = urllib.request.urlopen(req, context=ctx, timeout=10)
    html = res.read().decode("utf-8", errors="replace")
    
    has_canonical = f"https://{dom}/" in html
    has_gtm = "GTM-" in html or "googletagmanager" in html
    has_ga4 = "G-" in html
    has_manifest = "manifest.json" in html or "main-" in html
    
    print(f"Domain: {dom:12} | Canonical: {'YES' if has_canonical else 'NO'} | GTM: {'YES' if has_gtm else 'NO'} | GA4: {'YES' if has_ga4 else 'NO'} | Bundles: {'YES' if has_manifest else 'NO'}")

