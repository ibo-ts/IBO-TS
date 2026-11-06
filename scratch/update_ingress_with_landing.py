import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

token = "cfat_OYWZ9jE8W1KIB2qzjec03EpWYL5mLrVxbMWDVVmE6ae298f9"
acc = "8bee78835936be738d5daaa3dbc9e796"
tid = "f959f483-cbab-45e4-ada2-a51f0449d68d"

ingress = {
    "config": {
        "ingress": [
            {"hostname": "ibo-ts.com", "service": "http://127.0.0.1:80"},
            {"hostname": "www.ibo-ts.com", "service": "http://127.0.0.1:80"},
            {"hostname": "landing.ibo-ts.com", "service": "http://127.0.0.1:80"},
            {"hostname": "scanner.ibo-ts.com", "service": "http://127.0.0.1:80"},
            {"hostname": "api.ibo-ts.com", "service": "http://127.0.0.1:80"},
            {"hostname": "monitor.ibo-ts.com", "service": "http://127.0.0.1:80"},
            {"service": "http_status:404"}
        ]
    }
}

req = urllib.request.Request(
    f"https://api.cloudflare.com/client/v4/accounts/{acc}/cfd_tunnel/{tid}/configurations",
    data=json.dumps(ingress).encode(),
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    method="PUT"
)

try:
    with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
        data = json.loads(resp.read().decode())
        print("Updated ingress successfully! Success =", data.get("success"))
except Exception as e:
    print("Error:", e)

