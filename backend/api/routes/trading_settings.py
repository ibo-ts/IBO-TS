"""Trading settings and auto-bot execution control endpoints."""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import User, UserTradingSettings, get_utc_now
from api.routes.auth_routes import get_current_user
from api.routes.subscription_routes import require_active_subscription

# Iranian exchanges run the buy-only SPOT auto-trader; policy requires all free
# non-USDT assets to be converted to USDT before the bot may start trading.
IRANIAN_EXCHANGES = {
    "nobitex", "ramzinex", "bitpin", "abantether", "bit24",
    "arzplus", "bitbarg", "okexchange", "rastin",
}

router = APIRouter(prefix="/api/v1/trading", tags=["Auto-Bot Trading & Risk Settings"])


async def _run_startup_conversion_if_needed(
    db: AsyncSession, user_id: str, exchange_id: str
) -> dict:
    """Iranian-exchange policy: on bot START, convert free non-USDT assets to USDT.
    Returns a short report to embed in the endpoint response."""
    if exchange_id not in IRANIAN_EXCHANGES:
        return {}
    try:
        from core.central.execution_service import CentralExecutionService
        conv = await CentralExecutionService.prepare_iranian_spot_account(
            db, user_id, exchange_id
        )
        return {
            "usdt_conversion": {
                "status": conv.get("status"),
                "conversions": conv.get("conversions", []),
                "skipped": conv.get("skipped", []),
            }
        }
    except Exception as exc:  # never block the toggle on a conversion hiccup
        return {"usdt_conversion": {"status": "failed", "reason": str(exc)}}


class UpdateTradingSettingsRequest(BaseModel):
    exchange_id: str
    bot_enabled: bool
    capital_allocation_pct: int = Field(ge=1, le=100, default=1)
    market_type: str = "futures"  # 'futures' or 'spot'
    auto_convert_to_usdt: bool = True


class ToggleBotRequest(BaseModel):
    exchange_id: str
    bot_enabled: bool


class SetCapitalPctRequest(BaseModel):
    exchange_id: str
    capital_allocation_pct: int = Field(ge=1, le=100)


@router.get("/settings")
async def get_trading_settings(
    exchange_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    _sub = Depends(require_active_subscription),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves the user's trading settings, capital allocation, and bot status."""
    stmt = select(UserTradingSettings).where(UserTradingSettings.user_id == current_user.id)
    if exchange_id:
        stmt = stmt.where(UserTradingSettings.exchange_id == exchange_id.lower().strip())
    result = await db.execute(stmt)
    all_settings = result.scalars().all()
    settings = all_settings[0] if all_settings else None

    if not settings:
        return {
            "status": "success",
            "settings": {
                "exchange_id": exchange_id or "nobitex",
                "bot_enabled": False,
                "capital_allocation_pct": 1,
                "market_type": "futures",
                "auto_convert_to_usdt": True,
                "default_note": "پیش‌فرض مدیریت سرمایه: ۱٪ از کل موجودی تتر برای هر پوزیشن اختصاص می‌یابد."
            },
            "all_settings": []
        }

    return {
        "status": "success",
        "settings": {
            "exchange_id": settings.exchange_id,
            "bot_enabled": settings.bot_enabled,
            "capital_allocation_pct": settings.capital_allocation_pct,
            "market_type": settings.market_type,
            "auto_convert_to_usdt": settings.auto_convert_to_usdt
        },
        "all_settings": [
            {
                "exchange_id": s.exchange_id,
                "bot_enabled": s.bot_enabled,
                "capital_allocation_pct": s.capital_allocation_pct,
                "market_type": s.market_type,
                "auto_convert_to_usdt": s.auto_convert_to_usdt
            }
            for s in all_settings
        ]
    }


@router.post("/settings")
async def update_trading_settings(
    req: UpdateTradingSettingsRequest,
    current_user: User = Depends(get_current_user),
    _sub = Depends(require_active_subscription),
    db: AsyncSession = Depends(get_db)
):
    """Updates capital allocation (1% to 100%), exchange choice, and bot status."""
    if req.bot_enabled and current_user.role != "admin":
        if not getattr(_sub, "has_bot_addon", False):
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "BOT_ADDON_REQUIRED",
                    "has_subscription": True,
                    "has_bot_addon": False,
                    "addon_price_usdt": 15,
                    "message": "شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید (هزینه اشتراک پرداخت شده است). اما جهت اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، نیاز به فعال‌سازی افزونه ربات به مبلغ ۱۵ تتر دارید."
                }
            )

    stmt = select(UserTradingSettings).where(
        UserTradingSettings.user_id == current_user.id,
        UserTradingSettings.exchange_id == req.exchange_id
    )
    result = await db.execute(stmt)
    settings = result.scalar_one_or_none()

    if not settings:
        settings = UserTradingSettings(
            user_id=current_user.id,
            exchange_id=req.exchange_id,
            bot_enabled=req.bot_enabled,
            capital_allocation_pct=req.capital_allocation_pct,
            market_type=req.market_type,
            auto_convert_to_usdt=req.auto_convert_to_usdt
        )
        db.add(settings)
    else:
        settings.bot_enabled = req.bot_enabled
        settings.capital_allocation_pct = req.capital_allocation_pct
        settings.market_type = req.market_type
        settings.auto_convert_to_usdt = req.auto_convert_to_usdt
        settings.updated_at = get_utc_now()

    await db.commit()
    await db.refresh(settings)

    conversion = await _run_startup_conversion_if_needed(db, current_user.id, req.exchange_id) if req.bot_enabled else {}

    return {
        "status": "success",
        "message": "تنظیمات مدیریت سرمایه و وضعیت ربات با موفقیت به‌روزرسانی شد.",
        "settings": {
            "exchange_id": settings.exchange_id,
            "bot_enabled": settings.bot_enabled,
            "capital_allocation_pct": settings.capital_allocation_pct,
            "market_type": settings.market_type,
            "auto_convert_to_usdt": settings.auto_convert_to_usdt
        },
        **conversion
    }


