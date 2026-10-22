"""Bybit Exchange Adapter (V5 Unified Trading API - Spot & Linear/Inverse Futures)."""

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


class BybitExchange(BaseExchange):
    id = "bybit"
    name = "Bybit"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = True
    default_base_url = "https://api.bybit.com"
    futures_base_url = "https://api.bybit.com"
    documentation_url = "https://bybit-exchange.github.io/docs/v5/intro"
    notes = "Bybit V5 Unified Trading API supporting Spot, USDT Linear Futures, Inverse, and Options."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = "https://api-testnet.bybit.com"
            self.futures_base_url = "https://api-testnet.bybit.com"

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        return unified_symbol.replace("/", "").replace("-", "").upper()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.upper()
        for quote in ["USDT", "USDC", "BTC", "ETH"]:
            if s.endswith(quote):
                base = s[:-len(quote)]
                return f"{base}/{quote}"
        return s

    def _sign(self, timestamp: int, payload: str) -> str:
        recv_window = "5000"
        param_str = f"{timestamp}{self.api_key}{recv_window}{payload}"
        return hmac_sha256_hex(self.secret_key, param_str)

    def _headers(self, timestamp: int, signature: str) -> Dict[str, str]:
        return {
            "X-BAPI-API-KEY": self.api_key,
            "X-BAPI-TIMESTAMP": str(timestamp),
            "X-BAPI-SIGN": signature,
            "X-BAPI-RECV-WINDOW": "5000",
            "Content-Type": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if not isinstance(resp_data, dict):
            raise ExchangeError(f"Bybit Unknown response: {resp_data}", exchange=self.id, status_code=status_code)
        ret_code = resp_data.get("retCode", 0)
        ret_msg = resp_data.get("retMsg", "OK")
        if ret_code != 0:
            if ret_code in [10001, 10003, 10004, 10005, 33004]:
                raise AuthenticationError(f"Bybit Auth Error ({ret_code}): {ret_msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif ret_code in [110007, 140007, 170131]:
                raise InsufficientFundsError(f"Bybit Insufficient Funds: {ret_msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif ret_code in [10006, 10018]:
                raise RateLimitError(f"Bybit Rate Limit ({ret_code}): {ret_msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Bybit Error ({ret_code}): {ret_msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        bybit_symbol = self.format_symbol(symbol, market_type)
        category = "linear" if market_type == MarketType.FUTURES else "spot"

        url = f"{self.default_base_url}/v5/market/tickers"
        resp = await client.get(url, params={"category": category, "symbol": bybit_symbol})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        result_list = data.get("result", {}).get("list", [])
        if not result_list:
            raise ExchangeError(f"Ticker not found for {symbol}", exchange=self.id)
        t = result_list[0]

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=float(t.get("lastPrice", 0)),
            bid_price=float(t.get("bid1Price", 0)) if t.get("bid1Price") else None,
            ask_price=float(t.get("ask1Price", 0)) if t.get("ask1Price") else None,
            high_24h=float(t.get("highPrice24h", 0)),
            low_24h=float(t.get("lowPrice24h", 0)),
            volume_24h=float(t.get("volume24h", 0)),
            quote_volume_24h=float(t.get("turnover24h", 0)),
            change_24h_percent=float(t.get("price24hPcnt", 0)) * 100,
            timestamp=int(data.get("time", current_timestamp_ms())),
            raw=t
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        bybit_symbol = self.format_symbol(symbol, market_type)
        category = "linear" if market_type == MarketType.FUTURES else "spot"

        url = f"{self.default_base_url}/v5/market/orderbook"
        resp = await client.get(url, params={"category": category, "symbol": bybit_symbol, "limit": limit})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        result = data.get("result", {})
        bids = [OrderBookEntry(price=float(b[0]), quantity=float(b[1])) for b in result.get("b", [])]
        asks = [OrderBookEntry(price=float(a[0]), quantity=float(a[1])) for a in result.get("a", [])]

        return OrderBook(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            bids=bids,
            asks=asks,
            timestamp=int(data.get("time", current_timestamp_ms()))
        )

    async def fetch_balance(self, market_type: MarketType = MarketType.SPOT) -> AccountBalances:
        self.validate_credentials()
        client = await self.get_client()
        ts = current_timestamp_ms()

        # Unified wallet covers Spot and Derivatives
        params = {"accountType": "UNIFIED"}
        query_str = build_query_string(params, sort=True)
        sig = self._sign(ts, query_str)
        headers = self._headers(ts, sig)

        url = f"{self.default_base_url}/v5/account/wallet-balance"
        resp = await client.get(url, params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        account_list = data.get("result", {}).get("list", [])
        for acc in account_list:
            for coin in acc.get("coin", []):
                total = float(coin.get("walletBalance", 0))
                free = float(coin.get("availableToWithdraw", coin.get("free", 0)))
                locked = total - free if total >= free else 0.0
                if total > 0:
                    balances.append(Balance(
                        asset=coin.get("coin", ""),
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
        bybit_symbol = self.format_symbol(order.symbol, order.market_type)
        category = "linear" if order.market_type == MarketType.FUTURES else "spot"

        side_map = {OrderSide.BUY: "Buy", OrderSide.SELL: "Sell"}
        type_map = {OrderType.LIMIT: "Limit", OrderType.MARKET: "Market"}

        body: Dict[str, Any] = {
            "category": category,
            "symbol": bybit_symbol,
            "side": side_map.get(order.side, "Buy"),
            "orderType": type_map.get(order.order_type, "Limit"),
            "qty": str(order.quantity)
        }

        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require a price", exchange=self.id)
            body["price"] = str(order.price)
            body["timeInForce"] = order.time_in_force.value

        if order.client_order_id:
            body["orderLinkId"] = order.client_order_id

        if order.market_type == MarketType.FUTURES:
            if order.reduce_only:
                body["reduceOnly"] = True
            if order.position_side:
                pos_idx = 0 if order.position_side == PositionSide.BOTH else (1 if order.position_side == PositionSide.LONG else 2)
                body["positionIdx"] = pos_idx
            if order.stop_price:
                body["triggerPrice"] = str(order.stop_price)

        if order.params:
            body.update(order.params)

        body_str = json.dumps(body)
        ts = current_timestamp_ms()
        sig = self._sign(ts, body_str)
        headers = self._headers(ts, sig)

        url = f"{self.default_base_url}/v5/order/create"
        resp = await client.post(url, content=body_str, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = data.get("result", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(res.get("orderId")),
            client_order_id=res.get("orderLinkId"),
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            market_type=order.market_type,
            price=order.price,
            quantity=order.quantity,
            filled_quantity=0.0,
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
        bybit_symbol = self.format_symbol(symbol, market_type)
        category = "linear" if market_type == MarketType.FUTURES else "spot"

        body: Dict[str, Any] = {
            "category": category,
            "symbol": bybit_symbol,
            "orderId": order_id
        }
        if params:
            body.update(params)

        body_str = json.dumps(body)
        ts = current_timestamp_ms()
        sig = self._sign(ts, body_str)
        headers = self._headers(ts, sig)

        url = f"{self.default_base_url}/v5/order/cancel"
        resp = await client.post(url, content=body_str, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        return OrderResponse(
            exchange=self.id,
            order_id=order_id,
            client_order_id=data.get("result", {}).get("orderLinkId"),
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
        bybit_symbol = self.format_symbol(symbol, market_type)
        category = "linear" if market_type == MarketType.FUTURES else "spot"

        params = {
            "category": category,
            "symbol": bybit_symbol,
            "orderId": order_id
        }
        ts = current_timestamp_ms()
        query_str = build_query_string(params, sort=True)
        sig = self._sign(ts, query_str)
        headers = self._headers(ts, sig)

        url = f"{self.default_base_url}/v5/order/realtime"
        resp = await client.get(url, params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        orders = data.get("result", {}).get("list", [])
        if not orders:
            raise ExchangeError(f"Order {order_id} not found on Bybit", exchange=self.id)
        o = orders[0]

        status_map = {
            "New": OrderStatus.NEW,
            "PartiallyFilled": OrderStatus.PARTIALLY_FILLED,
            "Filled": OrderStatus.FILLED,
            "Cancelled": OrderStatus.CANCELED,
            "Rejected": OrderStatus.REJECTED
        }

        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("orderId")),
            client_order_id=o.get("orderLinkId"),
            symbol=symbol,
            side=OrderSide.BUY if o.get("side") == "Buy" else OrderSide.SELL,
            order_type=OrderType.LIMIT if o.get("orderType") == "Limit" else OrderType.MARKET,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("qty", 0)),
            filled_quantity=float(o.get("cumExecQty", 0)),
            status=status_map.get(o.get("orderStatus", "New"), OrderStatus.UNKNOWN),
            timestamp=int(o.get("createdTime", ts)),
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()
        category = "linear" if market_type == MarketType.FUTURES else "spot"

        params: Dict[str, Any] = {"category": category}
        if symbol:
            params["symbol"] = self.format_symbol(symbol, market_type)

        ts = current_timestamp_ms()
        query_str = build_query_string(params, sort=True)
        sig = self._sign(ts, query_str)
        headers = self._headers(ts, sig)

        url = f"{self.default_base_url}/v5/order/realtime"
        resp = await client.get(url, params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        orders = data.get("result", {}).get("list", [])
        res = []
        for o in orders:
            sym = self.parse_symbol(o.get("symbol", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("orderId")),
                client_order_id=o.get("orderLinkId"),
                symbol=sym,
                side=OrderSide.BUY if o.get("side") == "Buy" else OrderSide.SELL,
                order_type=OrderType.LIMIT if o.get("orderType") == "Limit" else OrderType.MARKET,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("qty", 0)),
                filled_quantity=float(o.get("cumExecQty", 0)),
                status=OrderStatus.NEW,
                timestamp=int(o.get("createdTime", ts)),
                raw=o
            ))
        return res

    async def fetch_max_leverage(self, symbol: str) -> Optional[int]:
        """Exchange-allowed max leverage for a futures market (v5 instruments-info)."""
        self.validate_market_support(MarketType.FUTURES)
        client = await self.get_client()
        bybit_symbol = self.format_symbol(symbol, MarketType.FUTURES)

        url = f"{self.default_base_url}/v5/market/instruments-info"
        resp = await client.get(url, params={"category": "linear", "symbol": bybit_symbol})
        data = resp.json()
        result = (data.get("result") or {}).get("list") or []
        if result:
            lev = (result[0].get("leverageFilter") or {}).get("maxLeverage")
            try:
                return int(float(lev)) if lev else None
            except (TypeError, ValueError):
                return None
        return None

    async def set_leverage(self, symbol: str, leverage: int, margin_type: str = "cross") -> Dict[str, Any]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        bybit_symbol = self.format_symbol(symbol, MarketType.FUTURES)

        body = {
            "category": "linear",
            "symbol": bybit_symbol,
            "buyLeverage": str(leverage),
            "sellLeverage": str(leverage)
        }
        body_str = json.dumps(body)
        ts = current_timestamp_ms()
        sig = self._sign(ts, body_str)
        headers = self._headers(ts, sig)

        url = f"{self.default_base_url}/v5/position/set-leverage"
        resp = await client.post(url, content=body_str, headers=headers)
        data = resp.json()
        # Bybit returns 110043 if leverage has not changed, which is fine
        if data.get("retCode") not in [0, 110043]:
            self._handle_error(data, resp.status_code)
        return data

    async def fetch_positions(self, symbol: Optional[str] = None) -> List[Position]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()

        params: Dict[str, Any] = {"category": "linear"}
        if symbol:
            params["symbol"] = self.format_symbol(symbol, MarketType.FUTURES)
        else:
            params["settleCoin"] = "USDT"

        ts = current_timestamp_ms()
        query_str = build_query_string(params, sort=True)
        sig = self._sign(ts, query_str)
        headers = self._headers(ts, sig)

        url = f"{self.default_base_url}/v5/position/list"
        resp = await client.get(url, params=params, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        positions = []
        for p in data.get("result", {}).get("list", []):
            size = float(p.get("size", 0))
            if size > 0:
                side = PositionSide.LONG if p.get("side") == "Buy" else PositionSide.SHORT
                sym = self.parse_symbol(p.get("symbol", ""))
                positions.append(Position(
                    symbol=sym,
                    exchange=self.id,
                    side=side,
                    size=size,
                    entry_price=float(p.get("avgPrice", 0)),
                    mark_price=float(p.get("markPrice", 0)),
                    unrealized_pnl=float(p.get("unrealisedPnl", 0)),
                    leverage=int(float(p.get("leverage", 1))),
                    liquidation_price=float(p.get("liqPrice", 0)) if p.get("liqPrice") else None,
                    margin_type="isolated" if p.get("tradeMode") == 1 else "cross",
                    timestamp=int(p.get("updatedTime", ts)),
                    raw=p
                ))
        return positions
