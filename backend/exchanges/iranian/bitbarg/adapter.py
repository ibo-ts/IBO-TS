"""Bitbarg Exchange Adapter (Leading Iranian Instant Crypto Brokerage Platform)."""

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


class BitbargExchange(BaseExchange):
    id = "bitbarg"
    name = "Bitbarg"
    region = "iranian"
    spot_supported = True
    futures_supported = False
    auth_methods = ["token", "api_key_secret"]
    supports_testnet = False
    default_base_url = "https://api.bitbarg.com"
    documentation_url = "https://bitbarg.com/api"
    notes = "Bitbarg is one of Iran's most popular instant crypto purchase and OTC swap services."

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        # e.g. BTC/IRT -> BTC, BTCUSDT -> BTC
        clean = unified_symbol.replace("-", "/").replace("_", "/")
        if "/" in clean:
            return clean.split("/")[0].upper()
        s = clean.upper()
        for quote in ["USDT", "IRT", "TOMAN", "RLS"]:
            if s.endswith(quote) and len(s) > len(quote):
                return s[:-len(quote)]
        return s

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.upper()
        if "/" in s:
            return s
        return f"{s}/IRT"

    def _headers(self) -> Dict[str, str]:
        token = self.api_key or self.secret_key
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if status_code >= 400:
            msg = resp_data.get("message", resp_data.get("error", str(resp_data))) if isinstance(resp_data, dict) else str(resp_data)
            if status_code in [401, 403]:
                raise AuthenticationError(f"Bitbarg Auth Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429:
                raise RateLimitError(f"Bitbarg Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Bitbarg Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        coin = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/api/v1/currencies/prices"
        resp = await client.get(url)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        target = None
        for item in data.get("data", data if isinstance(data, list) else []):
            if item.get("symbol", "").upper() == coin or item.get("coin", "").upper() == coin:
                target = item
                break

        if not target:
            raise ExchangeError(
                f"Symbol {symbol} (coin: {coin}) not found on {self.name}",
                exchange=self.id
            )

        buy_price = float(target.get("buy_price", target.get("price", 0))) if target else 0.0
        sell_price = float(target.get("sell_price", target.get("price", 0))) if target else 0.0

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=buy_price,
            bid_price=buy_price,
            ask_price=sell_price,
            high_24h=None,
            low_24h=None,
            volume_24h=None,
            quote_volume_24h=None,
            change_24h_percent=float(target.get("change", 0)) if target else None,
            timestamp=current_timestamp_ms(),
            raw=target
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        t = await self.fetch_ticker(symbol, market_type)
        bids = [OrderBookEntry(price=t.bid_price or t.last_price, quantity=1.0)]
        asks = [OrderBookEntry(price=t.ask_price or t.last_price, quantity=1.0)]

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

        url = f"{self.default_base_url}/api/v1/wallets"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        for w in data.get("data", data if isinstance(data, list) else []):
            cur = w.get("currency", w.get("coin", "")).upper()
            total = float(w.get("balance", 0))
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
        coin = self.format_symbol(order.symbol, order.market_type)

        body = {
            "coin": coin,
            "type": order.side.value.lower(),
            "amount": str(order.quantity)
        }
        if order.price:
            body["price"] = str(order.price)

        url = f"{self.default_base_url}/api/v1/orders/create"
        resp = await client.post(url, json=body, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = data.get("data", data)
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

        url = f"{self.default_base_url}/api/v1/orders/cancel"
        resp = await client.post(url, json={"order_id": order_id}, headers=self._headers())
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

        url = f"{self.default_base_url}/api/v1/orders/detail"
        resp = await client.get(url, params={"order_id": order_id}, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        o = data.get("data", data)
        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("order_id", order_id)),
            symbol=symbol,
            side=OrderSide.BUY if o.get("type") == "buy" else OrderSide.SELL,
            order_type=OrderType.LIMIT,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("amount", 0)),
            filled_quantity=float(o.get("amount", 0)),
            status=OrderStatus.FILLED,
            timestamp=current_timestamp_ms(),
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        url = f"{self.default_base_url}/api/v1/orders/active"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data.get("data", data if isinstance(data, list) else []):
            sym = self.parse_symbol(o.get("coin", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("id")),
                symbol=sym,
                side=OrderSide.BUY if o.get("type") == "buy" else OrderSide.SELL,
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
