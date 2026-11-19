"""Contract checks for the existing performance chart integration.

These checks keep Phase 2 presentation wiring honest without inventing chart
data or changing the performance API.
"""
import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "static" / "performance.html"


def test_performance_page_keeps_canonical_chart_hosts_and_data_loader():
    if not PAGE.exists():
        pytest.skip("performance.html migrated to PerformanceView.tsx in React SPA")
    html = PAGE.read_text(encoding="utf-8")
    for chart_id in (
        "chartEquity", "chartBarPnL", "chartWinLoss", "chartDrawdown",
        "chartExchanges", "chartRadar", "chartMargin", "chartDuration",
    ):
        assert f'id="{chart_id}"' in html
    assert "/api/v1/signals/performance" in html
    assert "chartInstances" in html


def test_performance_page_destroys_chart_instances_before_rerender():
    if not PAGE.exists():
        pytest.skip("performance.html migrated to PerformanceView.tsx in React SPA")
    html = PAGE.read_text(encoding="utf-8")
    assert "chartInstances[id].destroy()" in html
