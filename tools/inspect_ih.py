import httpx

url = "https://developer.myket.ir/fa/chunk-LSE57SPB.js"

def inspect_class_ih():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        idx = text.find("updateContextFromAuthResponse")
        print("=== class ih ===")
        print(text[max(0, idx - 100): min(len(text), idx + 2500)])

if __name__ == "__main__":
    inspect_class_ih()
