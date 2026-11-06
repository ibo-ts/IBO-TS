import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

token = "cfat_OYWZ9jE8W1KIB2qzjec03EpWYL5mLrVxbMWDVVmE6ae298f9"
zone_id = "2445891ff6b3514834aa321d04e1397e"

record_data = {
    "type": "A",
    "name": "direct.ibo-ts.com",
    "content": "107.181.112.47",
    "ttl": 300,
    "proxied": False,
    "comment": "Direct VPS access for RDP and maintenance"
}

req = urllib.request.Request(
    f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records",
    data=json.dumps(record_data).encode(),
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    method="POST"
)

try:
    with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
        data = json.loads(resp.read().decode())
        print("Created direct.ibo-ts.com DNS record! Success =", data.get("success"))
except Exception as e:
    print("Error:", e)

