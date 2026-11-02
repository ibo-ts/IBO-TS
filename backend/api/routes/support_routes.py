"""Support ticket dispatch and inquiry handling for support@ibo-ts.com."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import SupportMessage, User
from api.routes.auth_routes import get_current_user

router = APIRouter(prefix="/api/v1/support", tags=["Support & Customer Service"])


class SendSupportMessageRequest(BaseModel):
    sender_email: str
    sender_name: Optional[str] = "کاربر سامانه"
    subject: str
    message: str


@router.post("/send")
async def send_support_inquiry(
    req: SendSupportMessageRequest,
    db: AsyncSession = Depends(get_db)
):
    """Dispatches a support message or ticket destined for support@ibo-ts.com."""
    if len(req.message.strip()) < 10:
        raise HTTPException(status_code=400, detail="متن پیام باید حداقل ۱۰ کاراکتر باشد.")

    msg = SupportMessage(
        sender_email=req.sender_email.lower().strip(),
        sender_name=req.sender_name,
        subject=req.subject.strip(),
        message=req.message.strip(),
        status="unread"
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    import asyncio
    from core.email_service import dispatch_support_inquiry
    asyncio.create_task(asyncio.to_thread(
        dispatch_support_inquiry,
        msg.sender_email,
        msg.sender_name or "کاربر سامانه",
        msg.subject,
        msg.message,
        msg.id
    ))

    return {
        "status": "success",
        "message": "پیام شما با موفقیت برای تیم پشتیبانی support@ibo-ts.com ارسال شد. کارشناسان ما به زودی از طریق ایمیل پاسخ خواهند داد.",
        "ticket_id": msg.id
    }
