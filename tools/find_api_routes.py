import httpx
import re

url = "https://developer.myket.ir/fa/chunk-D2O6JWEM.js"

def find_api_calls():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        
        # Find calls like plainDeveloperUrl("...") or developerApiUrl("...")
        urls = set(re.findall(r'(?:plainDeveloperUrl|developerApiUrl|developerApiUrlV1|get|post|put|delete)\(["\']([^"\']+)["\']\)', text))
        print("Found API routes:")
        for u in sorted(urls):
            if any(k in u.lower() for k in ["login", "auth", "notif", "ticket", "user", "bundle", "review", "bell", "account"]):
                print("  ", u)

if __name__ == "__main__":
    find_api_calls()
