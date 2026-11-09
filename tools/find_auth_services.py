import httpx
import re

url = "https://developer.myket.ir/fa/chunk-FJGEROEB.js"

def find_services():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        # Look for methods that call apiClient or httpClient
        calls = set(re.findall(r'this\.[a-zA-Z0-9_]+\.(?:get|post|put|delete)\([^)]+\)', text))
        print("Calls found:", len(calls))
        for c in sorted(calls):
            print("  ", c[:120])

if __name__ == "__main__":
    find_services()

