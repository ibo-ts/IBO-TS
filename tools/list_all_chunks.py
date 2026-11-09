import httpx
import re

index_url = "https://developer.myket.ir/fa/login"
r = httpx.get(index_url, timeout=30.0)
text = r.text

chunks = re.findall(r'src="([^"]+\.js)"', text)
print("Found chunks in HTML:", len(chunks))
for c in chunks:
    print("Chunk:", c)

