import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

TOK = "cfat_OYWZ9jE8W1KIB2qzjec03EpWYL5mLrVxbMWDVVmE6ae298f9"
ZONE_IR = "a65a66fab0eee8b5085333edeb1fc056"
TUNNEL_CNAME = "f959f483-cbab-45e4-ada2-a51f0449d68d.cfargotunnel.com"

# Create landing.ibo-ts.ir CNAME
body = {
    "type": "CNAME",
    "name": "landing.ibo-ts.ir",
    "content": TUNNEL_CNAME,
    "ttl": 1,
    "proxied": True
}

req = urllib.request.Request(
    f"https://api.cloudflare.com/client/v4/zones/{ZONE_IR}/dns_records",
    data=json.dumps(body).encode(),
    method="POST"
)
req.add_header("Authorization", f"Bearer {TOK}")
req.add_header("Content-Type", "application/json")

try:
    with urllib.request.urlopen(req, context=ctx) as resp:
        res = json.loads(resp.read().decode())
        print("Success:", res.get("success"))
        print("Record:", res.get("result", {}).get("name"), "->", res.get("result", {}).get("content"))
except urllib.error.HTTPError as e:
    print("HTTPError:", e.code, e.read().decode())
except Exception as ex:
    print("Error:", str(ex))
