"""Hard SEO/GEO/AEO parity checks for both ibo-ts.com and ibo-ts.ir."""
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "backend" / "static"


def _parse_sitemap(path: Path):
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "x": "http://www.w3.org/1999/xhtml"}
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    urls = []
    for u in root.findall(".//sm:url", ns):
        loc = u.find("sm:loc", ns).text.strip()
        alts = {a.attrib.get("hreflang"): a.attrib.get("href") for a in u.findall("x:link", ns)}
        urls.append({"loc": loc, "alts": alts})
    return urls


def test_sitemaps_have_full_hreflang_and_parity():
    com = _parse_sitemap(STATIC / "sitemap.xml")
    ir = _parse_sitemap(STATIC / "sitemap.ir.xml")
    assert len(com) == len(ir) and len(com) >= 31
    com_paths = [u["loc"].replace("https://ibo-ts.com", "") for u in com]
    ir_paths = [u["loc"].replace("https://ibo-ts.ir", "") for u in ir]
    assert com_paths == ir_paths
    for item in com + ir:
        alts = item["alts"]
        assert alts.get("fa-IR", "").startswith("https://ibo-ts.ir/")
        assert alts.get("en", "").startswith("https://ibo-ts.com/")
        assert alts.get("x-default", "").startswith("https://ibo-ts.com/")
        path = item["loc"].replace("https://ibo-ts.com", "").replace("https://ibo-ts.ir", "")
        assert alts["fa-IR"].endswith(path)
        assert alts["en"].endswith(path)
        assert alts["x-default"].endswith(path)


def test_robots_and_llms_domain_parity():
    robots = (STATIC / "robots.txt").read_text(encoding="utf-8")
    assert "Sitemap: https://ibo-ts.com/sitemap.xml" in robots
    assert "Sitemap: https://ibo-ts.ir/sitemap.ir.xml" in robots
    for f in ["llms.txt", "llms-full.txt"]:
        txt = (STATIC / f).read_text(encoding="utf-8")
        assert "ibo-ts.com" in txt and "ibo-ts.ir" in txt


def test_index_and_dist_have_required_seo_tags():
    for f in ["index.html", "dist/index.html"]:
        html = (STATIC / f).read_text(encoding="utf-8")
        assert '<link id="seo-canonical" rel="canonical"' in html
        assert 'hreflang="fa-IR"' in html
        assert 'hreflang="en"' in html
        assert 'hreflang="x-default"' in html
        assert 'property="og:title"' in html
        assert 'property="og:description"' in html
        assert 'property="og:image"' in html
        assert 'twitter:card' in html
        assert 'application/ld+json' in html
        title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
        desc = re.search(r'<meta name="description" content="(.*?)"', html, re.S).group(1)
        assert 20 <= len(title) <= 70
        assert 50 <= len(desc) <= 170


def test_manifests_have_pwa_identity():
    for f in ["manifest.json", "manifest.en.json", "dist/manifest.en.json"]:
        m = json.loads((STATIC / f).read_text(encoding="utf-8"))
        assert m.get("id") == "/"
        assert m.get("start_url") == "/"
        assert m.get("scope") == "/"
        assert m.get("name")
        assert m.get("icons")
