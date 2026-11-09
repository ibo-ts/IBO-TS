import httpx
import re

url = "https://developer.myket.ir/fa/chunk-IRZNRZ2T.js"

def inspect_ticketing():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        print("TicketingModule length:", len(text))
        
        # Look for API calls or endpoints
        endpoints = set(re.findall(r'["\'`](/[^"\'`\s\?]+)["\'`]', text))
        for ep in sorted(endpoints):
            if any(k in ep.lower() for k in ["ticket", "message", "support", "comment", "cat", "thread", "api"]):
                print("  Endpoint:", ep)

if __name__ == "__main__":
    inspect_ticketing()

