"""Toobit Exchange Adapter (Spot & USDT-M Contract Futures)."""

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


class ToobitExchange(BaseExchange):
    id = "toobit"
    name = "Toobit"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = False  # Toobit does not offer a public testnet API
    default_base_url = "https://api.toobit.com"
    futures_base_url = "https://api.toobit.com"
    testnet_spot_url = "https://api.toobit.com"  # Falls back to production
    testnet_futures_url = "https://api.toobit.com"  # Falls back to production
    documentation_url = "https://toobit-docs.github.io/apidocs/"
    notes = "Toobit Global Crypto Exchange supporting Spot trading and USDT Perpetual Contracts."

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

    def _sign_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = current_timestamp_ms()
        params["recvWindow"] = 5000
        query_string = build_query_string(params, sort=True)
        signature = hmac_sha256_hex(self.secret_key, query_string)
        params["signature"] = signature
        return params

    def _headers(self) -> Dict[str, str]:
        return {"X-BB-APIKEY": self.api_key}

    def _handle_error(self, resp_data: Any, status_code: int):
        if not isinstance(resp_data, dict):
            raise ExchangeError(f"Toobit unexpected response: {resp_data}", exchange=self.id, status_code=status_code)
        code = resp_data.get("code")
        msg = resp_data.get("msg", str(resp_data))
        if status_code >= 400 or (code is not None and code != 0 and code != 200):
            if code in [-2014, -2015, -1022, 10001]:
                raise AuthenticationError(f"Toobit Auth Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in [-2010, 10003]:
                raise InsufficientFundsError(f"Toobit Insufficient Funds: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429 or code in [-1003]:
                raise RateLimitError(f"Toobit Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Toobit Error ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        toobit_symbol = self.format_symbol(symbol, market_type)

        endpoint = "/contract/v1/ticker/24hr" if market_type == MarketType.FUTURES else "/api/v1/ticker/24hr"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params={"symbol": toobit_symbol})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        if isinstance(data, list) and len(data) > 0:
            data = data[0]

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=float(data.get("lastPrice", 0)),
            bid_price=float(data.get("bidPrice", 0)) if "bidPrice" in data else None,
            ask_price=float(data.get("askPrice", 0)) if "askPrice" in data else None,
            high_24h=float(data.get("highPrice", 0)),
            low_24h=float(data.get("lowPrice", 0)),
            volume_24h=float(data.get("volume", 0)),
            quote_volume_24h=float(data.get("quoteVolume", 0)),
            change_24h_percent=float(data.get("priceChangePercent", 0)),
            timestamp=current_timestamp_ms(),
            raw=data
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        toobit_symbol = self.format_symbol(symbol, market_type)

        endpoint = "/contract/v1/depth" if market_type == MarketType.FUTURES else "/api/v1/depth"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params={"symbol": toobit_symbol, "limit": limit})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        bids = [OrderBookEntry(price=float(b[0]), quantity=float(b[1])) for b in data.get("bids", [])]
        asks = [OrderBookEntry(price=float(a[0]), quantity=float(a[1])) for a in data.get("asks", [])]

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

        params = self._sign_params({})
        headers = self._headers()

        endpoint = "/contract/v1/account" if market_type == MarketType.FUTURES else "/api/v1/account"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        raw_list = data.get("balances", data.get("assets", []))
        for b in raw_list:
            free = float(b.get("free", b.get("availableBalance", 0)))
            locked = float(b.get("locked", b.get("frozenBalance", 0)))
            total = free + locked
            if total > 0:
                balances.append(Balance(
                    asset=b.get("asset", ""),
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
        toobit_symbol = self.format_symbol(order.symbol, order.market_type)

        params: Dict[str, Any] = {
            "symbol": toobit_symbol,
            "side": order.side.value.upper(),
            "type": order.order_type.value.upper(),
            "quantity": order.quantity
        }

        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require a price", exchange=self.id)
            params["price"] = order.price
            params["timeInForce"] = order.time_in_force.value

        if order.client_order_id:
            params["newClientOrderId"] = order.client_order_id

        if order.market_type == MarketType.FUTURES:
            if order.reduce_only:
                params["reduceOnly"] = "true"
            if order.position_side:
                params["positionSide"] = order.position_side.value.upper()

        if order.params:
            params.update(order.params)

        signed_params = self._sign_params(params)
        headers = self._headers()

        endpoint = "/contract/v1/order" if order.market_type == MarketType.FUTURES else "/api/v1/order"
        resp = await client.post(f"{self.default_base_url}{endpoint}", params=signed_params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        return OrderResponse(
            exchange=self.id,
            order_id=str(data.get("orderId")),
            client_order_id=data.get("clientOrderId"),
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
        toobit_symbol = self.format_symbol(symbol, market_type)

        req_params: Dict[str, Any] = {
            "symbol": toobit_symbol,
            "orderId": order_id
        }
        if params:
            req_params.update(params)

        signed_params = self._sign_params(req_params)
        headers = self._headers()

        endpoint = "/contract/v1/order" if market_type == MarketType.FUTURES else "/api/v1/order"
        resp = await client.delete(f"{self.default_base_url}{endpoint}", params=signed_params, headers=headers)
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
        toobit_symbol = self.format_symbol(symbol, market_type)

        params = self._sign_params({"symbol": toobit_symbol, "orderId": order_id})
        headers = self._headers()

        endpoint = "/contract/v1/order" if market_type == MarketType.FUTURES else "/api/v1/order"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        return OrderResponse(
            exchange=self.id,
            order_id=str(data.get("orderId", order_id)),
            client_order_id=data.get("clientOrderId"),
            symbol=symbol,
            side=OrderSide.BUY if data.get("side", "").upper() == "BUY" else OrderSide.SELL,
            order_type=OrderType.LIMIT if data.get("type", "").upper() == "LIMIT" else OrderType.MARKET,
            market_type=market_type,
            price=float(data.get("price", 0)),
            quantity=float(data.get("origQty", 0)),
            filled_quantity=float(data.get("executedQty", 0)),
            status=OrderStatus.FILLED if data.get("status") == "FILLED" else OrderStatus.NEW,
            timestamp=current_timestamp_ms(),
            raw=data
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        req_params: Dict[str, Any] = {}
        if symbol:
            req_params["symbol"] = self.format_symbol(symbol, market_type)

        params = self._sign_params(req_params)
        headers = self._headers()

        endpoint = "/contract/v1/openOrders" if market_type == MarketType.FUTURES else "/api/v1/openOrders"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data if isinstance(data, list) else []:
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
                quantity=float(o.get("origQty", 0)),
                filled_quantity=float(o.get("executedQty", 0)),
                status=OrderStatus.NEW,
                timestamp=current_timestamp_ms(),
                raw=o
            ))
        return res

    async def set_leverage(self, symbol: str, leverage: int, margin_type: str = "cross") -> Dict[str, Any]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        toobit_symbol = self.format_symbol(symbol, MarketType.FUTURES)

        params = self._sign_params({"symbol": toobit_symbol, "leverage": leverage})
        headers = self._headers()
        url = f"{self.default_base_url}/contract/v1/leverage"

        resp = await client.post(url, params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)
        return data

    async def fetch_positions(self, symbol: Optional[str] = None) -> List[Position]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()

        req_params: Dict[str, Any] = {}
        if symbol:
            req_params["symbol"] = self.format_symbol(symbol, MarketType.FUTURES)

        params = self._sign_params(req_params)
        headers = self._headers()
        url = f"{self.default_base_url}/contract/v1/positions"

        resp = await client.get(url, params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        positions = []
        for p in data if isinstance(data, list) else []:
            size = float(p.get("positionAmt", 0))
            if size != 0:
                side = PositionSide.LONG if size > 0 else PositionSide.SHORT
                sym = self.parse_symbol(p.get("symbol", ""))
                positions.append(Position(
                    symbol=sym,
                    exchange=self.id,
                    side=side,
                    size=abs(size),
                    entry_price=float(p.get("entryPrice", 0)),
                    mark_price=float(p.get("markPrice", 0)),
                    unrealized_pnl=float(p.get("unrealizedProfit", 0)),
                    leverage=int(p.get("leverage", 1)),
                    liquidation_price=float(p.get("liquidationPrice", 0)) if p.get("liquidationPrice") else None,
                    margin_type="cross",
                    timestamp=current_timestamp_ms(),
                    raw=p
                ))
        return positions
