import httpx
import re

url = "https://developer.myket.ir/fa/chunk-RYRZOIEQ.js"
r = httpx.get(url, timeout=30.0)
text = r.text

endpoints = set(re.findall(r'["\'`](/[^"\'`\s\?]+)["\'`]', text))
for ep in sorted(endpoints):
    if any(k in ep.lower() for k in ["bundle", "apk", "upload", "version", "binary", "file", "release"]):
        print("Endpoint:", ep)

