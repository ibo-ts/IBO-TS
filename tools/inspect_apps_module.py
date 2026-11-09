import httpx
import re

url = "https://developer.myket.ir/fa/chunk-5Q2YFYM5.js"

def inspect_apps_module():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        print("ApplicationsModule length:", len(text))
        
        # Look for API calls or endpoints
        endpoints = set(re.findall(r'["\'`](/[^"\'`\s\?]+)["\'`]', text))
        for ep in sorted(endpoints):
            if any(k in ep.lower() for k in ["application", "basic", "desc", "title", "info", "save", "edit"]):
                print("  Endpoint:", ep)

if __name__ == "__main__":
    inspect_apps_module()

