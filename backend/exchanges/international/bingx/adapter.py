"""BingX Exchange Adapter (Spot & Perpetual Swap Futures)."""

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


class BingXExchange(BaseExchange):
    id = "bingx"
    name = "BingX"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = False  # BingX does not offer a public testnet API
    default_base_url = "https://open-api.bingx.com"
    futures_base_url = "https://open-api.bingx.com"
    testnet_spot_url = "https://open-api.bingx.com"  # Falls back to production
    testnet_futures_url = "https://open-api.bingx.com"  # Falls back to production
    documentation_url = "https://bingx-api.github.io/docs/"
    notes = "BingX Open API supporting Spot, Copy Trading, and Perpetual Swap Futures."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = self.testnet_spot_url
            self.futures_base_url = self.testnet_futures_url

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        # Standard format on BingX is BTC-USDT
        return unified_symbol.replace("/", "-").upper()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        return exchange_symbol.replace("-", "/").upper()

    def _sign_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["timestamp"] = current_timestamp_ms()
        params["recvWindow"] = 5000
        query_string = build_query_string(params, sort=True)
        signature = hmac_sha256_hex(self.secret_key, query_string)
        params["signature"] = signature
        return params

    def _headers(self) -> Dict[str, str]:
        return {"X-BX-APIKEY": self.api_key}

    def _handle_error(self, resp_data: Any, status_code: int):
        if not isinstance(resp_data, dict):
            raise ExchangeError(f"BingX unexpected response: {resp_data}", exchange=self.id, status_code=status_code)
        code = resp_data.get("code", 0)
        msg = resp_data.get("msg", "OK")
        if code != 0:
            if code in [100001, 100002, 100003, 100412]:
                raise AuthenticationError(f"BingX Auth Error ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in [100204, 100410, 80014]:
                raise InsufficientFundsError(f"BingX Insufficient Funds ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in [100440, 100441]:
                raise RateLimitError(f"BingX Rate Limit ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"BingX Error ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        bx_symbol = self.format_symbol(symbol, market_type)

        endpoint = "/openApi/swap/v2/quote/ticker" if market_type == MarketType.FUTURES else "/openApi/spot/v1/ticker/24hr"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params={"symbol": bx_symbol})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        t = data.get("data", {})
        if isinstance(t, list) and len(t) > 0:
            t = t[0]

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=float(t.get("lastPrice", 0)),
            bid_price=float(t.get("bidPrice", 0)) if t.get("bidPrice") else None,
            ask_price=float(t.get("askPrice", 0)) if t.get("askPrice") else None,
            high_24h=float(t.get("highPrice", 0)),
            low_24h=float(t.get("lowPrice", 0)),
            volume_24h=float(t.get("volume", 0)),
            quote_volume_24h=float(t.get("quoteVolume", 0)),
            change_24h_percent=float(t.get("priceChangePercent", 0)),
            timestamp=current_timestamp_ms(),
            raw=t
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        bx_symbol = self.format_symbol(symbol, market_type)

        endpoint = "/openApi/swap/v2/quote/depth" if market_type == MarketType.FUTURES else "/openApi/spot/v1/market/depth"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params={"symbol": bx_symbol, "limit": limit})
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

        params = self._sign_params({})
        headers = self._headers()

        if market_type == MarketType.SPOT:
            url = f"{self.default_base_url}/openApi/spot/v1/account/balance"
            resp = await client.get(url, params=params, headers=headers)
            data = resp.json()
            self._handle_error(data, resp.status_code)

            balances = []
            for b in data.get("data", {}).get("balances", []):
                free = float(b.get("free", 0))
                locked = float(b.get("locked", 0))
                total = free + locked
                if total > 0:
                    balances.append(Balance(asset=b.get("asset", ""), free=free, locked=locked, total=total))

            return AccountBalances(
                exchange=self.id,
                market_type=market_type,
                balances=balances,
                timestamp=current_timestamp_ms(),
                raw=data
            )
        else:
            url = f"{self.default_base_url}/openApi/swap/v2/user/balance"
            resp = await client.get(url, params=params, headers=headers)
            data = resp.json()
            self._handle_error(data, resp.status_code)

            balances = []
            for b in data.get("data", []):
                free = float(b.get("availableMargin", 0))
                total = float(b.get("balance", 0))
                locked = total - free
                if total > 0:
                    balances.append(Balance(asset=b.get("asset", ""), free=free, locked=locked, total=total))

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
        bx_symbol = self.format_symbol(order.symbol, order.market_type)

        params: Dict[str, Any] = {
            "symbol": bx_symbol,
            "side": order.side.value.upper(),
            "type": order.order_type.value.upper(),
        }

        if order.market_type == MarketType.SPOT:
            endpoint = "/openApi/spot/v1/trade/order"
            params["quantity"] = order.quantity
            if order.order_type == OrderType.LIMIT:
                if not order.price:
                    raise InvalidOrderError("Limit orders require a price", exchange=self.id)
                params["price"] = order.price
        else:
            endpoint = "/openApi/swap/v2/trade/order"
            params["quantity"] = order.quantity
            if order.order_type == OrderType.LIMIT:
                if not order.price:
                    raise InvalidOrderError("Limit orders require a price", exchange=self.id)
                params["price"] = order.price
            if order.position_side:
                params["positionSide"] = order.position_side.value.upper()
            if order.reduce_only:
                params["reduceOnly"] = "true"

        if order.client_order_id:
            params["clientOrderID"] = order.client_order_id

        if order.params:
            params.update(order.params)

        signed_params = self._sign_params(params)
        headers = self._headers()

        resp = await client.post(f"{self.default_base_url}{endpoint}", params=signed_params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(res.get("orderId")),
            client_order_id=res.get("clientOrderID"),
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            market_type=order.market_type,
            price=order.price,
            quantity=order.quantity,
            filled_quantity=float(res.get("executedQty", 0)),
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
        bx_symbol = self.format_symbol(symbol, market_type)

        req_params: Dict[str, Any] = {"symbol": bx_symbol, "orderId": order_id}
        if params:
            req_params.update(params)

        signed_params = self._sign_params(req_params)
        headers = self._headers()

        if market_type == MarketType.SPOT:
            endpoint = "/openApi/spot/v1/trade/cancel"
            resp = await client.post(f"{self.default_base_url}{endpoint}", params=signed_params, headers=headers)
        else:
            endpoint = "/openApi/swap/v2/trade/order"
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
        bx_symbol = self.format_symbol(symbol, market_type)

        params = self._sign_params({"symbol": bx_symbol, "orderId": order_id})
        headers = self._headers()

        endpoint = "/openApi/swap/v2/trade/order" if market_type == MarketType.FUTURES else "/openApi/spot/v1/trade/order"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        o = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("orderId", order_id)),
            client_order_id=o.get("clientOrderID"),
            symbol=symbol,
            side=OrderSide.BUY if o.get("side", "").upper() == "BUY" else OrderSide.SELL,
            order_type=OrderType.LIMIT if o.get("type", "").upper() == "LIMIT" else OrderType.MARKET,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("origQty", 0)),
            filled_quantity=float(o.get("executedQty", 0)),
            status=OrderStatus.FILLED if o.get("status") == "FILLED" else OrderStatus.NEW,
            timestamp=current_timestamp_ms(),
            raw=o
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

        endpoint = "/openApi/swap/v2/trade/openOrders" if market_type == MarketType.FUTURES else "/openApi/spot/v1/trade/openOrders"
        resp = await client.get(f"{self.default_base_url}{endpoint}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        orders = data.get("data", {}).get("orders", data.get("data", []))
        res = []
        for o in orders:
            sym = self.parse_symbol(o.get("symbol", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("orderId")),
                client_order_id=o.get("clientOrderID"),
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
        bx_symbol = self.format_symbol(symbol, MarketType.FUTURES)

        params = self._sign_params({
            "symbol": bx_symbol,
            "leverage": leverage,
            "side": "BOTH"
        })
        headers = self._headers()
        url = f"{self.default_base_url}/openApi/swap/v2/trade/leverage"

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
        url = f"{self.default_base_url}/openApi/swap/v2/user/positions"

        resp = await client.get(url, params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        positions = []
        for p in data.get("data", []):
            amt = float(p.get("positionAmt", 0))
            if amt != 0:
                side = PositionSide.LONG if amt > 0 else PositionSide.SHORT
                sym = self.parse_symbol(p.get("symbol", ""))
                positions.append(Position(
                    symbol=sym,
                    exchange=self.id,
                    side=side,
                    size=abs(amt),
                    entry_price=float(p.get("avgPrice", 0)),
                    mark_price=float(p.get("markPrice", 0)),
                    unrealized_pnl=float(p.get("unrealizedProfit", 0)),
                    leverage=int(p.get("leverage", 1)),
                    liquidation_price=float(p.get("liquidationPrice", 0)) if p.get("liquidationPrice") else None,
                    margin_type=p.get("marginType", "cross"),
                    timestamp=current_timestamp_ms(),
                    raw=p
                ))
        return positions
