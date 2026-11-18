import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

TOK = "cfat_OYWZ9jE8W1KIB2qzjec03EpWYL5mLrVxbMWDVVmE6ae298f9"
req = urllib.request.Request("https://api.cloudflare.com/client/v4/zones?per_page=50")
req.add_header("Authorization", f"Bearer {TOK}")

with urllib.request.urlopen(req, context=ctx) as resp:
    res = json.loads(resp.read().decode())
    for z in res.get("result", []):
        print(f"Zone: {z['name']} | ID: {z['id']}")
        
        # Also list DNS records for this zone
        req2 = urllib.request.Request(f"https://api.cloudflare.com/client/v4/zones/{z['id']}/dns_records?per_page=50")
        req2.add_header("Authorization", f"Bearer {TOK}")
        with urllib.request.urlopen(req2, context=ctx) as resp2:
            res2 = json.loads(resp2.read().decode())
            for r in res2.get("result", []):
                print(f"   {r['type']} {r['name']} -> {r['content']} (proxied: {r.get('proxied')})")
