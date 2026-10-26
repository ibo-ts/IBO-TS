#!/usr/bin/env python3
"""Fail CI when static pages lose valid JSON-LD or required SEO/AEO metadata."""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
STATIC = ROOT / "backend" / "static"
LD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.S | re.I,
)

errors = []
types = set()

for page in sorted(STATIC.rglob("*.html")):
    html = page.read_text(encoding="utf-8", errors="ignore")
    for index, match in enumerate(LD_RE.finditer(html), 1):
        try:
            payload = json.loads(match.group(1))
        except Exception as exc:
            errors.append(f"{page.relative_to(ROOT)}: JSON-LD block {index} is invalid: {exc}")
            continue
        nodes = payload.get("@graph", [payload])
        for node in nodes:
            node_type = node.get("@type")
            if isinstance(node_type, list):
                types.update(node_type)
            elif node_type:
                types.add(node_type)

index_html = (STATIC / "index.html").read_text(encoding="utf-8")
required_markers = {
    "<title>": "page title",
    'name="description"': "meta description",
    'rel="canonical"': "canonical link",
    'property="og:title"': "og:title",
    'property="og:description"': "og:description",
    'property="og:image"': "og:image",
}
for marker, label in required_markers.items():
    if marker not in index_html:
        errors.append(f"backend/static/index.html is missing {label} ({marker})")

for required_type in ("Organization", "WebSite", "SoftwareApplication", "FAQPage", "Article"):
    if required_type not in types:
        errors.append(f"index.html structured data is missing schema type {required_type}")

if errors:
    print("SEO checks failed:")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

print(f"SEO checks passed ({len(types)} schema types across {len(list(STATIC.rglob('*.html')))} pages)")
