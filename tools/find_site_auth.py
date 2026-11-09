import httpx
import re

url = "https://developer.myket.ir/fa/chunk-LSE57SPB.js"

def find_site_auth():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        for m in re.finditer(r'siteAuthUrl|site-auth', text):
            start = max(0, m.start() - 300)
            end = min(len(text), m.end() + 500)
            print("=== siteAuth match ===")
            print(text[start:end])

if __name__ == "__main__":
    find_site_auth()
