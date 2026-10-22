from fastapi import Depends
"""Account, Balances, Wallet, and Deposit Management Endpoints."""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from core.models import (
    MarketType, ApiResponse, AccountBalances, ExchangeCredentials,
    DepositAddressRequest, DepositAddressResponse, TransactionHistoryRequest,
    TransactionRecord
)
from core.exceptions import ExchangeError
from api.routes.auth_routes import get_current_user
from api.routes.subscription_routes import require_active_subscription
from exchanges.registry import create_exchange_instance

router = APIRouter(prefix="/api/v1/account", tags=["Account & Wallet"],
    dependencies=[
        Depends(get_current_user),
        Depends(require_active_subscription),
    ])


class FetchBalanceQuery(BaseModel):
    exchange: str
    market_type: MarketType = Field(default=MarketType.SPOT, description="spot or futures")
    credentials: ExchangeCredentials


@router.post("/balances", response_model=ApiResponse)
async def get_account_balances(req: FetchBalanceQuery = Body(...)):
    """Fetches real-time asset balances (Free, Locked, Total) across Spot or Futures accounts."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            balances = await ex.fetch_balance(market_type=req.market_type)
            return ApiResponse(
                success=True,
                data=balances.model_dump(),
                message=f"Balances fetched for {ex.name} ({req.market_type.value})."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/deposit-address", response_model=ApiResponse)
async def get_deposit_address(req: DepositAddressRequest = Body(...)):
    """Fetches or generates a blockchain deposit address for a specific cryptocurrency and network."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            addr = await ex.get_deposit_address(asset=req.asset, network=req.network)
            return ApiResponse(
                success=True,
                data=addr.model_dump(),
                message=f"Deposit address for {req.asset} on {ex.name} retrieved."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transactions", response_model=ApiResponse)
async def get_transaction_history(req: TransactionHistoryRequest = Body(...)):
    """Fetches deposit and withdrawal history for the account."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            txs = await ex.fetch_transactions(asset=req.asset, tx_type=req.type, limit=req.limit)
            return ApiResponse(
                success=True,
                data=[t.model_dump() for t in txs],
                message=f"Retrieved {len(txs)} transactions from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
