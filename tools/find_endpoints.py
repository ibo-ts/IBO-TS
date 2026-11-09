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
    "polyfills-H2PVBEGS.js",
    "main-TWENOEBD.js"
]

base_url = "https://developer.myket.ir/fa/"

def find_endpoints():
    with httpx.Client(timeout=20.0) as client:
        for f in files:
            for prefix in ["https://developer.myket.ir/fa/", "https://developer.myket.ir/"]:
                url = prefix + f
                try:
                    r = client.get(url)
                    if r.status_code == 200:
                        content = r.text
                        # search for urls or paths
                        matches = re.findall(r'["\'](https?://[^"\']+|/[a-zA-Z0-9_\-\./]+)["\']', content)
                        interesting = [m for m in matches if any(k in m.lower() for k in ["login", "signin", "auth", "ticket", "notification", "v1", "v2", "api"])]
                        if interesting:
                            print(f"=== {f} ({url}) ===")
                            for item in set(interesting):
                                print("   ", item)
                        break
                except Exception as e:
                    pass

if __name__ == "__main__":
    find_endpoints()
