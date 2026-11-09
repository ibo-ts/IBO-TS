import httpx
import re

targets = [
    "https://developer.myket.ir/fa/chunk-D2O6JWEM.js",
    "https://developer.myket.ir/fa/chunk-BWIZFNNK.js",
    "https://developer.myket.ir/fa/chunk-LSE57SPB.js"
]

def find_safe_get_cookie():
    with httpx.Client(timeout=25.0) as client:
        for url in targets:
            r = client.get(url)
            text = r.text
            if "safeGetCookie" in text:
                print("Found in:", url)
                idx = text.find("safeGetCookie")
                print(text[max(0, idx - 500): min(len(text), idx + 500)])

if __name__ == "__main__":
    find_safe_get_cookie()
