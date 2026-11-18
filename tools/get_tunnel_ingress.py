import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

ACC = "8bee78835936be738d5daaa3dbc9e796"
TUNNEL_ID = "f959f483-cbab-45e4-ada2-a51f0449d68d"
TOK = "cfat_OYWZ9jE8W1KIB2qzjec03EpWYL5mLrVxbMWDVVmE6ae298f9"

url = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/cfd_tunnel/{TUNNEL_ID}/configurations"
req = urllib.request.Request(url)
req.add_header("Authorization", f"Bearer {TOK}")

with urllib.request.urlopen(req, context=ctx) as resp:
    res = json.loads(resp.read().decode())
    config = res.get("result", {}).get("config", {})
    print("Current Ingress:")
    print(json.dumps(config.get("ingress", []), indent=2))
