import httpx
import re

imported_chunks = [
    "chunk-FAXM5GSY.js",
    "chunk-GFRC3YGQ.js",
    "chunk-2P56FFUA.js",
    "chunk-ZLXRV6YC.js",
    "chunk-GGCGJCDR.js",
    "chunk-SIXJYX5I.js",
    "chunk-QEHC5HU7.js",
    "chunk-Y2TX3N3B.js"
]

def scan_imported():
    with httpx.Client(timeout=30.0) as client:
        for c in imported_chunks:
            url = f"https://developer.myket.ir/fa/{c}"
            r = client.get(url)
            if r.status_code == 200:
                text = r.text
                print(f"=== {c} (len: {len(text)}) ===")
                matches = re.findall(r'["\'`](/[^"\'`\s\?]+)["\'`]', text)
                for m in set(matches):
                    if any(k in m.lower() for k in ["auth", "login", "user", "password", "site", "token", "otp"]):
                        print("  Path:", m)

if __name__ == "__main__":
    scan_imported()

