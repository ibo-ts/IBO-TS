"""Bitunix Exchange Adapter (Open API - Spot & USDT-M Futures)."""

import json
import uuid
from typing import Dict, List, Optional, Any
from core.base_exchange import BaseExchange
from core.models import (
    MarketType, OrderSide, OrderType, OrderStatus, PositionSide,
    Ticker, OrderBook, OrderBookEntry, Balance, AccountBalances,
    Position, OrderRequest, OrderResponse
)
from core.exceptions import (
    ExchangeError, AuthenticationError, InsufficientFundsError,
    RateLimitError, InvalidOrderError
)
from core.signature_utils import (
    current_timestamp_ms, build_query_string, hmac_sha256_hex
)


class BitunixExchange(BaseExchange):
    id = "bitunix"
    name = "Bitunix"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = False
    default_base_url = "https://openapi.bitunix.com"
    futures_base_url = "https://fapi.bitunix.com"
    testnet_spot_url = "https://openapi.bitunix.com"  # No testnet available — falls back to production
    testnet_futures_url = "https://fapi.bitunix.com"  # No testnet available — falls back to production
    documentation_url = "https://openapi.bitunix.com/doc/"
    notes = "Bitunix Open API supporting High-speed Spot and USDT-M Perpetual Futures."

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        return unified_symbol.replace("/", "").replace("-", "").upper()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.upper()
        for quote in ["USDT", "USDC", "BTC", "ETH"]:
            if s.endswith(quote):
                base = s[:-len(quote)]
                return f"{base}/{quote}"
        return s

    def _sign(self, nonce: str, timestamp: int, query_or_body: str) -> str:
        # Bitunix Open API signature format: api-key + nonce + timestamp + payload signed by secret
        raw_msg = f"{self.api_key}{nonce}{timestamp}{query_or_body}"
        return hmac_sha256_hex(self.secret_key, raw_msg)

    def _headers(self, nonce: str, timestamp: int, signature: str) -> Dict[str, str]:
        return {
            "api-key": self.api_key,
            "nonce": nonce,
            "time-stamp": str(timestamp),
            "signature": signature,
            "Content-Type": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if not isinstance(resp_data, dict):
            raise ExchangeError(f"Bitunix unexpected response: {resp_data}", exchange=self.id, status_code=status_code)
        code = resp_data.get("code", 0)
        msg = resp_data.get("msg", "OK")
        if code != 0 and code != 200:
            if code in [401, 10001, 10002, 10003]:
                raise AuthenticationError(f"Bitunix Auth Error ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in [20001, 20002]:
                raise InsufficientFundsError(f"Bitunix Insufficient Balance: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in [429, 30001]:
                raise RateLimitError(f"Bitunix Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Bitunix Error ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        bu_symbol = self.format_symbol(symbol, market_type)

        endpoint = "/api/futures/v1/market/ticker" if market_type == MarketType.FUTURES else "/api/spot/v1/market/ticker"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params={"symbol": bu_symbol})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        t = data.get("data", {})
        if isinstance(t, list) and len(t) > 0:
            t = t[0]

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=float(t.get("lastPrice", t.get("last", 0))),
            bid_price=float(t.get("bidPrice", 0)) if t.get("bidPrice") else None,
            ask_price=float(t.get("askPrice", 0)) if t.get("askPrice") else None,
            high_24h=float(t.get("highPrice", t.get("high", 0))),
            low_24h=float(t.get("lowPrice", t.get("low", 0))),
            volume_24h=float(t.get("volume", 0)),
            quote_volume_24h=float(t.get("quoteVolume", 0)),
            change_24h_percent=float(t.get("priceChangePercent", 0)),
            timestamp=current_timestamp_ms(),
            raw=t
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        bu_symbol = self.format_symbol(symbol, market_type)

        endpoint = "/api/futures/v1/market/depth" if market_type == MarketType.FUTURES else "/api/spot/v1/market/depth"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params={"symbol": bu_symbol, "limit": limit})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        depth = data.get("data", {})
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
        ts = current_timestamp_ms()
        nonce = str(uuid.uuid4())[:8]

        endpoint = "/api/futures/v1/account" if market_type == MarketType.FUTURES else "/api/spot/v1/user/assets"
        sig = self._sign(nonce, ts, "")
        headers = self._headers(nonce, ts, sig)

        resp = await client.get(f"{self.default_base_url}{endpoint}", headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        raw_list = data.get("data", [])
        if isinstance(raw_list, dict):
            raw_list = raw_list.get("assets", [raw_list])

        for b in raw_list:
            free = float(b.get("available", b.get("free", 0)))
            locked = float(b.get("frozen", b.get("locked", 0)))
            total = free + locked
            if total > 0:
                balances.append(Balance(
                    asset=b.get("asset", b.get("currency", "")),
                    free=free,
                    locked=locked,
                    total=total
                ))

        return AccountBalances(
            exchange=self.id,
            market_type=market_type,
            balances=balances,
            timestamp=ts,
            raw=data
        )

    async def create_order(self, order: OrderRequest) -> OrderResponse:
        self.validate_market_support(order.market_type)
        self.validate_credentials()
        client = await self.get_client()
        bu_symbol = self.format_symbol(order.symbol, order.market_type)
        ts = current_timestamp_ms()
        nonce = str(uuid.uuid4())[:8]

        body: Dict[str, Any] = {
            "symbol": bu_symbol,
            "side": order.side.value.upper(),
            "type": order.order_type.value.upper(),
            "quantity": str(order.quantity)
        }

        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require a price", exchange=self.id)
            body["price"] = str(order.price)

        if order.client_order_id:
            body["clientOrderId"] = order.client_order_id

        if order.market_type == MarketType.FUTURES:
            if order.reduce_only:
                body["reduceOnly"] = True
            if order.position_side:
                body["positionSide"] = order.position_side.value.upper()
            if order.stop_price:
                body["stopPrice"] = str(order.stop_price)

        if order.params:
            body.update(order.params)

        body_str = json.dumps(body)
        endpoint = "/api/futures/v1/order/create" if order.market_type == MarketType.FUTURES else "/api/spot/v1/order/create"
        sig = self._sign(nonce, ts, body_str)
        headers = self._headers(nonce, ts, sig)

        resp = await client.post(f"{self.default_base_url}{endpoint}", content=body_str, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(res.get("orderId")),
            client_order_id=res.get("clientOrderId"),
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            market_type=order.market_type,
            price=order.price,
            quantity=order.quantity,
            status=OrderStatus.NEW,
            timestamp=ts,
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
        bu_symbol = self.format_symbol(symbol, market_type)
        ts = current_timestamp_ms()
        nonce = str(uuid.uuid4())[:8]

        body: Dict[str, Any] = {
            "symbol": bu_symbol,
            "orderId": order_id
        }
        if params:
            body.update(params)

        body_str = json.dumps(body)
        endpoint = "/api/futures/v1/order/cancel" if market_type == MarketType.FUTURES else "/api/spot/v1/order/cancel"
        sig = self._sign(nonce, ts, body_str)
        headers = self._headers(nonce, ts, sig)

        resp = await client.post(f"{self.default_base_url}{endpoint}", content=body_str, headers=headers)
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
            timestamp=ts,
            raw=data
        )

    async def fetch_order(self, symbol: str, order_id: str, market_type: MarketType = MarketType.SPOT) -> OrderResponse:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()
        bu_symbol = self.format_symbol(symbol, market_type)
        ts = current_timestamp_ms()
        nonce = str(uuid.uuid4())[:8]

        query = f"orderId={order_id}&symbol={bu_symbol}"
        sig = self._sign(nonce, ts, query)
        headers = self._headers(nonce, ts, sig)

        endpoint = "/api/futures/v1/order/detail" if market_type == MarketType.FUTURES else "/api/spot/v1/order/detail"
        resp = await client.get(f"{self.default_base_url}{endpoint}?{query}", headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        o = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("orderId", order_id)),
            client_order_id=o.get("clientOrderId"),
            symbol=symbol,
            side=OrderSide.BUY if o.get("side", "").upper() == "BUY" else OrderSide.SELL,
            order_type=OrderType.LIMIT if o.get("type", "").upper() == "LIMIT" else OrderType.MARKET,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("quantity", 0)),
            filled_quantity=float(o.get("filledQty", 0)),
            status=OrderStatus.FILLED if o.get("status") == "FILLED" else OrderStatus.NEW,
            timestamp=ts,
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()
        ts = current_timestamp_ms()
        nonce = str(uuid.uuid4())[:8]

        params = {}
        if symbol:
            params["symbol"] = self.format_symbol(symbol, market_type)

        query = build_query_string(params, sort=True)
        sig = self._sign(nonce, ts, query)
        headers = self._headers(nonce, ts, sig)

        endpoint = "/api/futures/v1/order/open" if market_type == MarketType.FUTURES else "/api/spot/v1/order/open"
        resp = await client.get(f"{self.default_base_url}{endpoint}?{query}", headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data.get("data", []):
            sym = self.parse_symbol(o.get("symbol", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("orderId")),
                client_order_id=o.get("clientOrderId"),
                symbol=sym,
                side=OrderSide.BUY if o.get("side", "").upper() == "BUY" else OrderSide.SELL,
                order_type=OrderType.LIMIT if o.get("type", "").upper() == "LIMIT" else OrderType.MARKET,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("quantity", 0)),
                filled_quantity=float(o.get("filledQty", 0)),
                status=OrderStatus.NEW,
                timestamp=ts,
                raw=o
            ))
        return res

    async def set_leverage(self, symbol: str, leverage: int, margin_type: str = "cross") -> Dict[str, Any]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        bu_symbol = self.format_symbol(symbol, MarketType.FUTURES)
        ts = current_timestamp_ms()
        nonce = str(uuid.uuid4())[:8]

        body = {
            "symbol": bu_symbol,
            "leverage": leverage
        }
        body_str = json.dumps(body)
        endpoint = "/api/futures/v1/position/leverage"
        sig = self._sign(nonce, ts, body_str)
        headers = self._headers(nonce, ts, sig)

        resp = await client.post(f"{self.default_base_url}{endpoint}", content=body_str, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)
        return data

    async def fetch_positions(self, symbol: Optional[str] = None) -> List[Position]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        ts = current_timestamp_ms()
        nonce = str(uuid.uuid4())[:8]

        params = {}
        if symbol:
            params["symbol"] = self.format_symbol(symbol, MarketType.FUTURES)

        query = build_query_string(params, sort=True)
        sig = self._sign(nonce, ts, query)
        headers = self._headers(nonce, ts, sig)

        endpoint = "/api/futures/v1/position/list"
        resp = await client.get(f"{self.default_base_url}{endpoint}?{query}", headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        positions = []
        for p in data.get("data", []):
            size = float(p.get("size", p.get("quantity", 0)))
            if size != 0:
                side = PositionSide.LONG if p.get("side", "").upper() in ["BUY", "LONG"] else PositionSide.SHORT
                sym = self.parse_symbol(p.get("symbol", ""))
                positions.append(Position(
                    symbol=sym,
                    exchange=self.id,
                    side=side,
                    size=abs(size),
                    entry_price=float(p.get("entryPrice", 0)),
                    mark_price=float(p.get("markPrice", 0)),
                    unrealized_pnl=float(p.get("unrealizedPnl", 0)),
                    leverage=int(p.get("leverage", 1)),
                    liquidation_price=float(p.get("liquidationPrice", 0)) if p.get("liquidationPrice") else None,
                    margin_type=p.get("marginType", "cross"),
                    timestamp=ts,
                    raw=p
                ))
        return positions
