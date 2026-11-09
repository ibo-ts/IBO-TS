import os
import json
import hashlib
import time
import httpx

SESSION_FILE = os.path.join(os.path.dirname(__file__), ".myket_session.json")
LOGIN_URL = "https://developer.myket.ir/api/dev-auth/sign-in"
USERNAME = "ali.electromobile@gmail.com"
PASSWORD = "Ali0916/Ali0916/"

def get_saved_session():
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None

def save_session(cookies_dict):
    with open(SESSION_FILE, "w", encoding="utf-8") as f:
        json.dump(cookies_dict, f, indent=2)

def create_client():
    client = httpx.Client(timeout=25.0)
    client.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://developer.myket.ir",
        "Referer": "https://developer.myket.ir/fa/apps",
    })
    
    saved = get_saved_session()
    if saved and isinstance(saved, dict) and "myketAccessToken" in saved:
        for k, v in saved.items():
            client.cookies.set(k, v, domain="developer.myket.ir")
        xsrf = saved.get("XSRF-TOKEN")
        if xsrf:
            client.headers["X-XSRF-TOKEN"] = xsrf
        
        # Test if session is still valid
        try:
            r = client.get("https://developer.myket.ir/api/messages?limit=1&offset=0")
            if r.status_code == 200:
                print("Using existing valid session from file.")
                return client
        except Exception as e:
            print(f"Session test error: {e}")

    # Need login
    print("Authenticating with Myket web portal...")
    secret = hashlib.sha1(PASSWORD.encode("utf-8")).hexdigest()
    res = client.post(LOGIN_URL, json={
        "identifier": USERNAME,
        "pw": PASSWORD,
        "secret": secret,
        "verificationCode": "",
        "retry": False
    })
    
    print(f"Login Response: {res.status_code}")
    if res.status_code == 200:
        cookies_dict = dict(client.cookies)
        print("Obtained cookies:", list(cookies_dict.keys()))
        save_session(cookies_dict)
        xsrf = cookies_dict.get("XSRF-TOKEN")
        if xsrf:
            client.headers["X-XSRF-TOKEN"] = xsrf
        return client
    else:
        print("Login failed:", res.text)
        return None

if __name__ == "__main__":
    c = create_client()
    if c:
        r = c.get("https://developer.myket.ir/api/messages?limit=3&offset=0")
        print("Messages check:", r.status_code)

