"""CoinEx Exchange Adapter (V2 API - Spot & Futures)."""

import json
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


class CoinExExchange(BaseExchange):
    id = "coinex"
    name = "CoinEx"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = False  # CoinEx does not offer a public testnet API
    default_base_url = "https://api.coinex.com"
    futures_base_url = "https://api.coinex.com"
    testnet_spot_url = "https://api.coinex.com"  # Falls back to production
    testnet_futures_url = "https://api.coinex.com"  # Falls back to production
    documentation_url = "https://docs.coinex.com/api/v2"
    notes = "CoinEx V2 API with support for Spot, Margin, and USDT-M Perpetual Futures."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = self.testnet_spot_url
            self.futures_base_url = self.testnet_futures_url

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        return unified_symbol.replace("/", "").replace("-", "").upper()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.upper()
        for quote in ["USDT", "USDC", "BTC", "ETH"]:
            if s.endswith(quote):
                base = s[:-len(quote)]
                return f"{base}/{quote}"
        return s

    def _sign(self, method: str, path: str, body_or_query: str, timestamp: int) -> str:
        # CoinEx V2 signature: METHOD + request_path + body/query + timestamp
        message = f"{method.upper()}{path}{body_or_query}{timestamp}"
        return hmac_sha256_hex(self.secret_key, message).lower()

    def _headers(self, sign: str, timestamp: int) -> Dict[str, str]:
        return {
            "X-COINEX-KEY": self.api_key,
            "X-COINEX-SIGN": sign,
            "X-COINEX-TIMESTAMP": str(timestamp),
            "Content-Type": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if not isinstance(resp_data, dict):
            raise ExchangeError(f"CoinEx unexpected response: {resp_data}", exchange=self.id, status_code=status_code)
        code = resp_data.get("code", 0)
        msg = resp_data.get("message", "OK")
        if code != 0:
            if code in [40001, 40002, 40003, 40004, 40005]:
                raise AuthenticationError(f"CoinEx Auth Error ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in [3008, 3108, 3600]:
                raise InsufficientFundsError(f"CoinEx Insufficient Balance: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in [40014, 40015]:
                raise RateLimitError(f"CoinEx Rate Limit ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"CoinEx Error ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        market = self.format_symbol(symbol, market_type)

        endpoint = "/v2/futures/ticker" if market_type == MarketType.FUTURES else "/v2/spot/ticker"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params={"market": market})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        ticker_list = data.get("data", [])
        if not ticker_list:
            raise ExchangeError(f"No ticker found for {symbol}", exchange=self.id)
        t = ticker_list[0]

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=float(t.get("last", 0)),
            bid_price=float(t.get("bid_price", 0)) if t.get("bid_price") else None,
            ask_price=float(t.get("ask_price", 0)) if t.get("ask_price") else None,
            high_24h=float(t.get("high", 0)),
            low_24h=float(t.get("low", 0)),
            volume_24h=float(t.get("volume", 0)),
            quote_volume_24h=float(t.get("value", 0)),
            change_24h_percent=float(t.get("open", 0)),
            timestamp=current_timestamp_ms(),
            raw=t
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        market = self.format_symbol(symbol, market_type)

        endpoint = "/v2/futures/depth" if market_type == MarketType.FUTURES else "/v2/spot/depth"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params={"market": market, "limit": limit})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        depth = data.get("data", {}).get("depth", {})
        bids = [OrderBookEntry(price=float(b[0]), quantity=float(b[1])) for b in depth.get("bids", [])]
        asks = [OrderBookEntry(price=float(a[0]), quantity=float(a[1])) for a in depth.get("asks", [])]

        return OrderBook(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            bids=bids,
            asks=asks,
            timestamp=int(data.get("data", {}).get("updated_at", current_timestamp_ms()))
        )

    async def fetch_balance(self, market_type: MarketType = MarketType.SPOT) -> AccountBalances:
        self.validate_credentials()
        client = await self.get_client()
        ts = current_timestamp_ms()

        path = "/v2/assets/futures/balance" if market_type == MarketType.FUTURES else "/v2/assets/spot/balance"
        sign = self._sign("GET", path, "", ts)
        headers = self._headers(sign, ts)

        resp = await client.get(f"{self.default_base_url}{path}", headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        for b in data.get("data", []):
            free = float(b.get("available", 0))
            locked = float(b.get("frozen", 0))
            total = free + locked
            if total > 0:
                balances.append(Balance(
                    asset=b.get("ccy", ""),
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
        market = self.format_symbol(order.symbol, order.market_type)
        ts = current_timestamp_ms()

        body: Dict[str, Any] = {
            "market": market,
            "market_type": "FUTURES" if order.market_type == MarketType.FUTURES else "SPOT",
            "side": order.side.value.lower(),
            "type": order.order_type.value.lower(),
            "amount": str(order.quantity)
        }

        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require a price", exchange=self.id)
            body["price"] = str(order.price)

        if order.client_order_id:
            body["client_id"] = order.client_order_id

        path = "/v2/futures/order" if order.market_type == MarketType.FUTURES else "/v2/spot/order"
        body_str = json.dumps(body)
        sign = self._sign("POST", path, body_str, ts)
        headers = self._headers(sign, ts)

        resp = await client.post(f"{self.default_base_url}{path}", content=body_str, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(res.get("order_id")),
            client_order_id=res.get("client_id"),
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            market_type=order.market_type,
            price=order.price,
            quantity=order.quantity,
            filled_quantity=float(res.get("filled_amount", 0)),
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
        market = self.format_symbol(symbol, market_type)
        ts = current_timestamp_ms()

        path = "/v2/futures/cancel-order" if market_type == MarketType.FUTURES else "/v2/spot/cancel-order"
        body: Dict[str, Any] = {
            "market": market,
            "market_type": "FUTURES" if market_type == MarketType.FUTURES else "SPOT",
            "order_id": int(order_id) if order_id.isdigit() else order_id
        }
        body_str = json.dumps(body)
        sign = self._sign("POST", path, body_str, ts)
        headers = self._headers(sign, ts)

        resp = await client.post(f"{self.default_base_url}{path}", content=body_str, headers=headers)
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
        market = self.format_symbol(symbol, market_type)
        ts = current_timestamp_ms()

        path = "/v2/futures/order-status" if market_type == MarketType.FUTURES else "/v2/spot/order-status"
        params = {"market": market, "order_id": order_id}
        query_str = f"?market={market}&order_id={order_id}"
        sign = self._sign("GET", f"{path}{query_str}", "", ts)
        headers = self._headers(sign, ts)

        resp = await client.get(f"{self.default_base_url}{path}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        o = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("order_id", order_id)),
            client_order_id=o.get("client_id"),
            symbol=symbol,
            side=OrderSide.BUY if o.get("side") == "buy" else OrderSide.SELL,
            order_type=OrderType.LIMIT if o.get("type") == "limit" else OrderType.MARKET,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("amount", 0)),
            filled_quantity=float(o.get("filled_amount", 0)),
            status=OrderStatus.FILLED if o.get("status") == "filled" else OrderStatus.NEW,
            timestamp=ts,
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()
        ts = current_timestamp_ms()

        path = "/v2/futures/pending-order" if market_type == MarketType.FUTURES else "/v2/spot/pending-order"
        params: Dict[str, Any] = {"market_type": "FUTURES" if market_type == MarketType.FUTURES else "SPOT"}
        if symbol:
            params["market"] = self.format_symbol(symbol, market_type)

        query_str = build_query_string(params, sort=True)
        sign = self._sign("GET", f"{path}?{query_str}", "", ts)
        headers = self._headers(sign, ts)

        resp = await client.get(f"{self.default_base_url}{path}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data.get("data", []):
            sym = self.parse_symbol(o.get("market", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("order_id")),
                client_order_id=o.get("client_id"),
                symbol=sym,
                side=OrderSide.BUY if o.get("side") == "buy" else OrderSide.SELL,
                order_type=OrderType.LIMIT if o.get("type") == "limit" else OrderType.MARKET,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("amount", 0)),
                filled_quantity=float(o.get("filled_amount", 0)),
                status=OrderStatus.NEW,
                timestamp=ts,
                raw=o
            ))
        return res

    async def set_leverage(self, symbol: str, leverage: int, margin_type: str = "cross") -> Dict[str, Any]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        market = self.format_symbol(symbol, MarketType.FUTURES)
        ts = current_timestamp_ms()

        path = "/v2/futures/adjust-position-leverage"
        body = {
            "market": market,
            "market_type": "FUTURES",
            "margin_mode": "isolated" if margin_type == "isolated" else "cross",
            "leverage": leverage
        }
        body_str = json.dumps(body)
        sign = self._sign("POST", path, body_str, ts)
        headers = self._headers(sign, ts)

        resp = await client.post(f"{self.default_base_url}{path}", content=body_str, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)
        return data

    async def fetch_positions(self, symbol: Optional[str] = None) -> List[Position]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        ts = current_timestamp_ms()

        path = "/v2/futures/pending-position"
        params: Dict[str, Any] = {"market_type": "FUTURES"}
        if symbol:
            params["market"] = self.format_symbol(symbol, MarketType.FUTURES)

        query_str = build_query_string(params, sort=True)
        sign = self._sign("GET", f"{path}?{query_str}", "", ts)
        headers = self._headers(sign, ts)

        resp = await client.get(f"{self.default_base_url}{path}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        positions = []
        for p in data.get("data", []):
            amt = float(p.get("open_interest", p.get("amount", 0)))
            if amt != 0:
                side = PositionSide.LONG if p.get("side") == "long" else PositionSide.SHORT
                sym = self.parse_symbol(p.get("market", ""))
                positions.append(Position(
                    symbol=sym,
                    exchange=self.id,
                    side=side,
                    size=abs(amt),
                    entry_price=float(p.get("open_price", 0)),
                    mark_price=float(p.get("settle_price", 0)),
                    unrealized_pnl=float(p.get("unrealized_pnl", 0)),
                    leverage=int(p.get("leverage", 1)),
                    liquidation_price=float(p.get("liq_price", 0)) if p.get("liq_price") else None,
                    margin_type=p.get("margin_mode", "cross"),
                    timestamp=ts,
                    raw=p
                ))
        return positions
