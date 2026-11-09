import httpx

url = "https://developer.myket.ir/fa/chunk-LSE57SPB.js"

def print_class():
    with httpx.Client(timeout=25.0) as client:
        r = client.get(url)
        text = r.text
        idx = text.find("LOGIN_COOKIE_NAME")
        print(text[max(0, idx - 800): min(len(text), idx + 800)])

if __name__ == "__main__":
    print_class()
