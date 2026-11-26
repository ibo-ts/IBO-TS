# -*- coding: utf-8 -*-
"""Admin-only Control Plane routes for Telegram Automation & Governance (Stage A)."""
from __future__ import annotations

from typing import Optional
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

