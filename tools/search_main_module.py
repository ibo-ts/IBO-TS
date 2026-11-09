import httpx
import re

url = "https://developer.myket.ir/fa/chunk-RYRZOIEQ.js"

def search_main_module():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        print("Length:", len(r.text))
        routes = re.findall(r'path:\s*["\']([^"\']+)["\']', r.text)
        print("Routes in MainModule:", [ro for ro in routes if any(k in ro for k in ["ticket", "message", "app", "dashboard"])])
        
        matches = re.findall(r'["\'](/api/[^"\']+)["\']', r.text)
        print("API endpoints in MainModule:", matches)

if __name__ == "__main__":
    search_main_module()

