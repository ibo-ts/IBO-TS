import httpx

url = "https://developer.myket.ir/fa/chunk-FJGEROEB.js"

def print_ngsubmit():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        idx = text.find("ngSubmit")
        print("=== ngSubmit context ===")
        print(text[max(0, idx - 800): min(len(text), idx + 2500)])

if __name__ == "__main__":
    print_ngsubmit()

