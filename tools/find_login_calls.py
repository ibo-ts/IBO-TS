import httpx
import re

url = "https://developer.myket.ir/fa/chunk-D2O6JWEM.js"

def find_login_calls():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        for kw in ["InCorrectLogin", "CannotRequestPhonePin", "CannotRequestPhonePinWithin2Minutes", "site-auth"]:
            for m in re.finditer(re.escape(kw), text):
                start = max(0, m.start() - 300)
                end = min(len(text), m.end() + 300)
                print(f"=== {kw} ===")
                print(text[start:end])

if __name__ == "__main__":
    find_login_calls()
