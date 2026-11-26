# -*- coding: utf-8 -*-
"""Admin-only Control Plane routes for Telegram Automation & Governance (Stage A)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.routes.admin_routes import require_admin_user
from core.telegram_control_plane import (
    create_approval_draft,
    decide_approval_draft,
    get_emergency_state,
    list_jobs,
    list_recent_audit,
    set_emergency_halt,
    update_job_status,
)
from core.telegram_editorial_pipeline import (
    VerifiedEventInput,
    evaluate_content_quality,
    process_verified_event,
)
from core.telegram_pnl_gate import PnlGatePolicy, PnlSnapshotInput, evaluate_verified_pnl_gate
from core.vault.database import get_db
from core.vault.models import TelegramApprovalItem, User

router = APIRouter(prefix="/api/v1/telegram/control", tags=["Telegram Control Plane"])


class JobStatusPayload(BaseModel):
    status: str = Field(..., pattern="^(enabled|paused|disabled|failed)$")


class EmergencyStopPayload(BaseModel):
    halted: bool
    reason: str = Field(..., min_length=3, max_length=255)


class CreateDraftPayload(BaseModel):
    event_type: str = Field(..., min_length=2, max_length=64)
    source_ref: str = Field(..., min_length=3, max_length=160)
    title: str = Field(..., min_length=2, max_length=200)
    content_body: str = Field(..., min_length=5, max_length=4096)
    language: str = Field(default="fa", pattern="^(fa|en)$")
    utm_url: Optional[str] = Field(default=None, max_length=512)
    target_surface: str = Field(default="test_channel", max_length=64)


class DraftDecisionPayload(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected|suppressed)$")
    note: Optional[str] = Field(default=None, max_length=500)


@router.get("/overview")
async def control_plane_overview(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Unified operator view: emergency kill-switch, job inventory, pending approvals, audit tail."""
    jobs = await list_jobs(db)
    emerg = await get_emergency_state(db)
    pending = (
        await db.execute(
            select(TelegramApprovalItem)
            .where(TelegramApprovalItem.approval_status == "pending")
            .order_by(desc(TelegramApprovalItem.id))
            .limit(25)
        )
    ).scalars().all()
    audit = await list_recent_audit(db, limit=20)
    return {
        "emergency_state": {
            "outbound_halted": emerg.outbound_halted,
            "reason": emerg.reason,
            "updated_by": emerg.updated_by,
        },
        "jobs": [
            {
                "job_key": j.job_key,
                "owner_agent": j.owner_agent,
                "trigger_type": j.trigger_type,
                "schedule_or_event": j.schedule_or_event,
                "permission_scope": j.permission_scope,
                "status": j.status,
                "rate_limit_per_min": j.rate_limit_per_min,
            }
            for j in jobs
        ],
        "pending_approvals_count": len(pending),
        "recent_audit_count": len(audit),
    }


