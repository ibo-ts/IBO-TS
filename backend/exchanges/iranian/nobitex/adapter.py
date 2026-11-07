"""Nobitex Exchange Adapter (Iran's premier crypto exchange - Spot & OCO)."""

from typing import Dict, List, Optional, Any
from core.base_exchange import BaseExchange
from core.models import (
    MarketType, OrderSide, OrderType, OrderStatus,
    Ticker, OrderBook, OrderBookEntry, Balance, AccountBalances,
    OrderRequest, OrderResponse
)
from core.exceptions import (
    ExchangeError, AuthenticationError, InsufficientFundsError,
    RateLimitError, InvalidOrderError, MarketNotSupportedError
)
from core.signature_utils import current_timestamp_ms


class NobitexExchange(BaseExchange):
    id = "nobitex"
    name = "Nobitex"
    region = "iranian"
    spot_supported = True
    futures_supported = False  # Iranian exchanges operate strictly on Spot/Instant OTC
    auth_methods = ["token", "api_key_secret"]
    supports_testnet = True  # Nobitex Testnet API (testnet.nobitex.ir / testnetapiv2.nobitex.ir)
    default_base_url = "https://api.nobitex.ir"
    testnet_spot_url = "https://testnetapiv2.nobitex.ir"
    documentation_url = "https://apidocs.nobitex.ir/"
    notes = "Nobitex is the largest cryptocurrency exchange in Iran. Supports RLS/IRT and USDT Spot pairs with official Testnet."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = "https://testnetapiv2.nobitex.ir"

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = str(unified_symbol or "").strip()
        parts = s.replace("-", "/").split("/")
        if len(parts) == 2:
            src, dst = parts[0].lower(), parts[1].lower()
            if dst in ["irt", "toman", "irr"]:
                dst = "rls"
            return f"{src}-{dst}"

        su = s.upper()
        for quote, nobi_quote in [("USDT", "usdt"), ("IRT", "rls"), ("TOMAN", "rls"), ("RLS", "rls"), ("IRR", "rls")]:
            if su.endswith(quote) and len(su) > len(quote):
                src = su[:-len(quote)].lower()
                return f"{src}-{nobi_quote}"

        if "-" in s:
            src, dst = s.lower().split("-", 1)
            if dst in ["irt", "toman", "irr"]:
                dst = "rls"
            return f"{src}-{dst}"

        return f"{s.lower()}-usdt"

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = str(exchange_symbol or "").strip().lower()
        if "-" in s:
            src, dst = s.split("-", 1)
            if dst in ("rls", "irr"):
                dst = "IRT"
            return f"{src.upper()}/{dst.upper()}"
        su = s.upper()
        for quote in ["USDT", "RLS", "IRT"]:
            if su.endswith(quote) and len(su) > len(quote):
                src = su[:-len(quote)]
                dst = "IRT" if quote in ("RLS", "IRT") else quote
                return f"{src}/{dst}"
        return exchange_symbol.upper()

    def _headers(self) -> Dict[str, str]:
        # Nobitex accepts token either as "Authorization: Token <token>" or direct API Key
        token = self.api_key or self.secret_key
        return {
            "Authorization": f"Token {token}",
            "Content-Type": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if status_code >= 400 or (isinstance(resp_data, dict) and resp_data.get("status") == "failed"):
            msg = resp_data.get("message", resp_data.get("description", str(resp_data))) if isinstance(resp_data, dict) else str(resp_data)
            code = resp_data.get("code") if isinstance(resp_data, dict) else None
            if status_code in [401, 403] or code in ["InvalidToken", "AuthenticationFailed"]:
                raise AuthenticationError(f"Nobitex Auth Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in ["InsufficientBalance"]:
                raise InsufficientFundsError(f"Nobitex Insufficient Balance: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429:
                raise RateLimitError(f"Nobitex Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Nobitex Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        nobitex_symbol = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/market/stats"
        src, dst = nobitex_symbol.split("-")
        resp = await client.get(url, params={"srcCurrency": src, "dstCurrency": dst})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        stats = data.get("stats", {})
        pair_key = f"{src}-{dst}"
        t = stats.get(pair_key, {})
        if not t:
            # Fallback if key format differs
            t = list(stats.values())[0] if stats else {}

        latest = float(t.get("latest", 0))
        # Nobitex quotes in Rials if dst is rls; standard IRT = Rials / 10
        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=latest,
            bid_price=float(t.get("bestBuy", 0)) if t.get("bestBuy") else None,
            ask_price=float(t.get("bestSell", 0)) if t.get("bestSell") else None,
            high_24h=float(t.get("dayHigh", 0)),
            low_24h=float(t.get("dayLow", 0)),
            volume_24h=float(t.get("volumeSrc", 0)),
            quote_volume_24h=float(t.get("volumeDst", 0)),
            change_24h_percent=float(t.get("dayChange", 0)),
            timestamp=current_timestamp_ms(),
            raw=t
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        nobitex_symbol = self.format_symbol(symbol, market_type)
        src, dst = nobitex_symbol.split("-")

        # Nobitex v2 orderbook endpoint
        url = f"{self.default_base_url}/v2/orderbook/{src.upper()}{dst.upper()}"
        resp = await client.get(url)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        bids = [OrderBookEntry(price=float(b[0]), quantity=float(b[1])) for b in data.get("bids", [])[:limit]]
        asks = [OrderBookEntry(price=float(a[0]), quantity=float(a[1])) for a in data.get("asks", [])[:limit]]

        return OrderBook(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            bids=bids,
            asks=asks,
            timestamp=int(data.get("lastUpdate", current_timestamp_ms()))
        )

    async def fetch_balance(self, market_type: MarketType = MarketType.SPOT) -> AccountBalances:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        url = f"{self.default_base_url}/users/wallets/list"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        for w in data.get("wallets", []):
            cur = w.get("currency", "").upper()
            bal = float(w.get("balance", 0))
            blocked = float(w.get("blockedBalance", 0))
            active = float(w.get("activeBalance", bal - blocked))
            if bal > 0:
                balances.append(Balance(
                    asset="IRT" if cur == "RLS" else cur,
                    free=active,
                    locked=blocked,
                    total=bal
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
        nobitex_symbol = self.format_symbol(order.symbol, order.market_type)
        src, dst = nobitex_symbol.split("-")

        body: Dict[str, Any] = {
            "type": order.side.value.lower(),
            "execution": "market" if order.order_type == OrderType.MARKET else "limit",
            "srcCurrency": src,
            "dstCurrency": dst,
            "amount": str(order.quantity)
        }

        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require price on Nobitex", exchange=self.id)
            body["price"] = str(order.price)

        if order.client_order_id:
            body["clientOrderId"] = order.client_order_id

        if order.params:
            body.update(order.params)

        url = f"{self.default_base_url}/market/orders/add"
        resp = await client.post(url, json=body, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        order_data = data.get("order", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(order_data.get("id")),
            client_order_id=order_data.get("clientOrderId"),
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            market_type=order.market_type,
            price=order.price,
            quantity=order.quantity,
            filled_quantity=float(order_data.get("matchedAmount", 0)),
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

        body = {
            "order": order_id,
            "status": "canceled"
        }
        if params:
            body.update(params)

        url = f"{self.default_base_url}/market/orders/update-status"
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

        url = f"{self.default_base_url}/market/orders/status"
        resp = await client.post(url, json={"id": order_id}, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        o = data.get("order", {})
        status_map = {
            "New": OrderStatus.NEW,
            "Done": OrderStatus.FILLED,
            "Canceled": OrderStatus.CANCELED,
            "PartiallyMatched": OrderStatus.PARTIALLY_FILLED
        }

        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("id", order_id)),
            symbol=symbol,
            side=OrderSide.BUY if o.get("type") == "buy" else OrderSide.SELL,
            order_type=OrderType.LIMIT if o.get("execution") == "limit" else OrderType.MARKET,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("amount", 0)),
            filled_quantity=float(o.get("matchedAmount", 0)),
            status=status_map.get(o.get("status", "New"), OrderStatus.UNKNOWN),
            timestamp=current_timestamp_ms(),
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        params = {"status": "open"}
        if symbol:
            nobitex_symbol = self.format_symbol(symbol, market_type)
            src, dst = nobitex_symbol.split("-")
            params["srcCurrency"] = src
            params["dstCurrency"] = dst

        url = f"{self.default_base_url}/market/orders/list"
        resp = await client.get(url, params=params, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data.get("orders", []):
            sym = f"{o.get('srcCurrency', '').upper()}/{o.get('dstCurrency', '').upper()}"
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("id")),
                symbol=sym,
                side=OrderSide.BUY if o.get("type") == "buy" else OrderSide.SELL,
                order_type=OrderType.LIMIT if o.get("execution") == "limit" else OrderType.MARKET,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("amount", 0)),
                filled_quantity=float(o.get("matchedAmount", 0)),
                status=OrderStatus.NEW,
                timestamp=current_timestamp_ms(),
                raw=o
            ))
        return res
