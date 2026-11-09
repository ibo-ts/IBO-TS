import httpx
import re

url = "https://developer.myket.ir/fa/chunk-FJGEROEB.js"

def find_dev_auth_service():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        # Find where devAuthService is declared or defined
        matches = list(re.finditer(r'devAuthService', text))
        print("devAuthService matches:", len(matches))
        for m in matches[:5]:
            start = max(0, m.start() - 200)
            end = min(len(text), m.end() + 200)
            print(text[start:end])

if __name__ == "__main__":
    find_dev_auth_service()

