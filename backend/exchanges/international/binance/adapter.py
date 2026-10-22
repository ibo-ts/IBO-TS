"""Binance Exchange Adapter (Spot & USD-M Futures)."""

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


class BinanceExchange(BaseExchange):
    id = "binance"
    name = "Binance"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = True
    default_base_url = "https://api.binance.com"
    futures_base_url = "https://fapi.binance.com"
    documentation_url = "https://binance-docs.github.io/apidocs/spot/en/"
    notes = "World's largest cryptocurrency exchange. Supports Spot, Cross/Isolated Margin, and USD-M / Coin-M Futures."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = "https://testnet.binance.vision"
            self.futures_base_url = "https://testnet.binancefuture.com"

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        # BTC/USDT -> BTCUSDT
        return unified_symbol.replace("/", "").replace("-", "").upper()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.upper()
        for quote in ["USDT", "USDC", "FDUSD", "BUSD", "BTC", "ETH"]:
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
        return {"X-MBX-APIKEY": self.api_key}

    def _handle_error(self, resp_data: Any, status_code: int):
        if status_code >= 400:
            msg = resp_data.get("msg", str(resp_data)) if isinstance(resp_data, dict) else str(resp_data)
            code = resp_data.get("code") if isinstance(resp_data, dict) else None
            if code in [-2014, -2015, -1022]:
                raise AuthenticationError(f"Binance Auth Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif code in [-2010]:
                raise InsufficientFundsError(f"Binance Insufficient Funds: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429 or code in [-1003]:
                raise RateLimitError(f"Binance Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Binance Error ({code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        binance_symbol = self.format_symbol(symbol, market_type)

        base_url = self.futures_base_url if market_type == MarketType.FUTURES else self.default_base_url
        endpoint = "/fapi/v1/ticker/24hr" if market_type == MarketType.FUTURES else "/api/v3/ticker/24hr"

        resp = await client.get(f"{base_url}{endpoint}", params={"symbol": binance_symbol})
        data = resp.json()
        self._handle_error(data, resp.status_code)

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
            timestamp=int(data.get("closeTime", current_timestamp_ms())),
            raw=data
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        binance_symbol = self.format_symbol(symbol, market_type)

        base_url = self.futures_base_url if market_type == MarketType.FUTURES else self.default_base_url
        endpoint = "/fapi/v1/depth" if market_type == MarketType.FUTURES else "/api/v3/depth"

        resp = await client.get(f"{base_url}{endpoint}", params={"symbol": binance_symbol, "limit": limit})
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
            timestamp=int(data.get("E", current_timestamp_ms()))
        )

    async def fetch_balance(self, market_type: MarketType = MarketType.SPOT) -> AccountBalances:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        params = self._sign_params({})
        headers = self._headers()

        if market_type == MarketType.SPOT:
            url = f"{self.default_base_url}/api/v3/account"
            resp = await client.get(url, params=params, headers=headers)
            data = resp.json()
            self._handle_error(data, resp.status_code)

            balances = []
            for b in data.get("balances", []):
                free = float(b.get("free", 0))
                locked = float(b.get("locked", 0))
                total = free + locked
                if total > 0:
                    balances.append(Balance(asset=b["asset"], free=free, locked=locked, total=total))

            return AccountBalances(
                exchange=self.id,
                market_type=market_type,
                balances=balances,
                timestamp=current_timestamp_ms(),
                raw=data
            )
        else:
            url = f"{self.futures_base_url}/fapi/v2/balance"
            resp = await client.get(url, params=params, headers=headers)
            data = resp.json()
            self._handle_error(data, resp.status_code)

            balances = []
            for b in data:
                total = float(b.get("balance", 0))
                free = float(b.get("availableBalance", 0))
                locked = total - free
                if total > 0:
                    balances.append(Balance(asset=b.get("asset", ""), free=free, locked=locked, total=total))

            return AccountBalances(
                exchange=self.id,
                market_type=market_type,
                balances=balances,
                timestamp=current_timestamp_ms(),
                raw={"balances": data}
            )

    async def create_order(self, order: OrderRequest) -> OrderResponse:
        self.validate_market_support(order.market_type)
        self.validate_credentials()
        client = await self.get_client()
        binance_symbol = self.format_symbol(order.symbol, order.market_type)

        params: Dict[str, Any] = {
            "symbol": binance_symbol,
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

        # Futures specific options
        if order.market_type == MarketType.FUTURES:
            if order.reduce_only:
                params["reduceOnly"] = "true"
            if order.position_side and order.position_side != PositionSide.BOTH:
                params["positionSide"] = order.position_side.value.upper()
            if order.stop_price:
                params["stopPrice"] = order.stop_price

        if order.params:
            params.update(order.params)

        signed_params = self._sign_params(params)
        headers = self._headers()

        base_url = self.futures_base_url if order.market_type == MarketType.FUTURES else self.default_base_url
        endpoint = "/fapi/v1/order" if order.market_type == MarketType.FUTURES else "/api/v3/order"

        resp = await client.post(f"{base_url}{endpoint}", params=signed_params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        status_map = {
            "NEW": OrderStatus.NEW,
            "PARTIALLY_FILLED": OrderStatus.PARTIALLY_FILLED,
            "FILLED": OrderStatus.FILLED,
            "CANCELED": OrderStatus.CANCELED,
            "REJECTED": OrderStatus.REJECTED,
            "EXPIRED": OrderStatus.EXPIRED
        }

        return OrderResponse(
            exchange=self.id,
            order_id=str(data.get("orderId")),
            client_order_id=data.get("clientOrderId"),
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            market_type=order.market_type,
            price=float(data.get("price", 0)) if "price" in data else order.price,
            quantity=float(data.get("origQty", order.quantity)),
            filled_quantity=float(data.get("executedQty", 0)),
            status=status_map.get(data.get("status", "NEW"), OrderStatus.UNKNOWN),
            timestamp=int(data.get("transactTime", data.get("updateTime", current_timestamp_ms()))),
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
        binance_symbol = self.format_symbol(symbol, market_type)

        req_params: Dict[str, Any] = {
            "symbol": binance_symbol,
            "orderId": order_id
        }
        if params:
            req_params.update(params)

        signed_params = self._sign_params(req_params)
        headers = self._headers()

        base_url = self.futures_base_url if market_type == MarketType.FUTURES else self.default_base_url
        endpoint = "/fapi/v1/order" if market_type == MarketType.FUTURES else "/api/v3/order"

        resp = await client.delete(f"{base_url}{endpoint}", params=signed_params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        return OrderResponse(
            exchange=self.id,
            order_id=str(data.get("orderId", order_id)),
            client_order_id=data.get("clientOrderId"),
            symbol=symbol,
            side=OrderSide.BUY if data.get("side", "").upper() == "BUY" else OrderSide.SELL,
            order_type=OrderType.LIMIT,
            market_type=market_type,
            price=float(data.get("price", 0)),
            quantity=float(data.get("origQty", 0)),
            filled_quantity=float(data.get("executedQty", 0)),
            status=OrderStatus.CANCELED,
            timestamp=current_timestamp_ms(),
            raw=data
        )

    async def fetch_order(self, symbol: str, order_id: str, market_type: MarketType = MarketType.SPOT) -> OrderResponse:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()
        binance_symbol = self.format_symbol(symbol, market_type)

        params = self._sign_params({"symbol": binance_symbol, "orderId": order_id})
        headers = self._headers()

        base_url = self.futures_base_url if market_type == MarketType.FUTURES else self.default_base_url
        endpoint = "/fapi/v1/order" if market_type == MarketType.FUTURES else "/api/v3/order"

        resp = await client.get(f"{base_url}{endpoint}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        status_map = {
            "NEW": OrderStatus.NEW,
            "PARTIALLY_FILLED": OrderStatus.PARTIALLY_FILLED,
            "FILLED": OrderStatus.FILLED,
            "CANCELED": OrderStatus.CANCELED,
            "REJECTED": OrderStatus.REJECTED,
            "EXPIRED": OrderStatus.EXPIRED
        }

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
            status=status_map.get(data.get("status", "NEW"), OrderStatus.UNKNOWN),
            timestamp=int(data.get("time", data.get("updateTime", current_timestamp_ms()))),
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

        base_url = self.futures_base_url if market_type == MarketType.FUTURES else self.default_base_url
        endpoint = "/fapi/v1/openOrders" if market_type == MarketType.FUTURES else "/api/v3/openOrders"

        resp = await client.get(f"{base_url}{endpoint}", params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data:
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
                timestamp=int(o.get("time", o.get("updateTime", current_timestamp_ms()))),
                raw=o
            ))
        return res

    async def fetch_max_leverage(self, symbol: str) -> Optional[int]:
        """Exchange-allowed max initial leverage for a futures market (real API)."""
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        binance_symbol = self.format_symbol(symbol, MarketType.FUTURES)

        params = self._sign_params({"symbol": binance_symbol})
        resp = await client.get(f"{self.futures_base_url}/fapi/v1/leverageBracket",
                                params=params, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)
        if isinstance(data, list) and data:
            brackets = data[0].get("brackets") or []
            if brackets:
                return int(float(brackets[0].get("initialLeverage", 0)) or 0)
        return None

    async def set_leverage(self, symbol: str, leverage: int, margin_type: str = "cross") -> Dict[str, Any]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        binance_symbol = self.format_symbol(symbol, MarketType.FUTURES)

        params = self._sign_params({"symbol": binance_symbol, "leverage": leverage})
        headers = self._headers()
        url = f"{self.futures_base_url}/fapi/v1/leverage"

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
        url = f"{self.futures_base_url}/fapi/v2/positionRisk"

        resp = await client.get(url, params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        positions = []
        for p in data:
            amt = float(p.get("positionAmt", 0))
            if amt != 0:
                side = PositionSide.LONG if amt > 0 else PositionSide.SHORT
                sym = self.parse_symbol(p.get("symbol", ""))
                positions.append(Position(
                    symbol=sym,
                    exchange=self.id,
                    side=side,
                    size=abs(amt),
                    entry_price=float(p.get("entryPrice", 0)),
                    mark_price=float(p.get("markPrice", 0)),
                    unrealized_pnl=float(p.get("unRealizedProfit", 0)),
                    leverage=int(p.get("leverage", 1)),
                    liquidation_price=float(p.get("liquidationPrice", 0)),
                    margin_type=p.get("marginType", "cross"),
                    isolated_margin=float(p.get("isolatedMargin", 0)),
                    timestamp=int(p.get("updateTime", current_timestamp_ms())),
                    raw=p
                ))
        return positions
