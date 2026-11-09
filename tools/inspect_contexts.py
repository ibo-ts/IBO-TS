import httpx
import re

targets = [
    "https://developer.myket.ir/fa/chunk-D2O6JWEM.js",
    "https://developer.myket.ir/fa/chunk-BWIZFNNK.js",
    "https://developer.myket.ir/fa/chunk-LSE57SPB.js"
]

def inspect_contexts():
    with httpx.Client(timeout=20.0) as client:
        for url in targets:
            r = client.get(url)
            if r.status_code == 200:
                text = r.text
                print(f"***** URL: {url} (length: {len(text)}) *****")
                for kw in ["/notification", "/tickets", "login", "password", "username", "email", "api/v1"]:
                    for m in re.finditer(re.escape(kw), text, re.IGNORECASE):
                        start = max(0, m.start() - 150)
                        end = min(len(text), m.end() + 150)
                        snippet = text[start:end].replace("\n", " ")
                        print(f"[{kw}]: ...{snippet}...\n")

if __name__ == "__main__":
    inspect_contexts()
