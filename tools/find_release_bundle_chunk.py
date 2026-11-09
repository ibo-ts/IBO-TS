import httpx
import re

url = "https://developer.myket.ir/fa/main-TWENOEBD.js"
r = httpx.get(url, timeout=30.0)
text = r.text

chunks = set(re.findall(r'chunk-[A-Z0-9]+\.js', text))
print("Total dynamic chunks in main:", len(chunks))

for c in sorted(chunks):
    # Check if chunk mentions release-bundle
    try:
        cr = httpx.get(f"https://developer.myket.ir/fa/{c}", timeout=15.0)
        if "release-bundle" in cr.text:
            print(f"--> Found release-bundle in: {c}")
            # Find endpoints
            eps = set(re.findall(r'["\'`](/[^"\'`\s\?]+)["\'`]', cr.text))
            for ep in sorted(eps):
                if any(k in ep.lower() for k in ["release", "bundle", "upload", "file"]):
                    print("     Endpoint:", ep)
    except Exception as e:
        print(f"Error checking {c}: {e}")

