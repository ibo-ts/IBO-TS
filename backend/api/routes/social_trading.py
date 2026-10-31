"""
Social Trading & Copy Trading API
==================================
Social trading features: follow traders, copy trades, leaderboards.
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc

from core.config import settings
from core.vault.database import get_db
from core.vault.models import User, Subscription
from api.routes.auth_routes import get_current_user


router = APIRouter(prefix="/api/v1/social", tags=["Social Trading"])


class TraderProfile(BaseModel):
    user_id: str
    username: str
    display_name: str
    avatar_url: Optional[str]
    total_followers: int
    total_copiers: int
    total_pnl_pct: float
    win_rate: float
    sharpe_ratio: float
    max_drawdown: float
    total_trades: int
    avg_holding_time_hours: float
    risk_score: float
    is_verified: bool
    joined_at: datetime
    bio: Optional[str]
    preferred_exchanges: List[str]
    preferred_symbols: List[str]


class CopySettings(BaseModel):
    trader_id: str
    allocation_pct: float = Field(..., ge=1, le=100, description="Percentage of capital to allocate")
    max_position_size_pct: float = Field(default=5.0, ge=1, le=20)
    stop_loss_pct: float = Field(default=2.0, ge=0.5, le=10)
    take_profit_pct: float = Field(default=5.0, ge=1, le=20)
    max_concurrent_positions: int = Field(default=3, ge=1, le=10)
    copy_sl_tp: bool = True
    copy_entry: bool = True
    auto_close_on_trader_close: bool = True


class CopyPosition(BaseModel):
    id: str
    trader_id: str
    copier_id: str
    symbol: str
    side: str
    entry_price: float
    current_price: float
    size: float
    pnl_pct: float
    pnl_usdt: float
    entry_time: datetime
    status: str  # open, closed, partial
    copied_from_trade_id: Optional[str]


class LeaderboardEntry(BaseModel):
    rank: int
    trader: TraderProfile
    period_return_pct: float
    period_start: datetime
    period_end: datetime


class CopyTradeRequest(BaseModel):
    trader_id: str
    settings: CopySettings


class CopyTradeResponse(BaseModel):
    success: bool
    message: str
    copy_id: Optional[str] = None


# In-memory storage (replace with DB in production)
trader_profiles_db: Dict[str, Dict] = {}
copy_settings_db: Dict[str, Dict] = {}
copy_positions_db: Dict[str, List[Dict]] = {}
followers_db: Dict[str, List[str]] = {}  # trader_id -> [follower_ids]
copiers_db: Dict[str, List[str]] = {}  # copier_id -> [trader_ids]


def get_mock_trader_profile(user_id: str) -> TraderProfile:
    """Mock trader profile - replace with real DB query."""
    return TraderProfile(
        user_id=user_id,
        username=f"trader_{user_id[:8]}",
        display_name=f"Trader {user_id[:8]}",
        avatar_url=None,
        total_followers=1247,
        total_copiers=342,
        total_pnl_pct=127.5,
        win_rate=68.5,
        sharpe_ratio=2.34,
        max_drawdown=12.3,
        total_trades=1247,
        avg_holding_time_hours=4.5,
        risk_score=3.2,
        is_verified=True,
        joined_at=datetime(2024, 1, 15),
        bio="تجربه ۵ ساله در ترید الگوریتمی، تخصص در فیوچرز BTC/ETH",
        preferred_exchanges=["Binance", "Bybit", "Nobitex"],
        preferred_symbols=["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    )


@router.get("/traders", response_model=List[TraderProfile])
async def get_top_traders(
    limit: int = Query(default=20, le=100),
    sort_by: str = Query(default="total_pnl_pct", pattern="^(total_pnl_pct|win_rate|sharpe_ratio|followers|copiers)$"),
    period: str = Query(default="30d", pattern="^(7d|30d|90d|all)$"),
    min_copiers: int = Query(default=10, ge=0),
    verified_only: bool = Query(default=True),
):
    """
    Get leaderboard of top traders.
    """
    # Mock data - replace with real DB query
    traders = []
    for i in range(min(limit, 50)):
        user_id = f"usr_trader_{i+1:04d}"
        trader = get_mock_trader_profile(f"usr_trader_{i+1:04d}")
        trader.total_pnl_pct = round(150 - i * 2.5, 1)
        trader.win_rate = round(70 - i * 0.5, 1)
        trader.total_followers = 1500 - i * 30
        trader.total_copiers = 400 - i * 8
        if trader.total_copiers >= min_copiers:
            traders.append(trader)
    
    return traders[:limit]


@router.get("/traders/{trader_id}", response_model=TraderProfile)
async def get_trader_profile(
    trader_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Get detailed trader profile.
    """
    # Check if user is following
    is_following = False  # Check from DB
    
    profile = get_mock_trader_profile(trader_id)
    return profile


