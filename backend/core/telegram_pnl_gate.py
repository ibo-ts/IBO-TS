from __future__ import annotations
# -*- coding: utf-8 -*-
"""Verified Performance & PNL Trigger Gate (Stage B - P001 Section 8).

Implements a deterministic, mathematically reproducible PNL trigger evaluator.
Safe-by-default: disabled (`enabled=False`, `formula_approved=False`) until exact
denominator, fee/funding/slippage accounting, window, and test destination are
explicitly approved. Never fabricates returns or implies future guarantees.
"""

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

ALLOWED_PNL_BASES = {"realized", "unrealized", "combined"}
ALLOWED_DATA_ORIGINS = {"live", "simulated", "historical"}
ALLOWED_SCOPES = {"account", "portfolio", "strategy", "cohort", "aggregate"}

FORMULA_SPEC = (
    "net_pnl_usdt = gross_pnl_usdt - fees_usdt - funding_usdt - slippage_usdt; "
    "pnl_pct = (net_pnl_usdt / starting_equity_usdt) * 100.0"
)


@dataclass(frozen=True)
class PnlGatePolicy:
    """Governance policy controlling whether PNL announcements may be prepared."""

    enabled: bool = False
    formula_approved: bool = False
    threshold_pct: float = 60.0
    hysteresis_pct: float = 5.0
    window_minutes: int = 5
    timezone_name: str = "UTC"
    allowed_basis: str = "realized"
    scope: str = "portfolio"
    min_sample_size: int = 5
    max_data_age_sec: int = 120
    cooldown_minutes: int = 60
    max_plausible_pct: float = 500.0
    require_audit_reproducibility: bool = True


@dataclass(frozen=True)
class PnlSnapshotInput:
    """Normalized source snapshot fed to the verified PNL trigger gate."""

    snapshot_id: str
    source_system: str
    captured_at: datetime
    window_minutes: int
    starting_equity_usdt: float
    gross_pnl_usdt: float
    timezone_name: str = "UTC"
    basis: str = "realized"
    data_origin: str = "live"
    scope: str = "portfolio"
    fees_usdt: float = 0.0
    funding_usdt: float = 0.0
    slippage_usdt: float = 0.0
    net_capital_flow_usdt: float = 0.0
    sample_size: int = 0
    completeness_ok: bool = True
    independent_checksum: Optional[str] = None
    last_triggered_at: Optional[datetime] = None
    already_triggered_above_hysteresis: bool = False


@dataclass
class PnlEvaluationResult:
    """Reproducible output of evaluating a PNL snapshot against policy."""

    should_trigger: bool
    status: str
    reasons: List[str] = field(default_factory=list)
    formula_text: str = FORMULA_SPEC
    computed_net_pnl_usdt: Optional[float] = None
    computed_pnl_pct: Optional[float] = None
    reproducibility_hash: Optional[str] = None
    disclosure_fa: str = ""
    disclosure_en: str = ""


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _all_finite(values: List[float]) -> bool:
    return all(isinstance(v, (int, float)) and math.isfinite(float(v)) for v in values)


