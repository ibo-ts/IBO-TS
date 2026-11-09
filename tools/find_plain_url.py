import httpx
import re

targets = [
    "https://developer.myket.ir/fa/chunk-D2O6JWEM.js",
    "https://developer.myket.ir/fa/chunk-LSE57SPB.js"
]

def find_plain_developer_url():
    with httpx.Client(timeout=30.0) as client:
        for url in targets:
            r = client.get(url)
            text = r.text
            for m in re.finditer(r'plainDeveloperUrl', text):
                start = max(0, m.start() - 200)
                end = min(len(text), m.end() + 300)
                print(f"=== {url} ===")
                print(text[start:end])

if __name__ == "__main__":
    find_plain_developer_url()