@router.post("/traders/{trader_id}/follow", response_model=dict)
async def follow_trader(
    trader_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Follow a trader to get notifications.
    """
    user_id = current_user["id"]
    # Add to followers DB
    if trader_id not in followers_db:
        followers_db[trader_id] = []
    if user_id not in followers_db[trader_id]:
        followers_db[trader_id].append(user_id)
    
    return {"success": True, "message": "تریدر با موفقیت دنبال شد"}


@router.delete("/traders/{trader_id}/follow", response_model=dict)
async def unfollow_trader(
    trader_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Unfollow a trader.
    """
    user_id = current_user["id"]
    if trader_id in followers_db and user_id in followers_db[trader_id]:
        followers_db[trader_id].remove(user_id)
    
    return {"success": True, "message": "تریدر لغو دنبال شد"}


@router.post("/copy/start", response_model=CopyTradeResponse)
async def start_copy_trading(
    request: CopyTradeRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Start copying a trader's trades.
    """
    user_id = current_user["id"]
    trader_id = request.trader_id
    
    # Check if trader exists
    # Check if user already copying this trader
    if user_id in copiers_db.get(trader_id, []):
        return CopyTradeResponse(
            success=False,
            message="شما در حال حاضر این تریدر را کپی می‌کنید"
        )
    
    # Validate settings
    settings = request.settings
    if settings.allocation_pct > 20:
        return CopyTradeResponse(
            success=False,
            message="حداکثر تخصیص ۲۰٪ سرمایه مجاز است"
        )
    
    # Create copy relationship
    if trader_id not in copiers_db:
        copiers_db[trader_id] = []
    copiers_db[trader_id].append(user_id)
    
    if user_id not in copy_settings_db:
        copy_settings_db[user_id] = {}
    copy_settings_db[user_id][trader_id] = settings.dict()
    
    # Generate copy ID
    copy_id = f"copy_{current_user['id']}_{trader_id}_{int(datetime.now(timezone.utc).timestamp())}"
    
    return CopyTradeResponse(
        success=True,
        message="کپی ترید با موفقیت آغاز شد",
        copy_id=copy_id
    )


@router.post("/copy/stop", response_model=CopyTradeResponse)
async def stop_copy_trading(
    trader_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Stop copying a trader.
    """
    user_id = current_user["id"]
    
    if trader_id in copiers_db and user_id in copiers_db[trader_id]:
        copiers_db[trader_id].remove(user_id)
    
    if user_id in copy_settings_db and trader_id in copy_settings_db[user_id]:
        del copy_settings_db[user_id][trader_id]
    
    return CopyTradeResponse(
        success=True,
        message="کپی ترید با موفقیت متوقف شد"
    )


@router.get("/copy/active", response_model=List[dict])
async def get_active_copies(
    current_user: dict = Depends(get_current_user),
):
    """
    Get all active copy trading relationships.
    """
    user_id = current_user["id"]
    active = []
    
    for trader_id, settings in copy_settings_db.get(user_id, {}).items():
        active.append({
            "trader_id": trader_id,
            "settings": settings,
            "started_at": datetime.now(timezone.utc).isoformat(),  # Placeholder
            "total_pnl_pct": 12.5,  # Placeholder
            "total_trades": 47,  # Placeholder
        })
    
    return active


@router.get("/leaderboard", response_model=List[dict])
async def get_leaderboard(
    period: str = Query(default="30d", pattern="^(7d|30d|90d|all)$"),
    limit: int = Query(default=10, le=50),
):
    """
    Get trader leaderboard for a period.
    """
    # Mock leaderboard
    leaderboard = []
    for i in range(min(limit, 20)):
        user_id = f"usr_top_{i+1:04d}"
        trader = get_mock_trader_profile(user_id)
        leaderboard.append({
            "rank": i + 1,
            "trader": trader.dict(),
            "period_return_pct": round(45.5 - i * 1.8, 1),
            "period": period
        })
    
    return leaderboard