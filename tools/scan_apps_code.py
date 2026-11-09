import httpx
import re

url = "https://developer.myket.ir/fa/chunk-5Q2YFYM5.js"

def scan_apps_code():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        # Find all strings starting with /
        paths = set(re.findall(r'["\'`](/[a-zA-Z0-9_\-\/]+)["\'`]', text))
        print("Paths found:")
        for p in sorted(paths):
            print("  ", p)

if __name__ == "__main__":
    scan_apps_code()

