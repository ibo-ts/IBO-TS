import httpx
import re

url = "https://developer.myket.ir/fa/chunk-LSE57SPB.js"

def find_cE_all():
    with httpx.Client(timeout=25.0) as client:
        r = client.get(url)
        text = r.text
        for m in re.finditer(r'\bcE\b', text):
            start = max(0, m.start() - 100)
            end = min(len(text), m.end() + 100)
            print("Match:")
            print(text[start:end])

if __name__ == "__main__":
    find_cE_all()
