"""Tests for SEO, AEO, GEO architecture, JSON-LD schemas, sitemaps, and quantum splash screen."""

import json
from pathlib import Path
import pytest
from httpx import AsyncClient, ASGITransport

from api.app import app

BASE_DIR = Path(__file__).resolve().parent.parent.parent


@pytest.mark.asyncio
async def test_seo_status_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/seo/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "operational"
        assert data["aeo_readiness"] == "100%"
        assert data["geo_readiness"] == "100%"
        assert "Organization" in data["active_schemas"]
        assert "FinancialService" in data["active_schemas"]
        assert "SoftwareApplication" in data["active_schemas"]
        assert "FAQPage" in data["active_schemas"]
        assert data["affiliate_program"]["commission_rate"] == "15%"
        assert data["performance_invariants"]["sharpe_ratio"] == 12.82
        assert data["performance_invariants"]["supported_exchanges"] == 18


@pytest.mark.asyncio
async def test_seo_aeo_geo_schema_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/seo/aeo-geo-schema")
        assert resp.status_code == 200
        graph = resp.json().get("@graph", [])
        types = [item["@type"] for item in graph]
        assert "Organization" in types
        assert "FinancialService" in types
        assert "SoftwareApplication" in types


@pytest.mark.asyncio
async def test_seo_faq_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/seo/faq")
        assert resp.status_code == 200
        faqs = resp.json()
        assert len(faqs) >= 4
        all_text = " ".join(f"{item['question']} {item['answer']}" for item in faqs)
        assert "18" in all_text
        assert "12.82" in all_text
        assert "۱۵٪" in all_text or "15%" in all_text
        assert "TRC20" in all_text


@pytest.mark.asyncio
async def test_sitemaps_and_robots():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Robots.txt
        resp_robots = await client.get("/robots.txt")
        assert resp_robots.status_code == 200
        assert "sitemap.xml" in resp_robots.text

        # Global sitemap
        resp_sitemap = await client.get("/sitemap.xml")
        assert resp_sitemap.status_code == 200
        assert "/affiliate" in resp_sitemap.text

        # Iran sitemap direct endpoint
        resp_sitemap_ir = await client.get("/sitemap.ir.xml")
        assert resp_sitemap_ir.status_code == 200
        assert "/affiliate" in resp_sitemap_ir.text
        assert "ibo-ts.ir" in resp_sitemap_ir.text

        # Header host-based sitemap routing
        resp_host_ir = await client.get("/sitemap.xml", headers={"host": "ibo-ts.ir"})
        assert resp_host_ir.status_code == 200
        assert "ibo-ts.ir" in resp_host_ir.text


def test_frontend_index_splash_and_schemas():
    index_files = [
        BASE_DIR / "frontend" / "index.html",
        BASE_DIR / "backend" / "static" / "index.html",
        BASE_DIR / "backend" / "static" / "dist" / "index.html",
    ]
    for idx_file in index_files:
        if not idx_file.exists():
            continue
        content = idx_file.read_text(encoding="utf-8")
        # Splash preloader assertions
        assert "id=\"app-splash\"" in content
        assert "window.__hideAppSplash" in content
        assert "app-splash-styles" in content
        assert "18 EXCHANGES" in content
        assert "SHARPE: 12.82" in content

        # SEO / AEO / GEO assertions
        assert "geo.region" in content
        assert "FinancialService" in content
        assert "Affiliate Compensation & Trading Tiers" in content
        assert "FAQPage" in content
        assert "12.82" in content
        assert "BreadcrumbList" in content
