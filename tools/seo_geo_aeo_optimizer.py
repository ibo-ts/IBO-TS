# -*- coding: utf-8 -*-
"""IBO-TS Autonomous SEO, GEO, AEO & GA4 Measurement Protocol Optimizer CLI.

Operational tool for the Strategic Planner agent and Hermes squad to:
1. Validate and execute server-side GA4 Measurement Protocol pings on both domains (.ir and .com).
2. Inspect and verify Generative Engine Optimization (GEO) and Answer Engine Optimization (AEO).
3. Generate active traffic growth ideation proposals and structured schema audits.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.ga_measurement_protocol import ga_service
from backend.core.seo_geo_optimizer import (
    generate_schema_graph,
    generate_direct_facts,
    generate_growth_ideation_matrix,
    detect_crawler,
)


def run_ga4_verification() -> bool:
    """Verify GA4 Measurement Protocol connectivity for both domains via debug endpoint."""
    print("=" * 70)
    print("▶ GA4 MEASUREMENT PROTOCOL LIVE VERIFICATION")
    print("=" * 70)

    # 1. Test .ir
    print("\n[1/2] Testing ibo-ts.ir (G-VSQ9QVPZ1B)...")
    res_ir = ga_service.send_event_sync(
        event_name="hermes_squad_cli_ping",
        params={"cli_action": "verify_ir", "domain": "ibo-ts.ir"},
        domain="ir",
        client_id="hermes-cli-ir-01",
        debug=True,
    )
    val_ir = res_ir.get("response", {}).get("validationMessages", [])
    if res_ir.get("status_code") == 200 and len(val_ir) == 0:
        print("  ✓ SUCCESS: Google Analytics Debug API accepted payload (HTTP 200, 0 validation errors).")
    else:
        print(f"  ✗ FAILED: {res_ir}")
        return False

    # 2. Test .com
    print("\n[2/2] Testing ibo-ts.com (G-XE3NG3M502)...")
    res_com = ga_service.send_event_sync(
        event_name="hermes_squad_cli_ping",
        params={"cli_action": "verify_com", "domain": "ibo-ts.com"},
        domain="com",
        client_id="hermes-cli-com-01",
        debug=True,
    )
    val_com = res_com.get("response", {}).get("validationMessages", [])
    if res_com.get("status_code") == 200 and len(val_com) == 0:
        print("  ✓ SUCCESS: Google Analytics Debug API accepted payload (HTTP 200, 0 validation errors).")
    else:
        print(f"  ✗ FAILED: {res_com}")
        return False

    print("\n✓ DUAL-DOMAIN GA4 MEASUREMENT PROTOCOL FULLY OPERATIONAL!")
    return True


def show_ideation_matrix():
    """Print the active Autonomous Traffic Ideation proposals."""
    matrix = generate_growth_ideation_matrix()
    print("=" * 70)
    print("▶ AUTONOMOUS TRAFFIC GROWTH & IDEATION MATRIX (Strategic Planner)")
    print("=" * 70)
    print(f"Squad Lead: {matrix['ideation_squad_lead']}")
    print("-" * 70)
    for i, p in enumerate(matrix["active_campaign_pillars"], 1):
        print(f"Pillar {i}: {p['pillar']}")
        print(f"  Focus:         {p['focus']}")
        print(f"  Tactic:        {p['tactic']}")
        print(f"  Target Metric: {p['target_metric']}")
        print()


def show_status():
    """Output full status report of SEO, GEO, AEO, and GA4."""
    print("=" * 70)
    print("▶ IBO-TS SEO / GEO / AEO & TELEMETRY SUITE OVERVIEW")
    print("=" * 70)
    ir_facts = generate_direct_facts("ir")
    com_facts = generate_direct_facts("com")
    print(f"Supported Exchanges: {len(com_facts['supported_exchanges'])} ({', '.join(com_facts['supported_exchanges'][:6])}...)")
    print(f"Sharpe Ratio:        {com_facts['key_metrics']['sharpe_ratio']}")
    print(f"Win Rate:            {com_facts['key_metrics']['win_rate_percent']}")
    print(f"Affiliate Payout:    {com_facts['key_metrics']['affiliate_commission_percent']}% Instant USDT")
    print("\nActive Dual-Domain Schemas:")
    print("  - ibo-ts.ir:  Organization, SoftwareApplication, FAQPage (fa-IR), WebSite")
    print("  - ibo-ts.com: Organization, SoftwareApplication, FAQPage (en-US), WebSite")
    print("\nAI Crawler Telemetry:")
    print("  - Detects: ChatGPT-User, PerplexityBot, ClaudeBot, Google-Extended, Applebot-Extended, etc.")
    print("  - Dispatch: Real-time non-blocking background streaming to GA4 Measurement Protocol")


def main():
    parser = argparse.ArgumentParser(description="IBO-TS SEO/GEO/AEO & GA4 Optimizer CLI")
    parser.add_argument("--test-ga4", action="store_true", help="Run live GA4 Debug validation")
    parser.add_argument("--ideate", action="store_true", help="Print autonomous traffic growth ideation matrix")
    parser.add_argument("--status", action="store_true", help="Print full status report")

    args = parser.parse_args()

    if args.test_ga4:
        success = run_ga4_verification()
        sys.exit(0 if success else 1)
    elif args.ideate:
        show_ideation_matrix()
    else:
        show_status()
        print("\nRunning GA4 Verification check:")
        run_ga4_verification()


if __name__ == "__main__":
    main()

