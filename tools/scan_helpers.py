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

def scan_helpers():
    with httpx.Client(timeout=30.0) as client:
        for f in files:
            url = f"https://developer.myket.ir/fa/{f}"
            r = client.get(url)
            if r.status_code == 200:
                text = r.text
                matches = re.findall(r'(?:plainDeveloperUrl|siteAuthUrl|ravenBaseUrl|baseUrl)\(["\'`]([^"\'`]+)["\'`]\)', text)
                if matches:
                    print(f"=== {f} ===")
                    for m in set(matches):
                        print("  ", m)

if __name__ == "__main__":
    scan_helpers()
