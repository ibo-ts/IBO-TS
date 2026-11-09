import httpx
import re

url = "https://developer.myket.ir/fa/chunk-D2O6JWEM.js"

def find_login_service():
    with httpx.Client(timeout=25.0) as client:
        r = client.get(url)
        text = r.text
        for m in re.finditer(r'LOGIN_COOKIE_NAME', text):
            start = max(0, m.start() - 300)
            end = min(len(text), m.end() + 300)
            print("--- LOGIN_COOKIE_NAME context ---")
            print(text[start:end])
            
        for m in re.finditer(r'api/v1/account|api/v1/auth|api/account|api/auth', text, re.I):
            start = max(0, m.start() - 100)
            end = min(len(text), m.end() + 100)
            print("--- Auth API context ---")
            print(text[start:end])

if __name__ == "__main__":
    find_login_service()
