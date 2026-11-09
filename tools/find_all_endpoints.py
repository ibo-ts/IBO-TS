import httpx
import re

targets = [
    "https://developer.myket.ir/fa/chunk-LSE57SPB.js",
    "https://developer.myket.ir/fa/chunk-BWIZFNNK.js"
]

def find_all_endpoints():
    with httpx.Client(timeout=30.0) as client:
        for url in targets:
            r = client.get(url)
            text = r.text
            endpoints = set(re.findall(r'["\'`](/(?:api|v1|v2|site-auth|auth|account)[^"\'`\s\?]+)', text))
            print(f"=== {url} ===")
            for ep in sorted(endpoints):
                print("  ", ep)

if __name__ == "__main__":
    find_all_endpoints()
