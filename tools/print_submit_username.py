import httpx

url = "https://developer.myket.ir/fa/chunk-FJGEROEB.js"

def print_submit_username():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        idx = text.find("submitUsername()")
        if idx == -1:
            idx = text.find("submitUsername")
        print("=== submitUsername context ===")
        print(text[max(0, idx - 200): min(len(text), idx + 2500)])

if __name__ == "__main__":
    print_submit_username()

