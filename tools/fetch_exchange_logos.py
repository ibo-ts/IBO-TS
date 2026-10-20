#!/usr/bin/env python3
"""Replace placeholder exchange logos (colored discs) with OFFICIAL artwork.

For every exchange listed in DOMAINS, try the exchange's own site endpoints
(apple-touch-icon, PWA icons, favicon.ico, og:image) and keep the best
square-ish icon (>=48px). The winner is composited onto a white rounded
256x256 chip so it renders identically in the landing marquee, the email
ticker and the PWA.

Only files that currently LOOK like placeholders (low colour diversity) are
overwritten unless --force is given.

Run:  python3 tools/fetch_exchange_logos.py [--force] [--only id1,id2]
"""
import io
import json
import os
import re
import ssl
import sys
import time
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO_DIR = os.path.join(ROOT, "backend", "static", "assets", "logos")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")

DOMAINS = {
    "abantether":  ["abantether.com"],
    "arzplus":     ["arzplus.com", "arzplus.ir"],
    "binance":     ["binance.com"],
    "bingx":       ["bingx.com"],
    "bit24":       ["bit24.tg", "bit24.net"],
    "bitbarg":     ["bitbarg.com"],
    "bitpin":      ["bitpin.ir"],
    "bitunix":     ["bitunix.com"],
    "bybit":       ["bybit.com"],
    "coinex":      ["coinex.com"],
    "gateio":      ["gate.io"],
    "htx":         ["htx.com", "huobi.com"],
    "lbank":       ["lbank.com", "lbank.info"],
    "mexc":        ["mexc.com", "mexc.io"],
    "nobitex":     ["nobitex.ir"],
    "okexchange":  ["okexchange.com", "okcoin.com"],
    "ramzinex":    ["ramzinex.com"],
    "rastin":      ["rastin.ir", "rastinexchange.com", "rastin.com"],
    "toobit":      ["toobit.com"],
}

