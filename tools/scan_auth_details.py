import httpx
import re

url = "https://developer.myket.ir/fa/chunk-FJGEROEB.js"

def scan_auth_details():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        # Search for occurrences of login, password, email, auth
        for kw in ["password", "login", "signIn", "siteAuthUrl", "plainDeveloperUrl", "google"]:
            matches = list(re.finditer(re.escape(kw), text, re.I))
            print(f"=== Keyword '{kw}' ({len(matches)} matches) ===")
            for m in matches[:3]:
                start = max(0, m.start() - 150)
                end = min(len(text), m.end() + 250)
                print("  ", text[start:end].replace("\n", " "))

if __name__ == "__main__":
    scan_auth_details()

