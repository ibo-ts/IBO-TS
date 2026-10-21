#!/usr/bin/env bash
# One-shot (manual workflow) fetch of the official AbanTether logo.
# Tries the live sites first (they geo-loop from some networks), then Wayback Machine.
set -euo pipefail

OUT="backend/static/assets/logos/abantether.png"
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

validate_save() {  # $1=file  $2=source-url
  python3 - "$1" "$2" "$OUT" <<'PY'
import sys
from PIL import Image
src, label, out = sys.argv[1], sys.argv[2], sys.argv[3]
im = Image.open(src)
im.load()
w, h = im.size
if w < 48 or h < 48:
    raise SystemExit(1)
im = im.convert("RGBA")
im.thumbnail((256, 256), Image.LANCZOS)
im.save(out, "PNG")
print(f"SAVED from {label} ({w}x{h})")
PY
}

cand=()
# Telegram public pages expose the official channel avatar as og:image (works from datacenter IPs).
for tg in abantether abantether_official abantether_ir abantethercom abanterhr; do
  html="$(curl -sL -m 15 -A "$UA" "https://t.me/${tg}" || true)"
  og="$(printf '%s' "$html" | grep -oE 'property="og:image"[[:space:]]+content="[^"]+"' | head -1 | sed -E 's/.*content="([^"]+)".*/\1/' || true)"
  [ -n "$og" ] && cand+=("$og")
done
for home in https://abantether.com https://abantether.ir https://www.abantether.com https://www.abantether.ir; do
  html="$(curl -sL -m 25 -A "$UA" "$home/" || true)"
  [ -n "$html" ] || continue
  og="$(printf '%s' "$html" | grep -oE 'property="og:image"[[:space:]]+content="[^"]+"' | head -1 | sed -E 's/.*content="([^"]+)".*/\1/' || true)"
  [ -n "$og" ] && cand+=("$og")
  icon="$(printf '%s' "$html" | grep -oE '<link[^>]+rel="[^"]*icon[^"]*"[^>]+>' | head -1 | grep -oE 'href="[^"]+"' | sed -E 's/href="([^"]+)"/\1/' || true)"
  [ -n "$icon" ] && cand+=("$icon")
  cand+=("$home/favicon.ico" "$home/apple-touch-icon.png" "$home/favicon.png")
done

seen=" "
for u in "${cand[@]}"; do
  case "$seen" in *" $u "*) continue ;; esac
  seen="$seen$u "
  curl -sL -m 20 -A "$UA" -o "$TMP/img" "$u" || true
  [ -s "$TMP/img" ] || continue
  if validate_save "$TMP/img" "$u"; then
    exit 0
  fi
done

# ── Wayback Machine (works from unrestricted egress) ──────────────────────
python3 - "$OUT" <<'PY'
import json, sys, urllib.request
from PIL import Image
import io, os

out = sys.argv[1]
UA = {"User-Agent": "ibo-ts-logo-fetch/1.0"}
candidates = []
for dom in ("abantether.com", "abantether.ir"):
    url = ("http://web.archive.org/cdx/search/cdx?url=" + dom +
           "&matchType=domain&filter=mimetype:image/.*&collapse=urlkey"
           "&limit=120&fl=original,timestamp,statuscode")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            rows = [ln.split(" ") for ln in r.read().decode().splitlines() if ln.strip()]
    except Exception as e:
        print(f"cdx error {dom}: {e}")
        rows = []
    print(f"cdx {dom}: {len(rows)} rows")
    for parts in rows:
        if len(parts) < 3 or parts[2] != "200":
            continue
        original, ts = parts[0], parts[1]
        low = original.lower()
        score = 0
        if "logo" in low: score += 3
        if "icon" in low: score += 2
        if "favicon" in low: score += 2
        if low.endswith((".png", ".webp", ".jpg", ".jpeg", ".svg", ".ico")): score += 1
        if score:
            candidates.append((score, ts, original))

candidates.sort(reverse=True)
for score, ts, original in candidates[:25]:
    snap = f"https://web.archive.org/web/{ts}im_/{original}"
    try:
        with urllib.request.urlopen(urllib.request.Request(snap, headers=UA), timeout=30) as r:
            data = r.read()
        im = Image.open(io.BytesIO(data))
        im.load()
        w, h = im.size
        if w < 48 or h < 48:
            continue
        im = im.convert("RGBA")
        im.thumbnail((256, 256), Image.LANCZOS)
        im.save(out, "PNG")
        print(f"SAVED from wayback {original} ({w}x{h})")
        sys.exit(0)
    except Exception:
        continue

print("NO LOGO FOUND")
sys.exit(1)
PY
