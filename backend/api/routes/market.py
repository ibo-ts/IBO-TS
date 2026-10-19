"""Universal Full-Option Market Data routes for all 18 exchanges."""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List, Dict, Any
from core.models import MarketType, ApiResponse, Ticker, OrderBook, Kline, PublicTrade, MarketPair, ServerTimeResponse
from core.exceptions import ExchangeError
from exchanges.registry import create_exchange_instance, list_all_exchanges

router = APIRouter(prefix="/api/v1/market", tags=["Market Data (Spot & Futures)"])


@router.get("/ticker", response_model=ApiResponse)
async def get_ticker(
    exchange: str = Query(..., description="Exchange identifier, e.g. binance, nobitex, bybit, bitunix"),
    symbol: str = Query(..., description="Trading pair, e.g. BTC/USDT or BTC/IRT"),
    market_type: MarketType = Query(MarketType.SPOT, description="Market type: spot or futures")
):
    """Fetches real-time 24h ticker (price, high, low, volume) from any exchange."""
    try:
        ex = create_exchange_instance(exchange)
        async with ex:
            ticker = await ex.fetch_ticker(symbol, market_type)
            return ApiResponse(
                success=True,
                data=ticker.model_dump(),
                message=f"Ticker for {symbol} on {ex.name} ({market_type.value}) retrieved."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tickers", response_model=ApiResponse)
async def get_all_tickers(
    exchange: str = Query(..., description="Exchange identifier"),
    market_type: MarketType = Query(MarketType.SPOT, description="Market type: spot or futures")
):
    """Fetches 24h tickers across all active markets on the exchange."""
    try:
        ex = create_exchange_instance(exchange)
        async with ex:
            tickers = await ex.fetch_tickers(market_type)
            return ApiResponse(
                success=True,
                data=[t.model_dump() for t in tickers],
                message=f"Retrieved {len(tickers)} tickers from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/orderbook", response_model=ApiResponse)
async def get_orderbook(
    exchange: str = Query(..., description="Exchange identifier"),
    symbol: str = Query(..., description="Trading pair, e.g. BTC/USDT or BTC/IRT"),
    market_type: MarketType = Query(MarketType.SPOT, description="Market type: spot or futures"),
    limit: int = Query(20, ge=1, le=100, description="Order book depth limit")
):
    """Fetches real-time Order Book market depth (bids and asks) from any exchange."""
    try:
        ex = create_exchange_instance(exchange)
        async with ex:
            book = await ex.fetch_order_book(symbol, market_type, limit)
            return ApiResponse(
                success=True,
                data=book.model_dump(),
                message=f"Order book for {symbol} on {ex.name} ({market_type.value}) retrieved."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trades", response_model=ApiResponse)
async def get_recent_trades(
    exchange: str = Query(..., description="Exchange identifier"),
    symbol: str = Query(..., description="Trading pair"),
    market_type: MarketType = Query(MarketType.SPOT, description="Market type: spot or futures"),
    limit: int = Query(50, ge=1, le=500, description="Number of recent trades to return")
):
    """Fetches recent public trades executed on the market."""
    try:
        ex = create_exchange_instance(exchange)
        async with ex:
            trades = await ex.fetch_trades(symbol, limit, market_type)
            return ApiResponse(
                success=True,
                data=[t.model_dump() for t in trades],
                message=f"Retrieved {len(trades)} recent trades for {symbol} on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/klines", response_model=ApiResponse)
async def get_candlesticks(
    exchange: str = Query(..., description="Exchange identifier"),
    symbol: str = Query(..., description="Trading pair, e.g. BTC/USDT"),
    interval: str = Query("1h", description="Candle interval: 1m, 5m, 15m, 1h, 4h, 1d"),
    limit: int = Query(100, ge=1, le=1000, description="Number of candles"),
    start_time: Optional[int] = Query(None, description="Start timestamp in ms"),
    end_time: Optional[int] = Query(None, description="End timestamp in ms"),
    market_type: MarketType = Query(MarketType.SPOT, description="Market type: spot or futures")
):
    """Fetches historical candlestick / OHLCV chart data."""
    try:
        ex = create_exchange_instance(exchange)
        async with ex:
            klines = await ex.fetch_klines(symbol, interval, limit, start_time, end_time, market_type)
            return ApiResponse(
                success=True,
                data=[k.model_dump() for k in klines],
                message=f"Retrieved {len(klines)} klines for {symbol} ({interval}) on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/time", response_model=ApiResponse)
async def get_server_time(
    exchange: str = Query(..., description="Exchange identifier")
):
    """Fetches official exchange server timestamp for clock drift synchronization."""
    try:
        ex = create_exchange_instance(exchange)
        async with ex:
            server_time = await ex.fetch_server_time()
            return ApiResponse(
                success=True,
                data=server_time.model_dump(),
                message=f"Server time retrieved for {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/markets", response_model=ApiResponse)
async def get_markets(
    exchange: str = Query(..., description="Exchange identifier")
):
    """Fetches active trading rules, pairs, precisions, and minimum order sizes."""
    try:
        ex = create_exchange_instance(exchange)
        async with ex:
            markets = await ex.fetch_markets()
            return ApiResponse(
                success=True,
                data=[m.model_dump() for m in markets],
                message=f"Retrieved {len(markets)} active market pairs for {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/connectivity", response_model=ApiResponse)
async def check_connectivity(
    exchange: Optional[str] = Query(None, description="Optional exchange ID to check single exchange, or omit to check all")
):
    """Pings exchanges and returns online/latency status."""
    try:
        if exchange:
            ex = create_exchange_instance(exchange)
            async with ex:
                res = await ex.check_connection()
                return ApiResponse(success=True, data=res, message=f"Connectivity checked for {exchange}")
        else:
            all_caps = list_all_exchanges()
            results = []
            for cap in all_caps:
                ex = create_exchange_instance(cap.exchange_id)
                async with ex:
                    res = await ex.check_connection()
                    results.append(res)
            return ApiResponse(success=True, data=results, message="Connectivity checked for all exchanges")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
