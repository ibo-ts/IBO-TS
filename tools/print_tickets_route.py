import httpx

url = "https://developer.myket.ir/fa/chunk-RYRZOIEQ.js"

def print_tickets_route():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        idx = text.find('"tickets"')
        print("=== tickets route context ===")
        print(text[max(0, idx - 200): min(len(text), idx + 500)])

if __name__ == "__main__":
    print_tickets_route()