@router.post("/toggle-bot")
async def toggle_bot_state(
    req: ToggleBotRequest,
    current_user: User = Depends(get_current_user),
    _sub = Depends(require_active_subscription),
    db: AsyncSession = Depends(get_db)
):
    """Starts or stops the automated trader bot for the user's exchange."""
    if req.bot_enabled and current_user.role != "admin":
        if not getattr(_sub, "has_bot_addon", False):
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "BOT_ADDON_REQUIRED",
                    "has_subscription": True,
                    "has_bot_addon": False,
                    "addon_price_usdt": 15,
                    "message": "شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید (هزینه اشتراک پرداخت شده است). اما جهت اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، نیاز به فعال‌سازی افزونه ربات به مبلغ ۱۵ تتر دارید."
                }
            )

    stmt = select(UserTradingSettings).where(
        UserTradingSettings.user_id == current_user.id,
        UserTradingSettings.exchange_id == req.exchange_id
    )
    result = await db.execute(stmt)
    settings = result.scalar_one_or_none()

    if not settings:
        settings = UserTradingSettings(
            user_id=current_user.id,
            exchange_id=req.exchange_id,
            bot_enabled=req.bot_enabled,
            capital_allocation_pct=1,
            market_type="futures",
            auto_convert_to_usdt=True
        )
        db.add(settings)
    else:
        settings.bot_enabled = req.bot_enabled
        settings.updated_at = get_utc_now()

    await db.commit()

    conversion = await _run_startup_conversion_if_needed(db, current_user.id, req.exchange_id) if req.bot_enabled else {}

    state_fa = "فعال و آماده ورود به معامله" if req.bot_enabled else "متوقف"
    return {
        "status": "success",
        "bot_enabled": req.bot_enabled,
        "message": f"ربات معامله‌گر خودکار با موفقیت {state_fa} شد.",
        **conversion
    }


@router.post("/set-capital-pct")
async def set_capital_allocation(
    req: SetCapitalPctRequest,
    current_user: User = Depends(get_current_user),
    _sub = Depends(require_active_subscription),
    db: AsyncSession = Depends(get_db)
):
    """Sets capital percentage per trade (1% to 100%). Default is 1%."""
    stmt = select(UserTradingSettings).where(
        UserTradingSettings.user_id == current_user.id,
        UserTradingSettings.exchange_id == req.exchange_id
    )
    result = await db.execute(stmt)
    settings = result.scalar_one_or_none()

    if not settings:
        settings = UserTradingSettings(
            user_id=current_user.id,
            exchange_id=req.exchange_id,
            bot_enabled=False,
            capital_allocation_pct=req.capital_allocation_pct,
            market_type="futures",
            auto_convert_to_usdt=True
        )
        db.add(settings)
    else:
        settings.capital_allocation_pct = req.capital_allocation_pct
        settings.updated_at = get_utc_now()

    await db.commit()
    return {
        "status": "success",
        "capital_allocation_pct": req.capital_allocation_pct,
        "message": f"سهم سرمایه برای هر معامله به {req.capital_allocation_pct}٪ کل موجودی تتر تغییر یافت."
    }


@router.post("/panic-close-all")
async def panic_close_all_positions(
    current_user: User = Depends(get_current_user),
    _sub = Depends(require_active_subscription),
    db: AsyncSession = Depends(get_db)
):
    """Emergency Panic Kill-Switch: Immediately halts the bot and commands all open positions to close."""
    from core.central.execution_service import CentralExecutionService
    result = await CentralExecutionService.panic_kill_switch(db, current_user.id)
    
    # Also disable bot
    stmt = select(UserTradingSettings).where(UserTradingSettings.user_id == current_user.id)
    settings_res = await db.execute(stmt)
    all_settings = settings_res.scalars().all()
    for s in all_settings:
        s.bot_enabled = False
    await db.commit()

    return {
        "status": "success",
        "message": "کلید اضطراری اجرا شد: ربات معامله‌گر متوقف گردید و دستور بستن تمامی پوزیشن‌ها به صرافی صادر شد.",
        "details": result
    }
