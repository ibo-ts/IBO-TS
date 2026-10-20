#!/usr/bin/env python3
"""Bitunix daily market scan -> official per-symbol logo library.

Discovers ALL spot + futures markets of Bitunix via the free public API
(no API key), resolves a logo for every unique base asset and stores it in
backend/static/assets/symbols/{base}.png (lowercase). Files are served at
/static/assets/symbols/ by nginx on the site and by the scanner itself, so
every UI, feed, history and push notification can render the market logo
next to its name.

Resolver chain (first hit wins):
  1. Bitunix spot coin_pair list baseIcon  (official artwork, img.bitunix.com)
  2. img.bitunix.com/config/coin/{BASE}.png
  3. CoinCap icon CDN  assets.coincap.io/assets/icons/{base}@2x.png
     (with 1000-prefix stripped for 1000PEPE-style futures bases)
  4. Deterministic letter-monogram chip (always succeeds)

Downloads are idempotent: existing local files are never re-fetched unless
--force. A manifest.json records symbol -> {file, source, fetched_at}.

Run once : python3 tools/sync_symbol_logos.py
Loop 24h : python3 tools/sync_symbol_logos.py --loop --interval 86400
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import threading
import time
from datetime import datetime, timezone

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYMBOL_DIR = os.path.join(ROOT, "backend", "static", "assets", "symbols")
MANIFEST = os.path.join(SYMBOL_DIR, "manifest.json")
FONT_PATH = os.path.join(ROOT, "tools", "fonts", "Vazirmatn-Bold.ttf")

FUT_PAIRS = "https://fapi.bitunix.com/api/v1/futures/market/trading_pairs"
SPOT_PAIRS = "https://openapi.bitunix.com/api/spot/v1/common/coin_pair/list"
COINCDN = "https://img.bitunix.com/config/coin/{base}.png"
COINCAP = "https://assets.coincap.io/assets/icons/{base}@2x.png"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
QUOTE_SUFFIXES = ("USDT", "USDC", "USD", "BUSD", "USDD", "TRY", "EUR")


def log(msg):
    print(f"[symbols {datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


_TLS = threading.local()


def session():
    s = getattr(_TLS, "sess", None)
    if s is not None:
        return s
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept": "*/*"})
    from urllib3.util.retry import Retry
    from requests.adapters import HTTPAdapter
    r = Retry(total=2, connect=0, read=0, status=2, backoff_factor=0.4,
              backoff_max=4, status_forcelist=[429, 500, 502, 503, 504],
              allowed_methods=["GET"], respect_retry_after_header=True)
    h = HTTPAdapter(max_retries=r, pool_maxsize=16)
    s.mount("https://", h)
    s.mount("http://", h)
    _TLS.sess = s
    return s


# Flaky-CDN guard: after repeated connect failures to one host in a run we
# stop waiting on it (remaining bases fall back to monograms; the next
# 24h cycle retries them for real).
_HOST_FAILS: dict = {}
_HOST_BLOCKED: set = set()
_HOST_LOCK = threading.Lock()


def _host_of(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url).netloc


def _note_host_failure(url: str) -> bool:
    """-> True if host should now be skipped."""
    h = _host_of(url)
    with _HOST_LOCK:
        _HOST_FAILS[h] = _HOST_FAILS.get(h, 0) + 1
        if _HOST_FAILS[h] >= 3:
            _HOST_BLOCKED.add(h)
            log(f"WARN host {_HOST_FAILS[h]}x connect-fail -> skip rest of run: {h}")
            return True
        return False


def _host_ok(url: str) -> bool:
    return _host_of(url) not in _HOST_BLOCKED


def fetch_json(sess, url, timeout=20):
    resp = sess.get(url, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def discover_markets(sess):
    """-> (bases:set[str], spot_icons:{BASE: url}, stats{spot,fut})"""
    bases, spot_icons, stats = set(), {}, {"spot": 0, "futures": 0}
    try:
        data = fetch_json(sess, SPOT_PAIRS)
        pairs = data.get("data") or []
        stats["spot"] = len(pairs)
        for p in pairs:
            base = (p.get("base") or "").strip().upper()
            if not base:
                continue
            bases.add(base)
            ic = (p.get("baseIcon") or "").strip()
            if ic.startswith("http") and base not in spot_icons:
                spot_icons[base] = ic
            # Quote assets (USDT/USDC/...) are rendered right next to the
            # pair in the UI too -> keep their official icons as well.
            quote = (p.get("quote") or "").strip().upper()
            if quote:
                bases.add(quote)
                qic = (p.get("quoteIcon") or "").strip()
                if qic.startswith("http") and quote not in spot_icons:
                    spot_icons[quote] = qic
        log(f"spot markets: {len(pairs)} pairs, {len(bases)} bases, "
            f"{len(spot_icons)} official icons")
    except Exception as exc:
        log(f"WARN spot discovery failed: {exc}")
    try:
        data = fetch_json(sess, FUT_PAIRS)
        pairs = data.get("data") or []
        stats["futures"] = len(pairs)
        for p in pairs:
            base = (p.get("base") or "").strip().upper()
            if base:
                bases.add(base)
        log(f"futures markets: {len(pairs)} pairs, union bases: {len(bases)}")
    except Exception as exc:
        log(f"WARN futures discovery failed: {exc}")
    if not bases:
        raise RuntimeError("no markets discovered from Bitunix (both sources failed)")
    return bases, spot_icons, stats


def strip_quote(base: str) -> str:
    b = base
    for q in QUOTE_SUFFIXES:
        if b.endswith(q) and len(b) > len(q):
            b = b[: -len(q)]
            break
    return b


def usable_image(im):
    if im is None:
        return False
    w, h = im.size
    if min(w, h) < 32:
        return False
    return 0.4 <= (w / h) <= 2.5


def load_image(sess, url, timeout=8):
    if not _host_ok(url):
        return None
    try:
        resp = sess.get(url, timeout=timeout)
        if resp.status_code != 200 or not resp.content:
            return None
        im = Image.open(io.BytesIO(resp.content))
        im.load()
        return im if usable_image(im) else None
    except (requests.exceptions.ConnectionError,
            requests.exceptions.Timeout) as exc:
        _note_host_failure(url)
        return None
    except Exception:
        return None


def normalize(im):
    """Resize to at most 192px longest side, RGBA PNG."""
    im = im.convert("RGBA")
    w, h = im.size
    scale = min(1.0, 192.0 / max(w, h))
    if scale < 1.0:
        im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))),
                       Image.LANCZOS)
    return im


def monogram(base: str) -> Image.Image:
    """Deterministic letter chip for assets with no available artwork."""
    letters = re.sub(r"[^A-Z0-9]", "", strip_quote(base).upper()) or "??"
    letters = letters[:4]
    hue = int(hashlib.md5(base.encode()).hexdigest()[:6], 16) % 360
    import colorsys
    r, g, b = colorsys.hls_to_rgb(hue / 360.0, 0.46, 0.62)
    fill = (int(r * 255), int(g * 255), int(b * 255), 255)
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([4, 4, 251, 251], fill=fill,
              outline=(255, 255, 255, 210), width=6)
    size = {1: 140, 2: 112, 3: 92, 4: 74}.get(len(letters), 74)
    try:
        font = ImageFont.truetype(FONT_PATH, size)
    except Exception:
        font = ImageFont.load_default()
    box = d.textbbox((0, 0), letters, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text(((256 - tw) / 2 - box[0], (256 - th) / 2 - box[1]), letters,
           font=font, fill=(255, 255, 255, 255))
    return img


def resolve_and_save(sess, base, spot_icons, force=False, dry_run=False,
                     prev_entry=None):
    """-> (path, source) or (None, reason)"""
    target = os.path.join(SYMBOL_DIR, f"{base.lower()}.png")
    if os.path.exists(target) and not force:
        # Monogram stand-ins are upgraded to real artwork on later cycles
        # (flaky CDN / temporarily blocked host during an earlier run).
        # Legacy files written before manifest tracking get classified here.
        src0 = (prev_entry or {}).get("source")
        retry = src0 == "monogram"
        if not retry and src0 in (None, "?", ""):
            try:
                im0 = Image.open(target).convert("RGBA")
                if im0.tobytes() == normalize(monogram(base)).tobytes():
                    retry = True
            except Exception:
                pass
        if not retry:
            return target, "cached"

    cands = []
    if base in spot_icons:
        cands.append(("bitunix-spot", spot_icons[base], 12))
    cb = base.lower()
    # CoinCap answers 404 instantly -> cheap probe for futures-only bases;
    # the Bitunix coin CDN hangs/fails often -> short timeout, last resort.
    cands.append(("coincap", COINCAP.format(base=cb), 6))
    if cb.startswith("1000") and len(cb) > 5:
        cands.append(("coincap", COINCAP.format(base=cb[4:]), 6))
    cands.append(("bitunix-coin", COINCDN.format(base=base), 4))

    im, src = None, None
    for name, url, tmo in cands:
        im = load_image(sess, url, timeout=tmo)
        if im is not None:
            src = name
            break

    if im is None:
        im, src = monogram(base), "monogram"
        if (prev_entry or {}).get("source") == "monogram":
            src = "monogram"   # still unavailable this cycle

    if dry_run:
        return target, src
    os.makedirs(SYMBOL_DIR, exist_ok=True)
    normalize(im).save(target)
    return target, src


def load_manifest():
    try:
        with open(MANIFEST, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_manifest(manifest):
    manifest = dict(sorted(manifest.items()))
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)


def sync_once(force=False, dry_run=False, only=None):
    t0 = time.time()
    sess = session()
    bases, spot_icons, stats = discover_markets(sess)
    if only:
        only = {o.strip().upper() for o in only}
        bases = {b for b in bases if b in only} or bases
        log(f"--only filter -> {len(bases)} bases")

    prev = load_manifest()
    manifest = dict(prev)
    fresh = cached = monos = 0
    src_count = {}
    failed = []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def work(base):
        try:
            path, src = resolve_and_save(session(), base, spot_icons,
                                         force=force, dry_run=dry_run,
                                         prev_entry=prev.get(base))
            return base, path, src, None
        except Exception as exc:
            return base, None, None, str(exc)

    from concurrent.futures import ThreadPoolExecutor, as_completed
    done = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(work, b) for b in sorted(bases)]
        for fut in as_completed(futs):
            base, path, src, err = fut.result()
            done += 1
            if err:
                failed.append(f"{base}: {err}")
                continue
            src_count[src] = src_count.get(src, 0) + 1
            if src == "cached":
                cached += 1
                entry = manifest.get(base) or {}
                entry.setdefault("file", os.path.basename(path))
                entry.setdefault("source", "?")
                entry.setdefault("fetched_at", "?")
                manifest[base] = entry
            else:
                fresh += 1
                if src == "monogram":
                    monos += 1
                manifest[base] = {
                    "file": os.path.basename(path),
                    "source": src,
                    "fetched_at": now,
                }
            if fresh and fresh % 100 == 0:
                log(f"  ... {done}/{len(bases)} ({fresh} new)")
            elif done % 300 == 0:
                log(f"  ... {done}/{len(bases)}")

    if not dry_run:
        save_manifest(manifest)

    missing = [b for b in bases
               if not os.path.exists(
                   os.path.join(SYMBOL_DIR, f"{b.lower()}.png"))]
    dur = time.time() - t0
    log(f"done in {dur:.1f}s | bases={len(bases)} new={fresh} "
        f"cached={cached} monogram={monos} sources={src_count} "
        f"missing={len(missing)}")
    if _HOST_BLOCKED:
        log(f"blocked hosts this run: {sorted(_HOST_BLOCKED)}")
    if failed:
        log(f"FAILURES ({len(failed)}): {failed[:8]}")
    return 0 if not missing and not failed else (1 if missing else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", action="store_true",
                    help="run forever at --interval (default 24h)")
    ap.add_argument("--interval", type=int, default=86400)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default=None)
    args = ap.parse_args()

    only = args.only.split(",") if args.only else None
    if not args.loop:
        return sync_once(force=args.force, dry_run=args.dry_run, only=only)

    while True:
        try:
            rc = sync_once(force=args.force, dry_run=args.dry_run, only=only)
            log(f"cycle rc={rc}; sleeping {args.interval}s")
        except Exception as exc:
            log(f"cycle ERROR: {exc}; sleeping {args.interval}s")
        time.sleep(args.interval)


if __name__ == "__main__":
    sys.exit(main())
