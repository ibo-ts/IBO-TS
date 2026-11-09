import httpx
import re

url = "https://developer.myket.ir/fa/chunk-LSE57SPB.js"

def find_cE_usage():
    with httpx.Client(timeout=25.0) as client:
        r = client.get(url)
        text = r.text
        for m in re.finditer(r'new\s+cE|provide:cE|useClass:cE|useFactory:[^}]+cE', text):
            start = max(0, m.start() - 200)
            end = min(len(text), m.end() + 200)
            print("--- cE match ---")
            print(text[start:end])

if __name__ == "__main__":
    find_cE_usage()
