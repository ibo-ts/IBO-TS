"""Configure ibo-ts.com mail DNS records (Havito Mail) via the Cloudflare API.

Required env:
  CF_TOKEN  - Cloudflare API token with Zone.DNS Edit on ibo-ts.com
  ZONE_ID   - Cloudflare zone id for ibo-ts.com

Run: python3 .github/scripts/mail_dns.py
"""

import json
import os
import sys
import urllib.error
import urllib.request

TOK = os.environ.get("CF_TOKEN", "")
ZONE = os.environ.get("ZONE_ID", "769e5ecb7a889a0b8f6a3b4d0cd9732e")
API = "https://api.cloudflare.com/client/v4"

DKIM = (
    "v=DKIM1; h=sha256; k=rsa; p=MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA7XJw+01UM+"
    "aib14bCYvJMrj3xj5PCAqLm+caYr48jAuc8moxyBG951lujwxWsrcHo/Mvrbgs4km4EO2Fdsv92oOzuCfp0M"
    "3UR3N4i92/jrqwCzmKNIFHrvixeMzpW9auV7h50SWPWvaSeQVXatVwK6rHClDHZeCaJE0HvXuNWclBipib"
    "3aYN65UTa74o30i1sBJpqWf85M/499jg/GL8T9nXAJZYv+DWovwYR2oW2zH0S9lXGLzTJo0xtSP+tzEsNyC"
    "N+/nR3N3sLH06XBarzzRvAR42EYnxc5HenOP85K5yBmIlv/SI6wppq+ciVlu8F0yOhwxw2oGJ7SKC8ZQw7w"
    "IDAQAB"
)

DESIRED = [
    {"type": "MX", "name": "ibo-ts.com", "content": "mail.havitomail.com", "priority": 10, "ttl": 3600},
    {"type": "TXT", "name": "ibo-ts.com", "content": "havitomail-verification=e8e8fcf657efe4ad42e9cc4d4c2bf8a7", "ttl": 3600},
    # Provider listed "ip4:2001:41d0:404:200::62e1" but that is an IPv6 address; SPF ip4: with an
    # IPv6 literal is invalid and makes the whole record fail, so ip6: is used instead.
    {"type": "TXT", "name": "ibo-ts.com", "content": "v=spf1 mx ip6:2001:41d0:404:200::62e1 -all", "ttl": 3600},
    {"type": "TXT", "name": "mail._domainkey.ibo-ts.com", "content": DKIM, "ttl": 3600},
    {"type": "TXT", "name": "_dmarc.ibo-ts.com", "content": "v=DMARC1; p=quarantine; rua=mailto:postmaster@ibo-ts.com", "ttl": 3600},
]


def cf(path, method="GET", data=None):
    req = urllib.request.Request(
        API + path,
        method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Authorization": "Bearer " + TOK, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode())
        except Exception:
            body = {}
        return {"success": False, "http": exc.code, "errors": body.get("errors")}


def main():
    if not TOK:
        print("ERROR: CF_TOKEN is empty")
        return 1

    listing = cf("/zones/%s/dns_records?per_page=100" % ZONE)
    if not listing.get("success"):
        print("LIST FAILED:", json.dumps(listing)[:600])
        return 1

    existing = listing["result"]
    mx_now = [(r["content"], r.get("priority")) for r in existing if r["type"] == "MX"]
    print("Existing MX:", mx_now)

    for rec in [r for r in existing if r["type"] == "MX" and r["content"].rstrip(".").lower() != "mail.havitomail.com"]:
        res = cf("/zones/%s/dns_records/%s" % (ZONE, rec["id"]), "DELETE")
        print("Deleted MX", rec["content"], "->", res.get("success"), res.get("errors") or "")

    for rec in DESIRED:
        same = [
            r
            for r in existing
            if r["type"] == rec["type"]
            and r["name"].lower() == rec["name"].lower()
            and r["content"].rstrip(".") == rec["content"].rstrip(".")
        ]
        if same:
            print("Exists:", rec["type"], rec["name"])
            continue
        res = cf("/zones/%s/dns_records" % ZONE, "POST", rec)
        print("Create:", rec["type"], rec["name"], "->", res.get("success"), res.get("errors") or "")

    final = cf("/zones/%s/dns_records?per_page=100" % ZONE)
    if final.get("success"):
        for r in final["result"]:
            if r["type"] in ("MX", "TXT") and (
                r["name"] == "ibo-ts.com"
                or r["name"].endswith("_domainkey.ibo-ts.com")
                or r["name"] == "_dmarc.ibo-ts.com"
            ):
                print("FINAL", r["type"], r["name"], "=", r["content"], "prio", r.get("priority"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
