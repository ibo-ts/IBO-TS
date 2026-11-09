import httpx
import re

url = "https://developer.myket.ir/fa/chunk-RYRZOIEQ.js"

def find_app_update():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        # Look for update application or save basic info
        matches = re.findall(r'["\'`](/api/applications[^"\'`\s\?]*)["\'`]', text)
        print("Matches in MainModule:", matches)

if __name__ == "__main__":
    find_app_update()

