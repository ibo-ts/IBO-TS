import httpx
import re

for chunk in ["chunk-LSE57SPB.js", "chunk-D2O6JWEM.js", "chunk-L6JLULQL.js"]:
    r = httpx.get(f"https://developer.myket.ir/fa/{chunk}", timeout=20.0)
    print(f"=== {chunk} ===")
    endpoints = set(re.findall(r'["\'`](/[a-zA-Z0-9_\-\/]+)["\'`]', r.text))
    for ep in sorted(endpoints):
        if any(k in ep.lower() for k in ["package", "bundle", "apk", "release", "upload", "app"]):
            print("  ", ep)