ICON_PATHS = [
    "/apple-touch-icon.png",
    "/apple-touch-icon-precomposed.png",
    "/icon-512.png",
    "/icon-512x512.png",
    "/icon-256.png",
    "/icon-192.png",
    "/android-chrome-192x192.png",
    "/mstile-150x150.png",
    "/favicon.png",
    "/favicon.ico",
]

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def http_get(url, timeout=6):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,image/*,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read(), r.geturl()


def open_image(data):
    """Open any image bytes; for ICO pick the largest embedded frame."""
    im = Image.open(io.BytesIO(data))
    try:
        sizes = sorted(im.ico.sizes(), key=lambda t: t[0] * t[1], reverse=True)
        if sizes:
            im = im.ico.getimage(sizes[0])
    except Exception:
        pass
    im.load()
    return im


def is_usable(im):
    if im is None:
        return False
    w, h = im.size
    if min(w, h) < 48:
        return False
    ratio = w / h
    if ratio < 0.55 or ratio > 1.8:      # banners / wide wordmarks
        return False
    return True


def score(im):
    w, h = im.size
    base = min(w, h)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        base += 60                        # transparency = proper icon
    return base


def looks_placeholder(path):
    if not os.path.exists(path):
        return True
    im = Image.open(path).convert("RGBA")
    cols = len({p for p in list(im.getdata()) if p[3] > 10})
    return cols < 80


def candidates_for(domain):
    for p in ICON_PATHS:
        yield f"https://{domain}{p}"
    yield f"http://{domain}/favicon.ico"     # some CDNs only answer plain http


def discover_from_html(domain):
    try:
        html, final = http_get(f"https://{domain}/", timeout=8)[0:2]
    except Exception:
        return []
    base = final.rsplit("/", 1)[0]
    text = html.decode("utf-8", errors="ignore")[:200000]
    found = []
    for m in re.finditer(r'<link[^>]+rel=["\'][^"\']*icon[^"\']*["\'][^>]*>', text, re.I):
        tag = m.group(0)
        href = re.search(r'href=["\']([^"\']+)', tag)
        if href:
            found.append(href.group(1))
    for m in re.finditer(r'<meta[^>]+property=["\']og:image["\'][^>]*>', text, re.I):
        href = re.search(r'content=["\']([^"\']+)', m.group(0))
        if href:
            found.append(href.group(1))
    out = []
    for u in found:
        u = u.strip()
        if u.startswith("//"):
            u = "https:" + u
        elif u.startswith("/"):
            u = f"https://{domain}{u}"
        elif not u.startswith("http"):
            u = f"{base}/{u}"
        out.append(u)
    return out


def chip(im):
    """Fit logo on a white rounded 256x256 chip (transparent corners)."""
    im = im.convert("RGBA")
    w, h = im.size
    pad = 40
    scale = min((256 - 2 * pad) / w, (256 - 2 * pad) / h)
    im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)

    canvas = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    white = Image.new("RGBA", (256, 256), (255, 255, 255, 255))
    mask = Image.new("L", (256, 256), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 255, 255], 56, fill=255)
    canvas.paste(white, (0, 0), mask)
    canvas.alpha_composite(im, ((256 - im.size[0]) // 2, (256 - im.size[1]) // 2))
    return canvas


# ─── CoinGecko fallback: official exchange artwork when the exchange's own
#     site is unreachable / WAF-blocked (binance, gate, htx, ...). ──────────
CG_ALIASES = {
    "abantether": ["abantehter", "abantether", "abant ether"],
    "arzplus": ["arzplus", "arz plus", "arz"],
    "binance": ["binance"],
    "bingx": ["bingx", "bing x"],
    "bit24": ["bit24", "bit 24"],
    "bitbarg": ["bitbarg"],
    "bitpin": ["bitpin"],
    "bitunix": ["bitunix"],
    "bybit": ["bybit"],
    "coinex": ["coinex", "coin ex"],
    "gateio": ["gate-io", "gate", "gate.io"],
    "htx": ["htx", "huobi"],
    "lbank": ["lbank", "l bank"],
    "mexc": ["mexc", "mxc"],
    "nobitex": ["nobitex", "nobitex exchange"],
    "okexchange": ["okx", "okex", "ok coin", "okcoin"],
    "ramzinex": ["ramzinex"],
    "rastin": ["rastin", "rastin exchange"],
    "toobit": ["toobit"],
}

_CG_CACHE = {}


def load_cg_images():
    """{alias-key: [image urls (large first)]} from CoinGecko /exchanges."""
    if _CG_CACHE:
        return _CG_CACHE[0] if isinstance(_CG_CACHE[0], dict) else {}
    out = {}
    try:
        for page in (1, 2, 3):
            url = f"https://api.coingecko.com/api/v3/exchanges?per_page=250&page={page}"
            if page > 1:
                time.sleep(1.5)
            try:
                raw, _ = http_get(url, timeout=15)
                data = json.loads(raw)
            except Exception:
                break
            if not isinstance(data, list) or not data:
                break
            for e in data:
                img = e.get("image") or ""
                if not img:
                    continue
                urls = [img.replace("/small/", "/large/"), img]
                for key in (e.get("id", ""), e.get("name", "")):
                    k = re.sub(r"[^a-z0-9]", "", (key or "").lower())
                    if k:
                        out.setdefault(k, urls)
            if page == 1:
                print(f"  [cg] loaded {len(data)} exchanges (page 1)")
    except Exception as exc:
        print(f"  [cg] exchange list failed: {exc}")
    _CG_CACHE[0] = out
    return out


def cg_urls_for(eid):
    cg = load_cg_images()
    if not cg:
        return []
    urls = []
    for alias in CG_ALIASES.get(eid, [eid]):
        k = re.sub(r"[^a-z0-9]", "", alias.lower())
        if k in cg:
            urls += cg[k]
    return urls


def fetch_best(eid):
    urls = []
    for d in DOMAINS[eid]:
        urls += list(candidates_for(d))
    urls += [u for d in DOMAINS[eid] for u in discover_from_html(d)]

    seen, best, best_src, best_sc = set(), None, None, -1
    for u in urls:
        if u in seen:
            continue
        seen.add(u)
        try:
            data, _ = http_get(u, timeout=6)
            im = open_image(data)
        except Exception:
            continue
        if not is_usable(im):
            continue
        sc = score(im)
        if sc > best_sc:
            best, best_src, best_sc = im, u, sc
    if best is not None:
        return best, best_src, best_sc

    # Phase 2: CoinGecko exchange artwork (official, rehosted) for
    # exchanges whose own site is WAF-blocked or unreachable here.
    for u in cg_urls_for(eid):
        if u in seen:
            continue
        seen.add(u)
        try:
            data, _ = http_get(u, timeout=8)
            im = open_image(data)
        except Exception:
            continue
        if not is_usable(im):
            continue
        sc = score(im)
        if sc > best_sc:
            best, best_src, best_sc = im, f"cg:{u}", sc
    return best, best_src, best_sc


def main():
    force = "--force" in sys.argv
    only = None
    for a in sys.argv:
        if a.startswith("--only"):
            only = a.split("=", 1)[1].split(",") if "=" in a else None
    if only is None:
        for i, a in enumerate(sys.argv):
            if a == "--only" and i + 1 < len(sys.argv):
                only = sys.argv[i + 1].split(",")

    ids = list(DOMAINS)
    if only:
        ids = [i for i in ids if i in only]

    ok, fail = [], []
    for eid in ids:
        path = os.path.join(LOGO_DIR, f"{eid}.png")
        if not force and not looks_placeholder(path):
            print(f"  = {eid}: already real, skipping")
            continue
        im, src, sc = fetch_best(eid)
        if im is None:
            print(f"  ✗ {eid}: NO official icon found")
            fail.append(eid)
            continue
        chip(im).save(path)
        print(f"  ✓ {eid}: {src}  ({im.size[0]}x{im.size[1]}, score {sc})")
        ok.append(eid)

    print(f"\nreplaced: {len(ok)}  failed: {len(fail)}" + (f"  -> {fail}" if fail else ""))
    return 1 if (fail and not ok) else 0


if __name__ == "__main__":
    sys.exit(main())
