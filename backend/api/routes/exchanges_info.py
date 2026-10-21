"""Exchange information, developer guides, and complete system datasheet routes."""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from core.models import ExchangeCapabilities, ApiResponse
from exchanges.registry import list_all_exchanges, get_exchange_class

router = APIRouter(prefix="/api/v1/exchanges", tags=["Exchanges Directory & Datasheet"])


@router.get("", response_model=ApiResponse)
async def get_all_exchanges():
    """List all 18 supported exchanges with their complete feature matrices (Spot/Futures/Auth)."""
    exchanges = list_all_exchanges()
    return ApiResponse(
        success=True,
        data=[e.model_dump() for e in exchanges],
        message="Supported exchanges retrieved successfully."
    )


@router.get("/datasheet", response_model=ApiResponse)
async def get_system_datasheet():
    """
    Returns the complete, authoritative machine-readable technical datasheet of the entire system.
    Covers all 18 exchanges, endpoint matrix, cryptographic signing algorithms, and gateway specifications.
    """
    exchanges = list_all_exchanges()
    
    datasheet = {
        "system_name": "IBO-TS Multi-Exchange Backend Trading Gateway",
        "version": "2.0.0",
        "architecture": "Hexagonal Adapter Gateway with Unified Model Normalization",
        "total_exchanges": len(exchanges),
        "breakdown": {
            "international_count": 9,
            "iranian_count": 9,
            "spot_enabled_count": 18,
            "futures_enabled_count": 9,
            "otc_enabled_count": 9
        },
        "exchanges": [
            {
                "id": e.exchange_id,
                "name": e.name,
                "region": e.region,
                "spot": e.spot_supported,
                "futures": e.futures_supported,
                "auth_methods": e.auth_methods,
                "testnet": e.supports_testnet,
                "base_url": e.default_base_url,
                "futures_url": e.futures_base_url,
                "docs_url": e.documentation_url
            }
            for e in exchanges
        ],
        "endpoint_catalog": [
            {"method": "GET", "path": "/api/v1/market/ticker", "group": "Market Data", "auth": False, "description": "24h real-time price ticker"},
            {"method": "GET", "path": "/api/v1/market/tickers", "group": "Market Data", "auth": False, "description": "All 24h market tickers for exchange"},
            {"method": "GET", "path": "/api/v1/market/orderbook", "group": "Market Data", "auth": False, "description": "L2 order book depth (bids & asks)"},
            {"method": "GET", "path": "/api/v1/market/trades", "group": "Market Data", "auth": False, "description": "Recent public trade executions"},
            {"method": "GET", "path": "/api/v1/market/klines", "group": "Market Data", "auth": False, "description": "Historical OHLCV candlesticks"},
            {"method": "GET", "path": "/api/v1/market/time", "group": "Market Data", "auth": False, "description": "Official exchange server timestamp"},
            {"method": "GET", "path": "/api/v1/market/markets", "group": "Market Data", "auth": False, "description": "Trading rules, pairs, and precisions"},
            {"method": "GET", "path": "/api/v1/market/connectivity", "group": "Market Data", "auth": False, "description": "Exchange latency and ping health"},
            {"method": "POST", "path": "/api/v1/trade/spot/order", "group": "Spot Trading", "auth": True, "description": "Create Limit/Market/Stop Spot order"},
            {"method": "POST", "path": "/api/v1/trade/spot/batch-orders", "group": "Spot Trading", "auth": True, "description": "Batch place multiple Spot orders"},
            {"method": "POST", "path": "/api/v1/trade/spot/cancel", "group": "Spot Trading", "auth": True, "description": "Cancel single Spot order by ID"},
            {"method": "POST", "path": "/api/v1/trade/spot/cancel-all", "group": "Spot Trading", "auth": True, "description": "Mass cancel all open Spot orders"},
            {"method": "POST", "path": "/api/v1/trade/spot/order-status", "group": "Spot Trading", "auth": True, "description": "Query Spot order fill status"},
            {"method": "POST", "path": "/api/v1/trade/spot/open-orders", "group": "Spot Trading", "auth": True, "description": "List all open Spot orders"},
            {"method": "POST", "path": "/api/v1/trade/spot/order-history", "group": "Spot Trading", "auth": True, "description": "Historical Spot closed orders"},
            {"method": "POST", "path": "/api/v1/trade/spot/my-trades", "group": "Spot Trading", "auth": True, "description": "User execution fills & fee audit"},
            {"method": "POST", "path": "/api/v1/trade/futures/order", "group": "Futures Trading", "auth": True, "description": "Create Futures order with leverage"},
            {"method": "POST", "path": "/api/v1/trade/futures/batch-orders", "group": "Futures Trading", "auth": True, "description": "Batch place multiple Futures orders"},
            {"method": "POST", "path": "/api/v1/trade/futures/cancel", "group": "Futures Trading", "auth": True, "description": "Cancel single Futures order"},
            {"method": "POST", "path": "/api/v1/trade/futures/cancel-all", "group": "Futures Trading", "auth": True, "description": "Mass cancel open Futures orders"},
            {"method": "POST", "path": "/api/v1/trade/futures/order-status", "group": "Futures Trading", "auth": True, "description": "Query Futures order status"},
            {"method": "POST", "path": "/api/v1/trade/futures/open-orders", "group": "Futures Trading", "auth": True, "description": "List open Futures orders"},
            {"method": "POST", "path": "/api/v1/trade/futures/positions", "group": "Futures Trading", "auth": True, "description": "Active positions, PnL, liquidation"},
            {"method": "POST", "path": "/api/v1/trade/futures/leverage", "group": "Futures Trading", "auth": True, "description": "Adjust leverage multiplier (1x-125x)"},
            {"method": "POST", "path": "/api/v1/trade/futures/margin-mode", "group": "Futures Trading", "auth": True, "description": "Set Cross vs Isolated margin mode"},
            {"method": "GET", "path": "/api/v1/trade/futures/funding-rate", "group": "Futures Trading", "auth": False, "description": "Perpetual contract funding rate"},
            {"method": "POST", "path": "/api/v1/trade/otc/quote", "group": "OTC & Iranian", "auth": False, "description": "Guaranteed instant OTC Toman quote"},
            {"method": "POST", "path": "/api/v1/trade/otc/order", "group": "OTC & Iranian", "auth": True, "description": "Execute instant OTC swap"},
            {"method": "POST", "path": "/api/v1/account/balances", "group": "Account & Wallet", "auth": True, "description": "Unified Spot & Futures balances"},
            {"method": "POST", "path": "/api/v1/account/deposit-address", "group": "Account & Wallet", "auth": True, "description": "Generate crypto deposit address"},
            {"method": "POST", "path": "/api/v1/account/transactions", "group": "Account & Wallet", "auth": True, "description": "Deposit & withdrawal audit trail"},
            {"method": "POST", "path": "/api/v1/bot/webhook", "group": "Bot Connector", "auth": True, "description": "Universal Webhook (TradingView/Custom)"},
            {"method": "POST", "path": "/api/v1/bot/telegram-command", "group": "Bot Connector", "auth": True, "description": "Telegram bot command interpreter"},
            {"method": "POST", "path": "/api/v1/vault/users", "group": "Credential Vault", "auth": True, "description": "Sync/register user (Email, Google SSO, One-Click)"},
            {"method": "POST", "path": "/api/v1/vault/credentials", "group": "Credential Vault", "auth": True, "description": "Save, edit, replace AES-256 encrypted exchange credentials"},
            {"method": "GET", "path": "/api/v1/vault/credentials/{user_id}", "group": "Credential Vault", "auth": True, "description": "List all configured exchanges for a user (masked)"},
            {"method": "DELETE", "path": "/api/v1/vault/credentials/{user_id}/{exchange_id}", "group": "Credential Vault", "auth": True, "description": "Delete user exchange credentials"},
            {"method": "POST", "path": "/api/v1/vault/credentials/{user_id}/{exchange_id}/verify", "group": "Credential Vault", "auth": True, "description": "Test live connection with stored credentials"},
            {"method": "POST", "path": "/api/v1/central/user-order", "group": "Central Relay", "auth": True, "description": "Execute trade order for user via vault credentials"},
            {"method": "POST", "path": "/api/v1/central/close-position", "group": "Central Relay", "auth": True, "description": "Close active futures position (full/partial)"},
            {"method": "POST", "path": "/api/v1/central/kill-switch", "group": "Central Relay", "auth": True, "description": "Emergency mass cancel all open orders across user exchanges"},
            {"method": "GET", "path": "/api/v1/central/portfolio/{user_id}", "group": "Central Relay", "auth": True, "description": "Calculate aggregate portfolio NAV, balances, and PnL"},
            {"method": "WS", "path": "/ws/portfolio/{user_id}", "group": "WebSocket Stream", "auth": True, "description": "Real-time continuous portfolio and position PnL stream (Bearer token required)"},
            {"method": "WS", "path": "/ws/central", "group": "WebSocket Stream", "auth": False, "description": "Inter-service event broadcast bus"}
        ],
        "cryptographic_signing": {
            "HMAC_SHA256": ["Binance", "Bybit", "CoinEx", "BingX", "Bitunix", "Toobit", "LBank", "Gate.io", "HTX"],
            "HMAC_SHA512": ["Gate.io v4 alternative", "Custom institutional sub-accounts"],
            "TOKEN_HEADER": ["Nobitex (Token)", "Ramzinex", "Bitpin", "ArzPlus", "AbanTether", "Bit24", "Bitbarg", "OKExchange", "Rastin"]
        },
        "vault_encryption": "AES-256 (Fernet) with SHA-256 derived master key"
    }

    return ApiResponse(
        success=True,
        data=datasheet,
        message="System datasheet retrieved successfully."
    )