@router.get("/jobs")
async def get_jobs(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """List every inventoried Telegram job, scheduler, event listener, and hook."""
    jobs = await list_jobs(db)
    return [
        {
            "job_key": j.job_key,
            "owner_agent": j.owner_agent,
            "purpose": j.purpose,
            "trigger_type": j.trigger_type,
            "schedule_or_event": j.schedule_or_event,
            "permission_scope": j.permission_scope,
            "status": j.status,
            "rate_limit_per_min": j.rate_limit_per_min,
            "concurrency_limit": j.concurrency_limit,
            "timeout_sec": j.timeout_sec,
        }
        for j in jobs
    ]


@router.post("/jobs/{job_key}/status")
async def change_job_status(
    job_key: str,
    body: JobStatusPayload,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Safely enable, pause, or disable a controlled job."""
    try:
        job = await update_job_status(db, job_key, body.status, actor=admin.email)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job_key": job.job_key, "status": job.status}


@router.post("/emergency-stop")
async def toggle_emergency_stop(
    body: EmergencyStopPayload,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Global kill switch halting/resuming outbound Telegram activity without losing logs."""
    st = await set_emergency_halt(db, body.halted, body.reason, actor=admin.email)
    return {"outbound_halted": st.outbound_halted, "reason": st.reason, "updated_by": st.updated_by}


@router.get("/approvals")
async def list_approvals(
    status_filter: Optional[str] = Query(default=None),
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """List staged editorial/promotional drafts."""
    stmt = select(TelegramApprovalItem).order_by(desc(TelegramApprovalItem.id)).limit(50)
    if status_filter:
        stmt = stmt.where(TelegramApprovalItem.approval_status == status_filter)
    rows = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": r.id,
            "event_type": r.event_type,
            "source_ref": r.source_ref,
            "title": r.title,
            "language": r.language,
            "target_surface": r.target_surface,
            "approval_status": r.approval_status,
            "reviewer_id": r.reviewer_id,
        }
        for r in rows
    ]


@router.post("/approvals")
async def enqueue_approval(
    body: CreateDraftPayload,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Queue a deduplicated draft for human/council review (no external send)."""
    try:
        item = await create_approval_draft(
            db,
            event_type=body.event_type,
            source_ref=body.source_ref,
            title=body.title,
            content_body=body.content_body,
            language=body.language,
            utm_url=body.utm_url,
            target_surface=body.target_surface,
            actor=admin.email,
        )
        return {"id": item.id, "approval_status": item.approval_status}
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/approvals/{draft_id}/decision")
async def review_approval(
    draft_id: int,
    body: DraftDecisionPayload,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Record approval/rejection decision; blocks approval while kill switch is halted."""
    try:
        item = await decide_approval_draft(db, draft_id, body.decision, actor=admin.email, note=body.note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=423, detail=str(exc))
    if item is None:
        raise HTTPException(status_code=404, detail="Draft not found")
    return {"id": item.id, "approval_status": item.approval_status, "reviewer_id": item.reviewer_id}


class VerifiedEventPayload(BaseModel):
    event_type: str = Field(..., min_length=2, max_length=64)
    event_id: str = Field(..., min_length=2, max_length=96)
    source_name: str = Field(..., min_length=2, max_length=120)
    occurred_at: datetime
    verified: bool = False
    material: bool = True
    language: str = Field(default="fa", pattern="^(fa|en)$")
    target_surface: str = Field(default="test_channel", max_length=64)
    recipient_opted_in: bool = True
    domain: str = Field(default="ir", pattern="^(ir|com)$")
    landing_path: str = Field(default="/", max_length=200)
    source_url: Optional[str] = Field(default=None, max_length=512)
    hashtags: List[str] = Field(default_factory=list, max_length=10)
    summary_facts: Dict[str, Any] = Field(default_factory=dict)


class QualityCheckPayload(BaseModel):
    title: str = Field(..., max_length=200)
    body: str = Field(..., max_length=4096)
    language: str = Field(default="fa", pattern="^(fa|en)$")
    hashtags: List[str] = Field(default_factory=list, max_length=12)
    destination_url: Optional[str] = Field(default=None, max_length=512)
    surface: str = Field(default="public_channel", max_length=64)


class PnlEvaluatePayload(BaseModel):
    snapshot_id: str = Field(..., min_length=2, max_length=80)
    source_system: str = Field(..., min_length=2, max_length=80)
    captured_at: datetime
    window_minutes: int = Field(default=5, ge=1, le=1440)
    timezone_name: str = Field(default="UTC", max_length=32)
    basis: str = Field(default="realized", max_length=24)
    data_origin: str = Field(default="live", max_length=24)
    scope: str = Field(default="portfolio", max_length=24)
    starting_equity_usdt: float
    gross_pnl_usdt: float
    fees_usdt: float = 0.0
    funding_usdt: float = 0.0
    slippage_usdt: float = 0.0
    net_capital_flow_usdt: float = 0.0
    sample_size: int = 0
    completeness_ok: bool = True
    independent_checksum: Optional[str] = None


@router.get("/audit")
async def get_audit_log(
    limit: int = Query(default=50, ge=1, le=200),
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Inspect secret-redacted control-plane audit trail."""
    events = await list_recent_audit(db, limit=limit)
    return [
        {
            "id": e.id,
            "actor": e.actor,
            "action": e.action,
            "resource": e.resource,
            "decision": e.decision,
            "details_redacted": e.details_redacted,
        }
        for e in events
    ]


@router.post("/events/draft")
async def ingest_verified_event_draft(
    body: VerifiedEventPayload,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Run an authoritative event through deduplication, UTM tagging, SEO/AEO/GEO checks, and approval queue."""
    ev = VerifiedEventInput(
        event_type=body.event_type,
        event_id=body.event_id,
        source_name=body.source_name,
        occurred_at=body.occurred_at,
        verified=body.verified,
        material=body.material,
        language=body.language,
        target_surface=body.target_surface,
        recipient_opted_in=body.recipient_opted_in,
        domain=body.domain,
        landing_path=body.landing_path,
        source_url=body.source_url,
        hashtags=body.hashtags,
        summary_facts=body.summary_facts,
    )
    return await process_verified_event(db, ev, actor=admin.email)


@router.post("/quality-check")
async def check_editorial_quality(
    body: QualityCheckPayload,
    admin: User = Depends(require_admin_user),
):
    """Evaluate candidate content for SEO/AEO/GEO hygiene, anti-spam rules, and PII/secret safety."""
    return evaluate_content_quality(
        title=body.title,
        body=body.body,
        language=body.language,
        hashtags=body.hashtags,
        destination_url=body.destination_url,
        surface=body.surface,
    )


@router.post("/pnl/evaluate")
async def dry_run_pnl_gate(
    body: PnlEvaluatePayload,
    admin: User = Depends(require_admin_user),
):
    """Evaluate a PNL snapshot under the default locked policy (disabled until formula sign-off)."""
    snap = PnlSnapshotInput(
        snapshot_id=body.snapshot_id,
        source_system=body.source_system,
        captured_at=body.captured_at,
        window_minutes=body.window_minutes,
        timezone_name=body.timezone_name,
        basis=body.basis,
        data_origin=body.data_origin,
        scope=body.scope,
        starting_equity_usdt=body.starting_equity_usdt,
        gross_pnl_usdt=body.gross_pnl_usdt,
        fees_usdt=body.fees_usdt,
        funding_usdt=body.funding_usdt,
        slippage_usdt=body.slippage_usdt,
        net_capital_flow_usdt=body.net_capital_flow_usdt,
        sample_size=body.sample_size,
        completeness_ok=body.completeness_ok,
        independent_checksum=body.independent_checksum,
    )
    res = evaluate_verified_pnl_gate(snap, PnlGatePolicy())
    return {
        "should_trigger": res.should_trigger,
        "status": res.status,
        "reasons": res.reasons,
        "formula_text": res.formula_text,
    }

