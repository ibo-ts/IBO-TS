"""Bit24 Exchange Adapter (Prominent Iranian Crypto Brokerage & Market Platform)."""

from typing import Dict, List, Optional, Any
from core.base_exchange import BaseExchange
from core.models import (
    MarketType, OrderSide, OrderType, OrderStatus,
    Ticker, OrderBook, OrderBookEntry, Balance, AccountBalances,
    OrderRequest, OrderResponse
)
from core.exceptions import (
    ExchangeError, AuthenticationError, InsufficientFundsError,
    RateLimitError, InvalidOrderError
)
from core.signature_utils import current_timestamp_ms


class Bit24Exchange(BaseExchange):
    id = "bit24"
    name = "Bit24"
    region = "iranian"
    spot_supported = True
    futures_supported = False
    auth_methods = ["token", "api_key_secret"]
    supports_testnet = False  # Bit24 does not offer a public testnet API
    default_base_url = "https://api.bit24.cash"
    documentation_url = "https://bit24.cash/api-docs"
    testnet_spot_url = "https://api.bit24.cash"  # Falls back to production
    testnet_futures_url = "https://api.bit24.cash"  # Falls back to production
    notes = "Bit24 provides instantaneous crypto purchases, Spot trading, and cold wallet custody."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = self.testnet_spot_url
            self.futures_base_url = self.testnet_futures_url

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        # e.g. BTC/IRT -> BTCIRT
        return unified_symbol.replace("/", "").replace("-", "").upper()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.upper()
        for quote in ["IRT", "USDT", "RLS"]:
            if s.endswith(quote):
                base = s[:-len(quote)]
                return f"{base}/{quote}"
        return s

    def _headers(self) -> Dict[str, str]:
        token = self.api_key or self.secret_key
        return {
            "Authorization": f"Bearer {token}",
            "X-API-KEY": token,
            "Content-Type": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if status_code >= 400:
            msg = resp_data.get("message", resp_data.get("error", str(resp_data))) if isinstance(resp_data, dict) else str(resp_data)
            if status_code in [401, 403]:
                raise AuthenticationError(f"Bit24 Auth Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429:
                raise RateLimitError(f"Bit24 Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Bit24 Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        clean = symbol.replace("-", "/").replace("_", "/")
        if "/" in clean:
            base = clean.split("/")[0].upper()
        else:
            base = clean.upper()
            for quote in ["USDT", "IRT", "TOMAN", "RLS"]:
                if base.endswith(quote) and len(base) > len(quote):
                    base = base[:-len(quote)]
                    break

        url = f"{self.default_base_url}/api/v1/market/prices"
        resp = await client.get(url)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        target = None
        for item in data.get("data", data if isinstance(data, list) else []):
            if item.get("symbol", "").upper() == base or item.get("coin", "").upper() == base:
                target = item
                break

        if not target:
            raise ExchangeError(
                f"Symbol {symbol} (base: {base}) not found on {self.name}",
                exchange=self.id
            )

        price = float(target.get("price", target.get("buy_price", 0))) if target else 0.0

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=price,
            bid_price=float(target.get("buy_price", price)) if target else None,
            ask_price=float(target.get("sell_price", price)) if target else None,
            high_24h=float(target.get("high_24h", 0)) if target else None,
            low_24h=float(target.get("low_24h", 0)) if target else None,
            volume_24h=float(target.get("volume_24h", 0)) if target else None,
            quote_volume_24h=None,
            change_24h_percent=float(target.get("change_24h", 0)) if target else None,
            timestamp=current_timestamp_ms(),
            raw=target
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        b24_symbol = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/api/v1/market/depth"
        resp = await client.get(url, params={"symbol": b24_symbol, "limit": limit})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        depth = data.get("data", data)
        bids = [OrderBookEntry(price=float(b[0]), quantity=float(b[1])) for b in depth.get("bids", [])]
        asks = [OrderBookEntry(price=float(a[0]), quantity=float(a[1])) for a in depth.get("asks", [])]

        return OrderBook(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            bids=bids,
            asks=asks,
            timestamp=current_timestamp_ms()
        )

    async def fetch_balance(self, market_type: MarketType = MarketType.SPOT) -> AccountBalances:
        self.validate_credentials()
        client = await self.get_client()

        url = f"{self.default_base_url}/api/v1/user/wallets"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        for w in data.get("data", data if isinstance(data, list) else []):
            cur = w.get("currency", w.get("symbol", "")).upper()
            total = float(w.get("total", w.get("balance", 0)))
            free = float(w.get("available", total))
            locked = total - free
            if total > 0:
                balances.append(Balance(
                    asset="IRT" if cur in ["TOMAN", "RLS"] else cur,
                    free=free,
                    locked=locked,
                    total=total
                ))

        return AccountBalances(
            exchange=self.id,
            market_type=market_type,
            balances=balances,
            timestamp=current_timestamp_ms(),
            raw=data
        )

    async def create_order(self, order: OrderRequest) -> OrderResponse:
        self.validate_market_support(order.market_type)
        self.validate_credentials()
        client = await self.get_client()
        b24_symbol = self.format_symbol(order.symbol, order.market_type)

        body: Dict[str, Any] = {
            "symbol": b24_symbol,
            "side": order.side.value.lower(),
            "type": order.order_type.value.lower(),
            "amount": str(order.quantity)
        }
        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require a price on Bit24", exchange=self.id)
            body["price"] = str(order.price)

        url = f"{self.default_base_url}/api/v1/order/create"
        resp = await client.post(url, json=body, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(res.get("order_id", res.get("id"))),
            client_order_id=order.client_order_id,
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            market_type=order.market_type,
            price=order.price,
            quantity=order.quantity,
            status=OrderStatus.NEW,
            timestamp=current_timestamp_ms(),
            raw=data
        )

    async def cancel_order(
        self,
        symbol: str,
        order_id: str,
        market_type: MarketType = MarketType.SPOT,
        params: Optional[Dict[str, Any]] = None
    ) -> OrderResponse:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        body = {"order_id": order_id}
        url = f"{self.default_base_url}/api/v1/order/cancel"
        resp = await client.post(url, json=body, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        return OrderResponse(
            exchange=self.id,
            order_id=order_id,
            symbol=symbol,
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            market_type=market_type,
            quantity=0.0,
            status=OrderStatus.CANCELED,
            timestamp=current_timestamp_ms(),
            raw=data
        )

    async def fetch_order(self, symbol: str, order_id: str, market_type: MarketType = MarketType.SPOT) -> OrderResponse:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        url = f"{self.default_base_url}/api/v1/order/detail"
        resp = await client.get(url, params={"order_id": order_id}, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        o = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("order_id", order_id)),
            symbol=symbol,
            side=OrderSide.BUY if o.get("side") == "buy" else OrderSide.SELL,
            order_type=OrderType.LIMIT,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("amount", 0)),
            filled_quantity=float(o.get("filled_amount", 0)),
            status=OrderStatus.FILLED if o.get("status") == "done" else OrderStatus.NEW,
            timestamp=current_timestamp_ms(),
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        params = {}
        if symbol:
            params["symbol"] = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/api/v1/order/open"
        resp = await client.get(url, params=params, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data.get("data", []):
            sym = self.parse_symbol(o.get("symbol", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("order_id")),
                symbol=sym,
                side=OrderSide.BUY if o.get("side") == "buy" else OrderSide.SELL,
                order_type=OrderType.LIMIT,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("amount", 0)),
                filled_quantity=0.0,
                status=OrderStatus.NEW,
                timestamp=current_timestamp_ms(),
                raw=o
            ))
        return res
