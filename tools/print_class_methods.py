import httpx

url = "https://developer.myket.ir/fa/chunk-FJGEROEB.js"

def print_class_methods():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        # Find class definition of this component
        idx = text.find("submitUsername(")
        if idx == -1:
            idx = text.find("submitUsername")
        # find the second occurrence or class method definition
        idx2 = text.find("submitUsername", idx + 20)
        print("=== second occurrence ===")
        print(text[max(0, idx2 - 200): min(len(text), idx2 + 3000)])

if __name__ == "__main__":
    print_class_methods()

