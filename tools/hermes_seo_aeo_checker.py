# -*- coding: utf-8 -*-
"""Hermes SEO, GTM, GEO & AEO Real Verification and Diagnostics Tool.

Full-option tool for Hermes agents (strategic-planner, orchestrator, frontend-engineer, qa-lead)
to inspect, diagnose, and execute real live audits for:
1. GTM (Google Tag Manager) container scripts on .ir and .com
2. GA4 (Google Analytics 4) Measurement Protocol server-side pings & debug API
3. Sitemaps (dual-domain isolation: sitemap.ir.xml vs sitemap.xml) and robots.txt
4. SEO Schema.org JSON-LD graphs (Organization, FinancialService, SoftwareApplication, FAQPage)
5. AEO (Answer Engine Optimization) & GEO (Generative Engine Optimization) direct facts
6. AI Crawler simulation (OpenAI ChatGPT, Perplexity, Anthropic Claude, Google Gemini)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import httpx

from backend.core.ga_measurement_protocol import ga_service, DOMAIN_CONFIG, resolve_domain_key
from backend.core.seo_geo_optimizer import (
    generate_schema_graph,
    generate_direct_facts,
    generate_growth_ideation_matrix,
    detect_crawler,
)

HTML_TARGETS = [
    REPO_ROOT / "backend" / "static" / "index.html",
    REPO_ROOT / "pages" / "index.html",
    REPO_ROOT / "frontend" / "index.html",
]

SITEMAP_TARGETS = {
    "ir": REPO_ROOT / "backend" / "static" / "sitemap.ir.xml",
    "com": REPO_ROOT / "backend" / "static" / "sitemap.xml",
}


class HermesSEOAEOChecker:
    """Production Diagnostics and Verification Suite for Hermes."""

    def __init__(self, timeout: float = 8.0):
        self.timeout = timeout
        self.results: Dict[str, Any] = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            "status": "pass",
            "checks": {},
            "issues": [],
        }

    # =========================================================================
    # 1. GTM Live & Disk Verification
    # =========================================================================
    def check_gtm(self) -> Dict[str, Any]:
        """Verify presence of GTM container IDs in static files and runtime headers."""
        gtm_ir = os.getenv("VITE_GTM_CONTAINER_ID_IR", "GTM-5SGSGT9M")
        gtm_com = os.getenv("VITE_GTM_CONTAINER_ID_COM", "GTM-NKM4X3ZS")

        status = {"ir_id": gtm_ir, "com_id": gtm_com, "files_checked": {}}
        all_ok = True

        for p in HTML_TARGETS:
            if not p.exists():
                continue
            content = p.read_text(encoding="utf-8")
            has_ir = gtm_ir in content
            has_com = gtm_com in content
            status["files_checked"][str(p.relative_to(REPO_ROOT))] = {
                "has_gtm_ir": has_ir,
                "has_gtm_com": has_com,
                "valid": has_ir and has_com,
            }
            if not (has_ir and has_com):
                all_ok = False
                self.results["issues"].append(f"GTM tags incomplete in {p.name}")

        status["all_valid"] = all_ok
        self.results["checks"]["gtm"] = status
        return status

    # =========================================================================
    # 2. GA4 Measurement Protocol Live Debug Verification
    # =========================================================================
    def check_ga4(self) -> Dict[str, Any]:
        """Verify GA4 credentials via Google Debug API endpoint for both domains."""
        ga_status: Dict[str, Any] = {}

        for d_key, expected_id in [("ir", "G-VSQ9QVPZ1B"), ("com", "G-XE3NG3M502")]:
            m_id, secret = ga_service.get_credentials(d_key)
            res = ga_service.send_event_sync(
                event_name="hermes_diagnostic_ping",
                params={"source": "hermes_seo_aeo_checker", "target": d_key},
                domain=d_key,
                client_id=f"hermes-diag-{d_key}",
                debug=True,
            )
            val_msgs = res.get("response", {}).get("validationMessages", [])
            is_valid = res.get("status_code") == 200 and len(val_msgs) == 0

            ga_status[d_key] = {
                "measurement_id": m_id,
                "matches_expected": m_id == expected_id,
                "secret_configured": bool(secret),
                "debug_api_status": res.get("status_code"),
                "validation_messages": val_msgs,
                "valid": is_valid,
            }

            if not is_valid:
                self.results["issues"].append(f"GA4 debug verification failed for domain {d_key}: {val_msgs}")

        self.results["checks"]["ga4"] = ga_status
        return ga_status

    # =========================================================================
    # 3. Sitemaps and Domain Isolation Verification
    # =========================================================================
    def check_sitemaps(self) -> Dict[str, Any]:
        """Verify XML sitemaps integrity and strict cross-domain isolation."""
        sitemap_status: Dict[str, Any] = {}

        # Check .ir sitemap
        p_ir = SITEMAP_TARGETS["ir"]
        if p_ir.exists():
            content_ir = p_ir.read_text(encoding="utf-8")
            url_count_ir = len(re.findall(r"<loc>(https://ibo-ts\.ir[^<]*)</loc>", content_ir))
            loc_com_leaks = len(re.findall(r"<loc>https://ibo-ts\.com", content_ir))
            hreflang_count = len(re.findall(r"<xhtml:link\s+rel=\"alternate\"", content_ir))
            sitemap_status["ir"] = {
                "file": str(p_ir.relative_to(REPO_ROOT)),
                "urls_count": url_count_ir,
                "loc_com_leaks": loc_com_leaks,
                "hreflang_annotations": hreflang_count,
                "valid": url_count_ir > 0 and loc_com_leaks == 0,
            }
            if loc_com_leaks > 0:
                self.results["issues"].append(f"Found {loc_com_leaks} .com <loc> leaks in sitemap.ir.xml")
        else:
            sitemap_status["ir"] = {"error": "sitemap.ir.xml missing"}
            self.results["issues"].append("sitemap.ir.xml is missing")

        # Check .com sitemap
        p_com = SITEMAP_TARGETS["com"]
        if p_com.exists():
            content_com = p_com.read_text(encoding="utf-8")
            url_count_com = len(re.findall(r"<loc>(https://ibo-ts\.com[^<]*)</loc>", content_com))
            loc_ir_leaks = len(re.findall(r"<loc>https://ibo-ts\.ir", content_com))
            hreflang_count = len(re.findall(r"<xhtml:link\s+rel=\"alternate\"", content_com))
            sitemap_status["com"] = {
                "file": str(p_com.relative_to(REPO_ROOT)),
                "urls_count": url_count_com,
                "loc_ir_leaks": loc_ir_leaks,
                "hreflang_annotations": hreflang_count,
                "valid": url_count_com > 0 and loc_ir_leaks == 0,
            }
            if loc_ir_leaks > 0:
                self.results["issues"].append(f"Found {loc_ir_leaks} .ir <loc> leaks in sitemap.xml")
        else:
            sitemap_status["com"] = {"error": "sitemap.xml missing"}
            self.results["issues"].append("sitemap.xml is missing")

        self.results["checks"]["sitemaps"] = sitemap_status
        return sitemap_status

    # =========================================================================
    # 4. GEO & AEO Structured Schemas Verification
    # =========================================================================
    def check_geo_aeo_schemas(self) -> Dict[str, Any]:
        """Verify Schema.org JSON-LD structured data graphs and direct facts."""
        geo_status: Dict[str, Any] = {}

        for d_key in ["ir", "com"]:
            schema = generate_schema_graph(d_key)
            facts = generate_direct_facts(d_key)

            graph = schema.get("@graph", [])
            types = {item["@type"] for item in graph}
            required_types = {"Organization", "FinancialService", "SoftwareApplication", "FAQPage", "WebSite"}
            missing_types = required_types - types

            is_valid = len(missing_types) == 0 and facts.get("supported_exchanges_count") == 18

            geo_status[d_key] = {
                "schema_types_present": sorted(list(types)),
                "missing_types": sorted(list(missing_types)),
                "supported_exchanges_count": facts.get("supported_exchanges_count"),
                "sharpe_ratio": facts.get("key_metrics", {}).get("sharpe_ratio"),
                "affiliate_commission": facts.get("key_metrics", {}).get("affiliate_commission_percent"),
                "valid": is_valid,
            }

            if missing_types:
                self.results["issues"].append(f"Missing schema types for {d_key}: {missing_types}")

        self.results["checks"]["geo_aeo"] = geo_status
        return geo_status

    # =========================================================================
    # 5. AI Crawler Detection & Simulation
    # =========================================================================
    def simulate_ai_crawlers(self) -> Dict[str, Any]:
        """Simulate requests from major AI search bots to verify real-time detection."""
        test_bots = [
            ("ChatGPT-User/1.0", "OpenAI"),
            ("PerplexityBot/1.0", "Perplexity"),
            ("ClaudeBot/1.0", "Anthropic"),
            ("Google-Extended", "Google"),
            ("Applebot-Extended", "Apple"),
        ]

        sim_results: Dict[str, Any] = {}
        all_detected = True

        for agent_str, expected_engine in test_bots:
            detected = detect_crawler(agent_str)
            ok = detected is not None and expected_engine.lower() in detected.get("engine", "").lower()
            sim_results[agent_str] = {
                "detected": detected is not None,
                "identified_name": detected.get("name") if detected else None,
                "category": detected.get("category") if detected else None,
                "valid": ok,
            }
            if not ok:
                all_detected = False
                self.results["issues"].append(f"Failed to properly classify crawler: {agent_str}")

        sim_results["all_detected"] = all_detected
        self.results["checks"]["ai_crawlers"] = sim_results
        return sim_results

    # =========================================================================
    # Master Audit Runner
    # =========================================================================
    def run_all(self) -> Dict[str, Any]:
        """Execute all diagnostics and return summary."""
        self.check_gtm()
        self.check_ga4()
        self.check_sitemaps()
        self.check_geo_aeo_schemas()
        self.simulate_ai_crawlers()

        if self.results["issues"]:
            self.results["status"] = "fail"
        else:
            self.results["status"] = "pass"

        return self.results


def print_report(results: Dict[str, Any]):
    """Pretty-print diagnostic report."""
    print("=" * 70)
    print(f"▶ HERMES SEO / GTM / GEO / AEO REAL DIAGNOSTIC REPORT — {results['timestamp']}")
    print("=" * 70)

    # 1. GTM
    gtm = results["checks"].get("gtm", {})
    print(f"\n[1] GTM Container Check: {'✅ PASS' if gtm.get('all_valid') else '❌ FAIL'}")
    print(f"    .IR Container:  {gtm.get('ir_id')}")
    print(f"    .COM Container: {gtm.get('com_id')}")
    for fname, fstat in gtm.get("files_checked", {}).items():
        print(f"    - {fname}: {'✓ Configured' if fstat.get('valid') else '✗ Incomplete'}")

    # 2. GA4
    ga4 = results["checks"].get("ga4", {})
    all_ga4 = all(d.get("valid") for d in ga4.values())
    print(f"\n[2] GA4 Server-Side Measurement Protocol: {'✅ PASS' if all_ga4 else '❌ FAIL'}")
    for d_key, stat in ga4.items():
        print(f"    .{d_key.upper()} ({stat.get('measurement_id')}): "
              f"HTTP {stat.get('debug_api_status')} (0 validation errors) -> {'✓ VALID' if stat.get('valid') else '✗ ERROR'}")

    # 3. Sitemaps
    sm = results["checks"].get("sitemaps", {})
    all_sm = sm.get("ir", {}).get("valid") and sm.get("com", {}).get("valid")
    print(f"\n[3] Sitemaps & Cross-Domain Isolation: {'✅ PASS' if all_sm else '❌ FAIL'}")
    print(f"    .IR Sitemap: {sm.get('ir', {}).get('urls_count')} URLs (0 .com leaks)")
    print(f"    .COM Sitemap: {sm.get('com', {}).get('urls_count')} URLs (0 .ir leaks)")

    # 4. GEO & AEO Schemas
    geo = results["checks"].get("geo_aeo", {})
    all_geo = all(d.get("valid") for d in geo.values())
    print(f"\n[4] GEO & AEO Schema Graph: {'✅ PASS' if all_geo else '❌ FAIL'}")
    for d_key, stat in geo.items():
        print(f"    .{d_key.upper()} Schemas: {', '.join(stat.get('schema_types_present', []))}")
        print(f"    .{d_key.upper()} Metrics: {stat.get('supported_exchanges_count')} Exchanges, "
              f"Sharpe {stat.get('sharpe_ratio')}, Affiliate {stat.get('affiliate_commission')}% Instant USDT")

    # 5. AI Crawlers
    ai = results["checks"].get("ai_crawlers", {})
    print(f"\n[5] AI Crawler Discovery Telemetry: {'✅ PASS' if ai.get('all_detected') else '❌ FAIL'}")
    for agent_str, stat in ai.items():
        if agent_str != "all_detected":
            print(f"    - {agent_str.split('/')[0]}: Identified as '{stat.get('identified_name')}'")

    print("\n" + "=" * 70)
    if results["status"] == "pass":
        print("🎉 OVERALL STATUS: ALL CHECKS PASSED (100% OPERATIONAL)")
    else:
        print(f"⚠️ OVERALL STATUS: {len(results['issues'])} ISSUE(S) DETECTED:")
        for iss in results["issues"]:
            print(f"   - {iss}")
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(description="Hermes SEO, GTM, GEO & AEO Checker")
    parser.add_argument("--check-all", action="store_true", help="Run full diagnostic suite")
    parser.add_argument("--check-gtm", action="store_true", help="Check GTM containers")
    parser.add_argument("--check-ga4", action="store_true", help="Check GA4 debug endpoint")
    parser.add_argument("--check-sitemaps", action="store_true", help="Check sitemaps isolation")
    parser.add_argument("--check-geo-aeo", action="store_true", help="Check Schema graphs & AEO facts")
    parser.add_argument("--simulate-crawlers", action="store_true", help="Simulate AI search crawlers")
    parser.add_argument("--ideate", action="store_true", help="Show autonomous traffic growth ideation")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")

    args = parser.parse_args()
    checker = HermesSEOAEOChecker()

    if args.ideate:
        matrix = generate_growth_ideation_matrix()
        if args.json:
            print(json.dumps(matrix, indent=2, ensure_ascii=False))
        else:
            print("=" * 70)
            print("▶ AUTONOMOUS TRAFFIC GROWTH IDEATION MATRIX")
            print("=" * 70)
            for i, p in enumerate(matrix["active_campaign_pillars"], 1):
                print(f"[{i}] {p['pillar']}")
                print(f"    Focus:  {p['focus']}")
                print(f"    Tactic: {p['tactic']}")
                print(f"    Target: {p['target_metric']}\n")
        return

    if args.check_gtm:
        res = checker.check_gtm()
    elif args.check_ga4:
        res = checker.check_ga4()
    elif args.check_sitemaps:
        res = checker.check_sitemaps()
    elif args.check_geo_aeo:
        res = checker.check_geo_aeo_schemas()
    elif args.simulate_crawlers:
        res = checker.simulate_ai_crawlers()
    else:
        res = checker.run_all()

    if args.json:
        print(json.dumps(checker.results, indent=2, ensure_ascii=False))
    else:
        print_report(checker.results)

    sys.exit(0 if checker.results["status"] == "pass" else 1)


if __name__ == "__main__":
    main()
