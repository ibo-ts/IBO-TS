"""LBank Exchange Adapter (V2 API - Spot & Derivatives)."""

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


class LBankExchange(BaseExchange):
    id = "lbank"
    name = "LBank"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = False  # LBank does not offer a public testnet API
    default_base_url = "https://api.lbank.info"
    futures_base_url = "https://lbkperp.lbank.com"
    testnet_spot_url = "https://api.lbank.info"  # Falls back to production
    testnet_futures_url = "https://lbkperp.lbank.com"  # Falls back to production
    documentation_url = "https://www.lbank.com/en-US/docs/index.html"
    notes = "LBank V2 Open API with high liquidity Spot pairs and Perpetual Contract markets."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = self.testnet_spot_url
            self.futures_base_url = self.testnet_futures_url

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        # Standard format on LBank is btc_usdt (lowercase)
        return unified_symbol.replace("/", "_").replace("-", "_").lower()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        return exchange_symbol.replace("_", "/").upper()

    def _sign_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        params["api_key"] = self.api_key
        params["signature_method"] = "HmacSHA256"
        params["timestamp"] = str(current_timestamp_ms())
        params["echostr"] = str(uuid.uuid4())[:16]

        query_string = build_query_string(params, sort=True)
        signature = hmac_sha256_hex(self.secret_key, query_string).lower()
        params["sign"] = signature
        return params

    def _handle_error(self, resp_data: Any, status_code: int):
        if not isinstance(resp_data, dict):
            raise ExchangeError(f"LBank unexpected response: {resp_data}", exchange=self.id, status_code=status_code)
        result = resp_data.get("result", "true")
        error_code = resp_data.get("error_code", 0)
        msg = resp_data.get("msg", str(error_code))
        if str(result).lower() == "false" or (error_code and error_code != 0):
            if error_code in [10001, 10002, 10003, 10004]:
                raise AuthenticationError(f"LBank Auth Error ({error_code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif error_code in [10014, 10016]:
                raise InsufficientFundsError(f"LBank Insufficient Balance: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif error_code in [10023]:
                raise RateLimitError(f"LBank Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"LBank Error ({error_code}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        lb_symbol = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/v2/ticker/24hr.do"
        resp = await client.get(url, params={"symbol": lb_symbol})
        data = resp.json()
        self._handle_error(data, resp.status_code)

        ticker_data = data.get("data", [])
        if not ticker_data:
            raise ExchangeError(f"Ticker not found for {symbol}", exchange=self.id)
        t = ticker_data[0].get("ticker", ticker_data[0])

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=float(t.get("latest", t.get("lastPrice", 0))),
            high_24h=float(t.get("high", 0)),
            low_24h=float(t.get("low", 0)),
            volume_24h=float(t.get("vol", 0)),
            quote_volume_24h=float(t.get("turnover", 0)),
            change_24h_percent=float(t.get("change", 0)),
            timestamp=int(data.get("ts", current_timestamp_ms())),
            raw=t
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        lb_symbol = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/v2/depth.do"
        resp = await client.get(url, params={"symbol": lb_symbol, "size": limit})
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
        url = f"{self.default_base_url}/v2/user_info.do"

        resp = await client.post(url, data=params)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        info = data.get("data", {}).get("info", {})
        free_map = info.get("free", {})
        freeze_map = info.get("freeze", {})

        all_assets = set(free_map.keys()).union(set(freeze_map.keys()))
        for asset in all_assets:
            free = float(free_map.get(asset, 0))
            locked = float(freeze_map.get(asset, 0))
            total = free + locked
            if total > 0:
                balances.append(Balance(
                    asset=asset.upper(),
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
        lb_symbol = self.format_symbol(order.symbol, order.market_type)

        params: Dict[str, Any] = {
            "symbol": lb_symbol,
            "type": f"{order.side.value.lower()}_{order.order_type.value.lower()}" if order.order_type == OrderType.MARKET else order.side.value.lower(),
            "amount": str(order.quantity)
        }

        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require a price", exchange=self.id)
            params["price"] = str(order.price)

        if order.client_order_id:
            params["custom_id"] = order.client_order_id

        if order.params:
            params.update(order.params)

        signed_params = self._sign_params(params)
        url = f"{self.default_base_url}/v2/create_order.do"

        resp = await client.post(url, data=signed_params)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(res.get("order_id")),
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
        lb_symbol = self.format_symbol(symbol, market_type)

        req_params: Dict[str, Any] = {
            "symbol": lb_symbol,
            "order_id": order_id
        }
        if params:
            req_params.update(params)

        signed_params = self._sign_params(req_params)
        url = f"{self.default_base_url}/v2/cancel_order.do"

        resp = await client.post(url, data=signed_params)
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
        lb_symbol = self.format_symbol(symbol, market_type)

        params = self._sign_params({"symbol": lb_symbol, "order_id": order_id})
        url = f"{self.default_base_url}/v2/orders_info.do"

        resp = await client.post(url, data=params)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        orders = data.get("data", {}).get("orders", [])
        if not orders:
            raise ExchangeError(f"Order {order_id} not found on LBank", exchange=self.id)
        o = orders[0]

        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("order_id", order_id)),
            symbol=symbol,
            side=OrderSide.BUY if o.get("type", "").startswith("buy") else OrderSide.SELL,
            order_type=OrderType.LIMIT,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("amount", 0)),
            filled_quantity=float(o.get("deal_amount", 0)),
            status=OrderStatus.FILLED if o.get("status") == 2 else OrderStatus.NEW,
            timestamp=int(o.get("create_time", current_timestamp_ms())),
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        req_params: Dict[str, Any] = {
            "symbol": self.format_symbol(symbol or "BTC/USDT", market_type),
            "current_page": "1",
            "page_length": "50"
        }

        params = self._sign_params(req_params)
        url = f"{self.default_base_url}/v2/orders_info_no_deal.do"

        resp = await client.post(url, data=params)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        orders = data.get("data", {}).get("orders", [])
        res = []
        for o in orders:
            sym = self.parse_symbol(o.get("symbol", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("order_id")),
                symbol=sym,
                side=OrderSide.BUY if o.get("type", "").startswith("buy") else OrderSide.SELL,
                order_type=OrderType.LIMIT,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("amount", 0)),
                filled_quantity=float(o.get("deal_amount", 0)),
                status=OrderStatus.NEW,
                timestamp=int(o.get("create_time", current_timestamp_ms())),
                raw=o
            ))
        return res
