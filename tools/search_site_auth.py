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

def search_site_auth():
    with httpx.Client(timeout=30.0) as client:
        for f in files:
            url = f"https://developer.myket.ir/fa/{f}"
            r = client.get(url)
            if r.status_code == 200:
                text = r.text
                if "siteAuthUrl" in text or "site-auth" in text:
                    print(f"=== Found in {f} ===")
                    for m in re.finditer(r'(?:siteAuthUrl|site-auth)[^"\')\s]*', text):
                        start = max(0, m.start() - 100)
                        end = min(len(text), m.end() + 200)
                        print("Match snippet:", text[start:end])

if __name__ == "__main__":
    search_site_auth()

