import httpx
import re

chunks = [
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

def scan_chunks():
    with httpx.Client(timeout=30.0) as client:
        for chunk in chunks:
            url = f"https://developer.myket.ir/{chunk}"
            try:
                r = client.get(url)
                if r.status_code == 200:
                    endpoints = set(re.findall(r'["\'`](/[a-zA-Z0-9_\-\/]+(?:login|auth|token|user|notif|ticket|account)[a-zA-Z0-9_\-\/]*)["\'`]', r.text, re.I))
                    if endpoints:
                        print(f"=== {chunk} ===")
                        for ep in sorted(endpoints):
                            print("  ", ep)
            except Exception as e:
                print(f"Error {chunk}: {e}")

if __name__ == "__main__":
    scan_chunks()