@router.get("/{exchange_id}", response_model=ApiResponse)
async def get_exchange_details(exchange_id: str):
    """Get capabilities and technical settings for a specific exchange."""
    try:
        cls = get_exchange_class(exchange_id)
        instance = cls()
        return ApiResponse(
            success=True,
            data=instance.get_capabilities().model_dump(),
            message=f"Details for {instance.name} retrieved successfully."
        )
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{exchange_id}/guide", response_model=ApiResponse)
async def get_exchange_connection_guide(exchange_id: str):
    """
    Returns step-by-step developer and robot integration guide for this specific exchange.
    Includes exact HTTP headers, authentication scheme, endpoint paths, and copy-paste code snippets.
    """
    try:
        cls = get_exchange_class(exchange_id)
        instance = cls()
        caps = instance.get_capabilities()

        guide_data: Dict[str, Any] = {
            "exchange_id": caps.exchange_id,
            "name": caps.name,
            "region": caps.region,
            "spot_supported": caps.spot_supported,
            "futures_supported": caps.futures_supported,
            "official_documentation": caps.documentation_url,
            "default_base_url": caps.default_base_url,
            "futures_base_url": caps.futures_base_url,
            "branding": {
                "exchange_logo_url": caps.logo_url,
                "cobrand_banner_url": caps.cobrand_logo_url,
                "user_brand_name": "IBO-TS TRADING SIGNALS",
                "user_brand_logo_url": caps.user_brand_logo_url
            },
            "auth_scheme": {
                "auth_methods": caps.auth_methods,
                "required_credentials": ["api_key", "secret_key"] if "api_key_secret" in caps.auth_methods else ["token"]
            },
            "how_to_connect_bot": {
                "direct_api_description": f"Directly interact with {caps.name} using this adapter or proxy via this Multi-Exchange Gateway API.",
                "gateway_endpoints": {
                    "spot_order": "POST /api/v1/trade/spot/order",
                    "futures_order": "POST /api/v1/trade/futures/order" if caps.futures_supported else "N/A (Market not supported)",
                    "cancel_order": "POST /api/v1/trade/spot/cancel",
                    "balance": "POST /api/v1/account/balances",
                    "ticker": f"GET /api/v1/market/ticker?exchange={caps.exchange_id}&symbol=BTC/USDT",
                    "orderbook": f"GET /api/v1/market/orderbook?exchange={caps.exchange_id}&symbol=BTC/USDT",
                    "webhook": "POST /api/v1/bot/webhook"
                },
                "code_samples": {
                    "curl": f"""# 1. Place Spot Order via Gateway:
curl -X POST http://localhost:8000/api/v1/trade/spot/order \\
  -H "Content-Type: application/json" \\
  -d '{{
    "exchange": "{caps.exchange_id}",
    "symbol": "BTC/USDT",
    "side": "buy",
    "order_type": "limit",
    "quantity": 0.001,
    "price": 60000.0,
    "credentials": {{
      "api_key": "YOUR_API_KEY",
      "secret_key": "YOUR_SECRET_KEY"
    }}
  }}'""",
                    "python": f"""import httpx
import asyncio

async def place_order():
    url = "http://localhost:8000/api/v1/trade/spot/order"
    payload = {{
        "exchange": "{caps.exchange_id}",
        "symbol": "BTC/USDT",
        "side": "buy",
        "order_type": "limit",
        "quantity": 0.001,
        "price": 60000.0,
        "credentials": {{
            "api_key": "YOUR_API_KEY",
            "secret_key": "YOUR_SECRET_KEY"
        }}
    }}
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, json=payload)
        print("Response:", resp.json())

asyncio.run(place_order())""",
                    "javascript": f"""// Node.js / JavaScript Fetch Example
async function placeOrder() {{
  const response = await fetch("http://localhost:8000/api/v1/trade/spot/order", {{
    method: "POST",
    headers: {{ "Content-Type": "application/json" }},
    body: JSON.stringify({{
      exchange: "{caps.exchange_id}",
      symbol: "BTC/USDT",
      side: "buy",
      order_type: "limit",
      quantity: 0.001,
      price: 60000.0,
      credentials: {{
        api_key: "YOUR_API_KEY",
        secret_key: "YOUR_SECRET_KEY"
      }}
    }})
  }});
  const data = await response.json();
  console.log(data);
}}
placeOrder();"""
                }
            }
        }

        return ApiResponse(
            success=True,
            data=guide_data,
            message=f"Integration guide for {caps.name} generated successfully."
        )
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
