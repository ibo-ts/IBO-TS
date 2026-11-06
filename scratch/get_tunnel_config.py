import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

token = "cfat_OYWZ9jE8W1KIB2qzjec03EpWYL5mLrVxbMWDVVmE6ae298f9"
acc = "8bee78835936be738d5daaa3dbc9e796"
tid = "f959f483-cbab-45e4-ada2-a51f0449d68d"

req = urllib.request.Request(
    f"https://api.cloudflare.com/client/v4/accounts/{acc}/cfd_tunnel/{tid}/configurations",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
)

try:
    with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
        data = json.loads(resp.read().decode())
        print(json.dumps(data, indent=2))
except Exception as e:
    print("Error:", e)

