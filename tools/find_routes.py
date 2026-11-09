import httpx
import re

files = [
    "chunk-ZPJOTUYH.js",
    "chunk-CQW4RAYS.js",
    "chunk-TPBAZYIQ.js",
    "chunk-NRTKSAES.js",
    "chunk-BWIZFNNK.js",
    "chunk-D2O6JWEM.js",
    "chunk-LSE57SPB.js",
    "chunk-V2BZRMFM.js",
    "chunk-KWMXEZ63.js",
    "chunk-L6JLULQL.js"
]

def find_routes():
    with httpx.Client(timeout=30.0) as client:
        for f in files:
            url = f"https://developer.myket.ir/fa/{f}"
            r = client.get(url)
            text = r.text
            for m in re.finditer(r'path:\s*["\']([^"\']+)["\']', text):
                path = m.group(1)
                if any(k in path for k in ["login", "auth", "signin", "ticket", "notification", "message"]):
                    start = max(0, m.start() - 100)
                    end = min(len(text), m.end() + 300)
                    print(f"=== {f} : path='{path}' ===")
                    print(text[start:end])

if __name__ == "__main__":
    find_routes()

