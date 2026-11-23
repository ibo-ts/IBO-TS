# -*- coding: utf-8 -*-
"""IBO-TS Canonical Branding Assets Manager.

Single source of truth for all branding visual assets across:
- Web App (Favicon, Header Logo, Nav Icon)
- PWA (Manifest Icons, Apple Touch Icons, Service Worker notification icons)
- Android App (Launcher mipmaps, splash screen, in-app assets)
- Email Templates (Dual-Domain transactional headers, logo SVG/PNG)
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Base repo path
REPO_ROOT = Path(__file__).resolve().parent.parent

# Canonical Master Brand Assets (Single Source of Truth)
CANONICAL_MASTER_HIGH_RES = REPO_ROOT / "backend" / "static" / "assets" / "icons" / "icon-512.png"
CANONICAL_MASTER_TRANSPARENT = REPO_ROOT / "backend" / "static" / "assets" / "ibots_logo_transparent.png"
CANONICAL_MASTER_SVG = REPO_ROOT / "backend" / "static" / "email" / "logo.svg"

# Target Assets Registry with required dimensions (width, height)
TARGET_REGISTRY: Dict[str, Dict] = {
    # 1. Web & PWA
    "web_favicon": {
        "path": REPO_ROOT / "backend" / "static" / "favicon.ico",
        "description": "Standard browser favicon",
        "size": (32, 32),
        "source": "transparent",
    },
    "pwa_icon_192": {
        "path": REPO_ROOT / "backend" / "static" / "assets" / "icons" / "icon-192.png",
        "description": "PWA Manifest medium icon & Service Worker push icon",
        "size": (192, 192),
        "source": "high_res",
    },
    "pwa_icon_512": {
        "path": REPO_ROOT / "backend" / "static" / "assets" / "icons" / "icon-512.png",
        "description": "PWA Manifest high-resolution splash icon",
        "size": (512, 512),
        "source": "high_res",
    },
    "web_transparent_logo": {
        "path": REPO_ROOT / "backend" / "static" / "assets" / "ibots_logo_transparent.png",
        "description": "Web navigation & UI transparent header logo",
        "size": (256, 256),
        "source": "transparent",
    },
    # 2. Transactional Email Headers
    "email_logo_png": {
        "path": REPO_ROOT / "backend" / "static" / "email" / "logo.png",
        "description": "Transactional email header logo (PNG fallback)",
        "size": (96, 96),
        "source": "transparent",
    },
    "email_logo_svg": {
        "path": REPO_ROOT / "backend" / "static" / "email" / "logo.svg",
        "description": "Transactional email header vector logo",
        "size": None,
        "source": "svg",
    },
    # 3. Android WebView Application
    "android_asset_logo": {
        "path": REPO_ROOT / "android" / "app" / "src" / "main" / "assets" / "ibo_logo.png",
        "description": "Android app local assets logo (offline fallback)",
        "size": (256, 256),
        "source": "transparent",
    },
    "android_mipmap_mdpi": {
        "path": REPO_ROOT / "android" / "app" / "src" / "main" / "res" / "mipmap-mdpi" / "ic_launcher.png",
        "description": "Android Launcher icon (MDPI)",
        "size": (48, 48),
        "source": "high_res",
    },
    "android_mipmap_hdpi": {
        "path": REPO_ROOT / "android" / "app" / "src" / "main" / "res" / "mipmap-hdpi" / "ic_launcher.png",
        "description": "Android Launcher icon (HDPI)",
        "size": (72, 72),
        "source": "high_res",
    },
    "android_mipmap_xhdpi": {
        "path": REPO_ROOT / "android" / "app" / "src" / "main" / "res" / "mipmap-xhdpi" / "ic_launcher.png",
        "description": "Android Launcher icon (XHDPI)",
        "size": (96, 96),
        "source": "high_res",
    },
    "android_mipmap_xxhdpi": {
        "path": REPO_ROOT / "android" / "app" / "src" / "main" / "res" / "mipmap-xxhdpi" / "ic_launcher.png",
        "description": "Android Launcher icon (XXHDPI)",
        "size": (144, 144),
        "source": "high_res",
    },
    "android_mipmap_xxxhdpi": {
        "path": REPO_ROOT / "android" / "app" / "src" / "main" / "res" / "mipmap-xxxhdpi" / "ic_launcher.png",
        "description": "Android Launcher icon (XXXHDPI)",
        "size": (192, 192),
        "source": "high_res",
    },
}


def verify_branding_assets() -> Dict[str, bool]:
    """Verify presence and validity of all registered branding assets."""
    from PIL import Image

    results = {}
    print("=" * 60)
    print("IBO-TS BRANDING ASSETS VERIFICATION")
    print("=" * 60)

    all_ok = True
    for key, spec in TARGET_REGISTRY.items():
        p: Path = spec["path"]
        desc: str = spec["description"]
        expected_size = spec["size"]

        if not p.exists():
            print(f"❌ [MISSING] {key} ({desc}): File does not exist at {p}")
            results[key] = False
            all_ok = False
            continue

        size_bytes = p.stat().st_size
        if size_bytes == 0:
            print(f"❌ [EMPTY] {key} ({desc}): File is 0 bytes at {p}")
            results[key] = False
            all_ok = False
            continue

        if expected_size and p.suffix.lower() == ".png":
            try:
                with Image.open(p) as img:
                    actual_size = img.size
                    if actual_size == expected_size:
                        print(f"✅ [OK] {key}: {actual_size[0]}x{actual_size[1]} ({size_bytes:,} bytes)")
                        results[key] = True
                    else:
                        print(f"⚠️ [SIZE MISMATCH] {key}: Expected {expected_size}, got {actual_size}")
                        results[key] = False
                        all_ok = False
            except Exception as e:
                print(f"❌ [CORRUPT] {key}: {e}")
                results[key] = False
                all_ok = False
        else:
            print(f"✅ [OK] {key}: {p.name} ({size_bytes:,} bytes)")
            results[key] = True

    print("=" * 60)
    print(f"Branding Status: {'ALL GREEN' if all_ok else 'SOME ASSETS REQUIRE ATTENTION'}")
    return results


def sync_and_generate_assets() -> None:
    """Generate or update missing derivative assets from canonical masters."""
    from PIL import Image

    print("\nSynchronizing and regenerating derivative branding assets...")
    if not CANONICAL_MASTER_HIGH_RES.exists():
        raise FileNotFoundError(f"Canonical master high-res missing: {CANONICAL_MASTER_HIGH_RES}")
    if not CANONICAL_MASTER_TRANSPARENT.exists():
        raise FileNotFoundError(f"Canonical master transparent missing: {CANONICAL_MASTER_TRANSPARENT}")

    with Image.open(CANONICAL_MASTER_HIGH_RES) as master_hr, Image.open(CANONICAL_MASTER_TRANSPARENT) as master_tr:
        for key, spec in TARGET_REGISTRY.items():
            p: Path = spec["path"]
            expected_size = spec["size"]
            source_type = spec["source"]

            # Ensure parent directory exists
            p.parent.mkdir(parents=True, exist_ok=True)

            if p.suffix.lower() == ".png" and expected_size:
                src_img = master_hr if source_type == "high_res" else master_tr
                resized = src_img.resize(expected_size, Image.Resampling.LANCZOS)
                resized.save(p, "PNG", optimize=True)
                print(f"  Generated: {p.relative_to(REPO_ROOT)} ({expected_size[0]}x{expected_size[1]})")

            elif p.suffix.lower() == ".ico":
                ico_img = master_tr.resize((32, 32), Image.Resampling.LANCZOS)
                ico_img.save(p, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
                print(f"  Generated Favicon: {p.relative_to(REPO_ROOT)}")

    print("Branding asset generation complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IBO-TS Branding Assets Manager")
    parser.add_argument("--sync", action="store_true", help="Sync/generate derivative assets from master logos")
    args = parser.parse_args()

    if args.sync:
        sync_and_generate_assets()
    verify_branding_assets()
