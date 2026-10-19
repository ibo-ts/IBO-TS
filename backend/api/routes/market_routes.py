"""Market exchange rates and live currency conversion endpoints."""

from fastapi import APIRouter
from core.market_service import get_live_usdt_toman_rate

router = APIRouter(prefix="/api/v1/market", tags=["Market & Currency Rates"])


@router.get("/usdt-rate")
async def get_usdt_rate_endpoint():
    """Returns the live price of 1 USDT in Toman and Rial with 60-second TTL."""
    return await get_live_usdt_toman_rate()
