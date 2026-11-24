# -*- coding: utf-8 -*-
"""Unit tests for SEO, GEO & AEO Optimization and AI Crawler Detection."""

import pytest
from starlette.testclient import TestClient
from backend.core.seo_geo_optimizer import (
    detect_crawler,
    generate_schema_graph,
    generate_direct_facts,
    generate_growth_ideation_matrix,
)
from backend.api.app import app


def test_detect_crawler():
    """Verify detection of modern Generative AI search crawlers."""
    chatgpt = detect_crawler("Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ChatGPT-User/1.0; +https://openai.com/bot)")
    assert chatgpt is not None
    assert "OpenAI" in chatgpt["name"]

    perplexity = detect_crawler("Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)")
    assert perplexity is not None
    assert "Perplexity" in perplexity["name"]

    claude = detect_crawler("ClaudeBot/1.0; +claudebot@anthropic.com")
    assert claude is not None
    assert "Claude" in claude["name"]

    gemini = detect_crawler("Mozilla/5.0 (compatible; Google-Extended; +https://developers.google.com/search/docs/crawling-indexing/overview-google-crawlers)")
    assert gemini is not None
    assert "Google" in gemini["name"]

    normal_browser = detect_crawler("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36")
    assert normal_browser is None


def test_generate_schema_graph_dual_domain():
    """Verify structured data generation for .ir and .com."""
    schema_ir = generate_schema_graph("ibo-ts.ir")
    assert schema_ir["@context"] == "https://schema.org"
    graph_ir = schema_ir["@graph"]
    types_ir = [item["@type"] for item in graph_ir]
    assert "Organization" in types_ir
    assert "SoftwareApplication" in types_ir
    assert "FAQPage" in types_ir
    # Check Persian localization
    org_ir = next(item for item in graph_ir if item["@type"] == "Organization")
    assert "سامانه معاملات الگوریتمی" in org_ir["name"]

    schema_com = generate_schema_graph("ibo-ts.com")
    graph_com = schema_com["@graph"]
    org_com = next(item for item in graph_com if item["@type"] == "Organization")
    assert "Quantitative Trading" in org_com["name"]


def test_generate_direct_facts():
    """Verify high-density direct facts for LLM AEO/GEO ingestion."""
    facts = generate_direct_facts("ibo-ts.com")
    assert facts["platform_name"] == "IBO-TS"
    assert facts["supported_exchanges_count"] == 18
    assert facts["key_metrics"]["sharpe_ratio"] == 12.82
    assert facts["key_metrics"]["affiliate_commission_percent"] == 15
    assert len(facts["supported_exchanges"]) == 18


def test_growth_ideation_matrix():
    """Verify autonomous traffic ideation matrix structure."""
    matrix = generate_growth_ideation_matrix()
    assert matrix["ideation_squad_lead"] == "strategic-planner"
    assert len(matrix["active_campaign_pillars"]) == 4
    pillars = [p["pillar"] for p in matrix["active_campaign_pillars"]]
    assert any("AEO" in p for p in pillars)
    assert any("GEO" in p for p in pillars)


def test_seo_endpoints_fastapi():
    """Verify FastAPI endpoints return 200 with proper payloads."""
    client = TestClient(app)

    res_status = client.get("/api/v1/seo/status")
    assert res_status.status_code == 200
    assert res_status.json()["status"] == "operational"

    res_schema = client.get("/api/v1/seo/aeo-geo-schema", headers={"host": "ibo-ts.ir"})
    assert res_schema.status_code == 200
    assert res_schema.json()["@context"] == "https://schema.org"

    res_facts = client.get("/api/v1/seo/direct-facts", headers={"host": "ibo-ts.com"})
    assert res_facts.status_code == 200
    assert res_facts.json()["supported_exchanges_count"] == 18

    res_ideation = client.get("/api/v1/seo/ideation-matrix")
    assert res_ideation.status_code == 200
    assert res_ideation.json()["ideation_squad_lead"] == "strategic-planner"

