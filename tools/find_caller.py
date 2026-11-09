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

def find_caller():
    with httpx.Client(timeout=30.0) as client:
        for chunk in chunks:
            url = f"https://developer.myket.ir/fa/{chunk}"
            try:
                r = client.get(url)
                if "updateContextFromAuthResponse" in r.text:
                    print(f"Found in: {chunk}")
                    for m in re.finditer(r'updateContextFromAuthResponse', r.text):
                        start = max(0, m.start() - 300)
                        end = min(len(r.text), m.end() + 300)
                        print(r.text[start:end])
            except Exception as e:
                pass

if __name__ == "__main__":
    find_caller()
