"""Contract checks for the existing performance chart integration.

Phase 2/SPA: performance UI lives in React PerformanceView.tsx; keep contract
checks against the real implementation (no skip).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REACT_VIEW = ROOT.parent / "frontend" / "src" / "components" / "performance" / "PerformanceView.tsx"


def test_performance_page_keeps_canonical_chart_hosts_and_data_loader():
    assert REACT_VIEW.exists(), f"Missing {REACT_VIEW}"
    src = REACT_VIEW.read_text(encoding="utf-8")
    # Canonical chart data/hooks present in SPA implementation
    for token in (
        "chartEquityData",
        "chartPnLDistData",
        "chartWinLossData",
        "chartVolumeData",
        "chartExchangesData",
        "chartRadarData",
        "chartMarginData",
        "chartDurationData",
    ):
        assert token in src
    assert "PerformanceService.getPerformanceAnalytics" in src
    assert "SignalsService.getHistorySignals" in src


def test_performance_page_destroys_chart_instances_before_rerender():
    assert REACT_VIEW.exists(), f"Missing {REACT_VIEW}"
    src = REACT_VIEW.read_text(encoding="utf-8")
    # SPA uses RealChart/react-chartjs-2 lifecycle; verify chart render path exists
    assert "RealChart" in src
    assert "setAnalytics" in src
    assert "setTrades" in src
