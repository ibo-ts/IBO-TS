import httpx
import re

url = "https://developer.myket.ir/fa/main-TWENOEBD.js"

def find_all_chunks():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        all_chunks = set(re.findall(r'[\'"]([a-zA-Z0-9_\-]+\.js)[\'"]', r.text))
        print("Total chunks in main:", len(all_chunks))
        for c in sorted(all_chunks):
            print("  ", c)

if __name__ == "__main__":
    find_all_chunks()