def _compute_repro_hash(snapshot: PnlSnapshotInput, net_pnl: float, pnl_pct: float) -> str:
    payload = {
        "snapshot_id": snapshot.snapshot_id,
        "source_system": snapshot.source_system,
        "captured_at": _ensure_utc(snapshot.captured_at).isoformat(),
        "window_minutes": snapshot.window_minutes,
        "basis": snapshot.basis,
        "data_origin": snapshot.data_origin,
        "scope": snapshot.scope,
        "starting_equity_usdt": round(snapshot.starting_equity_usdt, 8),
        "gross_pnl_usdt": round(snapshot.gross_pnl_usdt, 8),
        "fees_usdt": round(snapshot.fees_usdt, 8),
        "funding_usdt": round(snapshot.funding_usdt, 8),
        "slippage_usdt": round(snapshot.slippage_usdt, 8),
        "net_pnl_usdt": round(net_pnl, 8),
        "pnl_pct": round(pnl_pct, 6),
        "sample_size": snapshot.sample_size,
        "independent_checksum": snapshot.independent_checksum or "",
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _build_disclosures(snapshot: PnlSnapshotInput, pnl_pct: float) -> tuple[str, str]:
    basis_fa = {"realized": "تحقق‌یافته (Realized)", "unrealized": "تحقق‌نیافته", "combined": "ترکیبی"}.get(
        snapshot.basis, snapshot.basis
    )
    origin_fa = {"live": "داده واقعی لایو", "simulated": "محیط شبیه‌سازی‌شده", "historical": "بازآزمایی تاریخی"}.get(
        snapshot.data_origin, snapshot.data_origin
    )
    fa = (
        f"بازه {snapshot.window_minutes} دقیقه ({snapshot.timezone_name}) | دامنه: {snapshot.scope} | "
        f"نوع سود: {basis_fa} ({origin_fa}) پس از کسر کارمزد، فاندینگ و اسلیپیج | بازده خالص: {pnl_pct:.2f}٪. "
        "عملکرد مقطعی گذشته تضمین‌کننده سود آتی نیست."
    )
    en = (
        f"Window: {snapshot.window_minutes}m ({snapshot.timezone_name}) | Scope: {snapshot.scope} | "
        f"Basis: {snapshot.basis} ({snapshot.data_origin}), net of fees/funding/slippage | Net return: {pnl_pct:.2f}%. "
        "Isolated historical or live performance does not guarantee future returns."
    )
    return fa, en


def evaluate_verified_pnl_gate(
    snapshot: PnlSnapshotInput,
    policy: Optional[PnlGatePolicy] = None,
    *,
    now: Optional[datetime] = None,
) -> PnlEvaluationResult:
    """Evaluate a performance snapshot with strict integrity, reproducibility, and cooldown rules."""
    pol = policy or PnlGatePolicy()
    current_utc = _ensure_utc(now or datetime.now(timezone.utc))

    if not pol.enabled or not pol.formula_approved:
        return PnlEvaluationResult(
            should_trigger=False,
            status="disabled",
            reasons=["pnl_gate_disabled_pending_formula_approval"],
        )

    integrity_errors: List[str] = []
    numeric_fields = [
        snapshot.starting_equity_usdt,
        snapshot.gross_pnl_usdt,
        snapshot.fees_usdt,
        snapshot.funding_usdt,
        snapshot.slippage_usdt,
        snapshot.net_capital_flow_usdt,
    ]
    if not _all_finite(numeric_fields):
        integrity_errors.append("non_finite_numeric_input")
    if not snapshot.completeness_ok:
        integrity_errors.append("incomplete_source_data")
    if snapshot.basis not in ALLOWED_PNL_BASES or snapshot.basis != pol.allowed_basis:
        integrity_errors.append("unsupported_or_mismatched_basis")
    if snapshot.data_origin not in ALLOWED_DATA_ORIGINS:
        integrity_errors.append("invalid_data_origin")
    if snapshot.scope not in ALLOWED_SCOPES or snapshot.scope != pol.scope:
        integrity_errors.append("unsupported_or_mismatched_scope")
    if snapshot.window_minutes != pol.window_minutes or snapshot.timezone_name != pol.timezone_name:
        integrity_errors.append("window_or_timezone_mismatch")
    if snapshot.starting_equity_usdt <= 0:
        integrity_errors.append("non_positive_starting_equity")
    if snapshot.fees_usdt < 0 or snapshot.funding_usdt < 0 or snapshot.slippage_usdt < 0:
        integrity_errors.append("negative_cost_component")
    if snapshot.sample_size < pol.min_sample_size:
        integrity_errors.append("insufficient_sample_size")
    if pol.require_audit_reproducibility and (not snapshot.independent_checksum or not snapshot.source_system.strip()):
        integrity_errors.append("missing_independent_checksum_or_source")

    captured_utc = _ensure_utc(snapshot.captured_at)
    age_sec = (current_utc - captured_utc).total_seconds()
    if age_sec > pol.max_data_age_sec or age_sec < -30:
        integrity_errors.append("stale_or_future_timestamp")

    if integrity_errors:
        return PnlEvaluationResult(
            should_trigger=False,
            status="suppressed",
            reasons=integrity_errors,
        )

    # Deposits/withdrawals are tracked separately via net_capital_flow_usdt and excluded from PnL numerator
    net_pnl = snapshot.gross_pnl_usdt - snapshot.fees_usdt - snapshot.funding_usdt - snapshot.slippage_usdt
    pnl_pct = round((net_pnl / snapshot.starting_equity_usdt) * 100.0, 4)
    repro_hash = _compute_repro_hash(snapshot, net_pnl, pnl_pct)
    disc_fa, disc_en = _build_disclosures(snapshot, pnl_pct)

    if abs(pnl_pct) > pol.max_plausible_pct:
        return PnlEvaluationResult(
            should_trigger=False,
            status="suppressed",
            reasons=["anomaly_outlier_cap_exceeded"],
            computed_net_pnl_usdt=round(net_pnl, 6),
            computed_pnl_pct=pnl_pct,
            reproducibility_hash=repro_hash,
            disclosure_fa=disc_fa,
            disclosure_en=disc_en,
        )

    if snapshot.already_triggered_above_hysteresis and pnl_pct >= (pol.threshold_pct - pol.hysteresis_pct):
        return PnlEvaluationResult(
            should_trigger=False,
            status="cooldown",
            reasons=["hysteresis_not_reset"],
            computed_net_pnl_usdt=round(net_pnl, 6),
            computed_pnl_pct=pnl_pct,
            reproducibility_hash=repro_hash,
            disclosure_fa=disc_fa,
            disclosure_en=disc_en,
        )

    if snapshot.last_triggered_at is not None:
        elapsed_min = (current_utc - _ensure_utc(snapshot.last_triggered_at)).total_seconds() / 60.0
        if elapsed_min < pol.cooldown_minutes:
            return PnlEvaluationResult(
                should_trigger=False,
                status="cooldown",
                reasons=["cooldown_active"],
                computed_net_pnl_usdt=round(net_pnl, 6),
                computed_pnl_pct=pnl_pct,
                reproducibility_hash=repro_hash,
                disclosure_fa=disc_fa,
                disclosure_en=disc_en,
            )

    if pnl_pct < pol.threshold_pct:
        return PnlEvaluationResult(
            should_trigger=False,
            status="below_threshold",
            reasons=["below_configured_threshold"],
            computed_net_pnl_usdt=round(net_pnl, 6),
            computed_pnl_pct=pnl_pct,
            reproducibility_hash=repro_hash,
            disclosure_fa=disc_fa,
            disclosure_en=disc_en,
        )

    return PnlEvaluationResult(
        should_trigger=True,
        status="triggered",
        reasons=["verified_threshold_met"],
        computed_net_pnl_usdt=round(net_pnl, 6),
        computed_pnl_pct=pnl_pct,
        reproducibility_hash=repro_hash,
        disclosure_fa=disc_fa,
        disclosure_en=disc_en,
    )


def policy_snapshot_dict(policy: PnlGatePolicy) -> Dict[str, Any]:
    """Serialize policy parameters for operator auditability."""
    return asdict(policy)

