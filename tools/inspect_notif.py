import httpx

url = "https://developer.myket.ir/fa/chunk-D2O6JWEM.js"

def inspect_notif_service():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        idx = text.find("getUnreadNotificationsCount")
        print("=== getUnreadNotificationsCount context ===")
        print(text[max(0, idx - 1000): min(len(text), idx + 2000)])

if __name__ == "__main__":
    inspect_notif_service()
