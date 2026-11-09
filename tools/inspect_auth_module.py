import httpx
import re

url = "https://developer.myket.ir/fa/chunk-FJGEROEB.js"

def inspect_auth_module():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        text = r.text
        print("Length:", len(text))
        
        # Find paths or URLs
        urls = set(re.findall(r'["\'`](/[^"\'`\s\?]+)["\'`]', text))
        for u in sorted(urls):
            if any(k in u for k in ["login", "auth", "signin", "password", "token", "phone", "email", "pin"]):
                print("URL:", u)
                
        # Find post requests
        posts = re.findall(r'\.post\([^)]+\)', text)
        print("POST calls:", len(posts))
        for p in posts[:10]:
            print("  ", p[:150])

if __name__ == "__main__":
    inspect_auth_module()

