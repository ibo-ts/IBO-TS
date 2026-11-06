import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

token = "cfat_OYWZ9jE8W1KIB2qzjec03EpWYL5mLrVxbMWDVVmE6ae298f9"
zone_id = "2445891ff6b3514834aa321d04e1397e"

req = urllib.request.Request(
    f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records?per_page=100",
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
)

with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
    data = json.loads(resp.read().decode())
    records = data.get("result", [])
    print(f"Total DNS records found: {len(records)}\n")
    for r in records:
        print(f"ID: {r.get('id')} | Type: {r.get('type'):5} | Name: {r.get('name'):25} | Content: {r.get('content')} | Proxied: {r.get('proxied')}")

