#!/usr/bin/env bash
set -Eeuo pipefail

if command -v cloudflared >/dev/null 2>&1; then
  cloudflared --version
  exit 0
fi

if ! command -v apt-get >/dev/null 2>&1; then
  echo "ERROR: This installer currently supports Debian/Ubuntu Codespaces images only." >&2
  exit 1
fi
if ! command -v sudo >/dev/null 2>&1; then
  echo "ERROR: sudo is required to install the official Cloudflare package." >&2
  exit 1
fi

sudo mkdir -p --mode=0755 /usr/share/keyrings
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg |
  sudo tee /usr/share/keyrings/cloudflare-main.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main" |
  sudo tee /etc/apt/sources.list.d/cloudflared.list >/dev/null
sudo apt-get update
sudo apt-get install -y cloudflared
cloudflared --version
