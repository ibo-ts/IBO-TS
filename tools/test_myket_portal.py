import httpx
import re

def inspect_angular():
    with httpx.Client(timeout=25.0) as client:
        r = client.get("https://developer.myket.ir/main-TWENOEBD.js")
        print("Script size:", len(r.text))
        
        # Find API routes
        routes = set(re.findall(r'["\'`](/api/[^"\'`\s\?]+)', r.text))
        print(f"Total API endpoints: {len(routes)}")
        for ep in sorted(routes):
            if any(k in ep.lower() for k in ["auth", "login", "notif", "ticket", "user", "bundle", "review", "bell"]):
                print("  ", ep)

if __name__ == "__main__":
    inspect_angular()
