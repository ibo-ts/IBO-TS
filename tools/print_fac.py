import httpx

url = "https://developer.myket.ir/fa/chunk-FJGEROEB.js"

def print_class_fac():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        idx = text.find("static \\u0275fac")
        if idx == -1:
            idx = text.find("\u0275fac")
        # Find \u0275fac around _e
        idx2 = text.find("resetPasswordSentTime")
        idx_fac = text.find("\u0275fac", idx2)
        print("=== \u0275fac context ===")
        print(text[max(0, idx_fac - 100): min(len(text), idx_fac + 800)])

if __name__ == "__main__":
    print_class_fac()

