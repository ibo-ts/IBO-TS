import httpx
import re

url = "https://developer.myket.ir/fa/chunk-D2O6JWEM.js"

def find_app_routes():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        routes = set(re.findall(r'["\'`](/[^"\'`\s\?]*applications[^"\'`\s\?]*)["\'`]', text))
        print("Found application routes:")
        for ro in sorted(routes):
            print("  ", ro)

if __name__ == "__main__":
    find_app_routes()

