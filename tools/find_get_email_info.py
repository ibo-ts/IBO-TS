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
    "chunk-L6JLULQL.js",
    "chunk-FJGEROEB.js",
    "chunk-FAXM5GSY.js",
    "chunk-GFRC3YGQ.js",
    "chunk-2P56FFUA.js",
    "chunk-ZLXRV6YC.js",
    "chunk-GGCGJCDR.js",
    "chunk-SIXJYX5I.js",
    "chunk-QEHC5HU7.js",
    "chunk-Y2TX3N3B.js"
]

def find_get_email_info():
    with httpx.Client(timeout=30.0) as client:
        for f in files:
            url = f"https://developer.myket.ir/fa/{f}"
            r = client.get(url)
            if "getEmailInfo" in r.text:
                print(f"=== Found getEmailInfo in {f} ===")
                for m in re.finditer(r'getEmailInfo', r.text):
                    start = max(0, m.start() - 300)
                    end = min(len(r.text), m.end() + 1000)
                    print(r.text[start:end])

if __name__ == "__main__":
    find_get_email_info()

