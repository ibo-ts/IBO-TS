#!/usr/bin/env bash
# One-shot (manual workflow) fetch of the official AbanTether logo.
# Runs on GitHub-hosted runners (US egress) where abantether.com/.ir is not looped.
set -euo pipefail

OUT="backend/static/assets/logos/abantether.png"
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cand=()
for home in https://abantether.com https://abantether.ir https://www.abantether.com https://www.abantether.ir; do
  html="$(curl -sL -m 25 -A "$UA" "$home/" || true)"
  [ -n "$html" ] || continue
  og="$(printf '%s' "$html" | grep -oE 'property="og:image"[[:space:]]+content="[^"]+"' | head -1 | sed -E 's/.*content="([^"]+)".*/\1/' || true)"
  [ -n "$og" ] && cand+=("$og")
  icon="$(printf '%s' "$html" | grep -oE '<link[^>]+rel="[^"]*icon[^"]*"[^>]+>' | head -1 | grep -oE 'href="[^"]+"' | sed -E 's/href="([^"]+)"/\1/' || true)"
  [ -n "$icon" ] && cand+=("$icon")
  cand+=("$home/favicon.ico" "$home/apple-touch-icon.png" "$home/favicon.png" "$home/apple-touch-icon.ico")
done

seen=" "
for u in "${cand[@]}"; do
  case "$seen" in *" $u "*) continue ;; esac
  seen="$seen$u "
  curl -sL -m 20 -A "$UA" -o "$TMP/img" "$u" || true
  [ -s "$TMP/img" ] || continue
  if python3 - "$TMP/img" "$TMP/out.png" <<'PY'
import sys
from PIL import Image
im = Image.open(sys.argv[1])
im.load()
w, h = im.size
if w < 48 or h < 48:
    raise SystemExit(1)
im = im.convert("RGBA")
im.thumbnail((256, 256), Image.LANCZOS)
im.save(sys.argv[2], "PNG")
PY
  then
    mkdir -p "$(dirname "$OUT")"
    cp "$TMP/out.png" "$OUT"
    echo "SAVED from $u"
    exit 0
  fi
done

echo "NO LOGO FOUND"
exit 1
