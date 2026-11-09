import httpx
import re

url = "https://developer.myket.ir/fa/chunk-RYRZOIEQ.js"

def find_routes_details():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        for m in re.finditer(r'path:\s*["\']tickets["\']', text):
            start = max(0, m.start() - 100)
            end = min(len(text), m.end() + 400)
            print("Match:", text[start:end])

if __name__ == "__main__":
    find_routes_details()

