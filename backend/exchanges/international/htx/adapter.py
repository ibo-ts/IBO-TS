"""HTX (formerly Huobi) Exchange Adapter (Spot & Linear Swap Futures)."""

import json
from datetime import datetime, timezone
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
    current_timestamp_ms, build_query_string, hmac_sha256_base64
)


class HTXExchange(BaseExchange):
    id = "htx"
    name = "HTX"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = False  # HTX does not offer a public testnet API
    default_base_url = "https://api.huobi.pro"
    futures_base_url = "https://api.hbdm.com"
    testnet_spot_url = "https://api.huobi.pro"  # Falls back to production
    testnet_futures_url = "https://api.hbdm.com"  # Falls back to production
    documentation_url = "https://huobiapi.github.io/docs/spot/v1/en/"
    notes = "HTX (Huobi) Global Exchange supporting Spot, Margin, and USDT Linear Swap Contracts."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = self.testnet_spot_url
            self.futures_base_url = self.testnet_futures_url

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        if market_type == MarketType.FUTURES:
            return unified_symbol.replace("/", "-").upper()
        return unified_symbol.replace("/", "").replace("-", "").lower()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.upper()
        if "-" in s:
            return s.replace("-", "/")
        for quote in ["USDT", "USDC", "BTC", "ETH"]:
            if s.endswith(quote):
                base = s[:-len(quote)]
                return f"{base}/{quote}"
        return s

    def _sign_request(self, method: str, host: str, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        req_params = params.copy() if params else {}
        utc_now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")

        req_params["AccessKeyId"] = self.api_key
        req_params["SignatureMethod"] = "HmacSHA256"
        req_params["SignatureVersion"] = "2"
        req_params["Timestamp"] = utc_now

        query_str = build_query_string(req_params, sort=True, urlencode=True)
        message = f"{method.upper()}\n{host}\n{path}\n{query_str}"
        signature = hmac_sha256_base64(self.secret_key, message)
        req_params["Signature"] = signature
        return req_params

    def _handle_error(self, resp_data: Any, status_code: int):
        if not isinstance(resp_data, dict):
            raise ExchangeError(f"HTX unexpected response: {resp_data}", exchange=self.id, status_code=status_code)
        status = resp_data.get("status", "")
        err_code = resp_data.get("err-code", resp_data.get("code", 0))
        err_msg = resp_data.get("err-msg", resp_data.get("message", "OK"))
        if status == "error" or (err_code and err_code != 200):
            if err_code in ["api-key-invalid", "signature-not-valid", "auth-failed"]:
                raise AuthenticationError(f"HTX Auth Error: {err_msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif err_code in ["account-balance-insufficient"]:
                raise InsufficientFundsError(f"HTX Insufficient Balance: {err_msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429 or err_code in ["rate-limit"]:
                raise RateLimitError(f"HTX Rate Limit: {err_msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"HTX Error ({err_code}): {err_msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        htx_symbol = self.format_symbol(symbol, market_type)

        if market_type == MarketType.FUTURES:
            url = f"{self.futures_base_url}/linear-swap-ex/market/detail/merged"
            resp = await client.get(url, params={"contract_code": htx_symbol})
        else:
            url = f"{self.default_base_url}/market/detail/merged"
            resp = await client.get(url, params={"symbol": htx_symbol})

        data = resp.json()
        self._handle_error(data, resp.status_code)

        tick = data.get("tick", {})
        bids = tick.get("bid", [0])
        asks = tick.get("ask", [0])

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=float(tick.get("close", 0)),
            bid_price=float(bids[0]) if bids else None,
            ask_price=float(asks[0]) if asks else None,
            high_24h=float(tick.get("high", 0)),
            low_24h=float(tick.get("low", 0)),
            volume_24h=float(tick.get("amount", tick.get("vol", 0))),
            quote_volume_24h=float(tick.get("vol", 0)),
            change_24h_percent=None,
            timestamp=int(data.get("ts", current_timestamp_ms())),
            raw=data
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        htx_symbol = self.format_symbol(symbol, market_type)

        if market_type == MarketType.FUTURES:
            url = f"{self.futures_base_url}/linear-swap-ex/market/depth"
            resp = await client.get(url, params={"contract_code": htx_symbol, "type": "step0"})
        else:
            url = f"{self.default_base_url}/market/depth"
            resp = await client.get(url, params={"symbol": htx_symbol, "type": "step0"})

        data = resp.json()
        self._handle_error(data, resp.status_code)

        tick = data.get("tick", {})
        bids = [OrderBookEntry(price=float(b[0]), quantity=float(b[1])) for b in tick.get("bids", [])[:limit]]
        asks = [OrderBookEntry(price=float(a[0]), quantity=float(a[1])) for a in tick.get("asks", [])[:limit]]

        return OrderBook(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            bids=bids,
            asks=asks,
            timestamp=int(data.get("ts", current_timestamp_ms()))
        )

    async def fetch_balance(self, market_type: MarketType = MarketType.SPOT) -> AccountBalances:
        self.validate_credentials()
        client = await self.get_client()

        if market_type == MarketType.SPOT:
            # 1. Get spot account ID
            signed_params = self._sign_request("GET", "api.huobi.pro", "/v1/account/accounts")
            url = f"{self.default_base_url}/v1/account/accounts"
            resp = await client.get(url, params=signed_params)
            acc_data = resp.json()
            self._handle_error(acc_data, resp.status_code)

            account_id = None
            for acc in acc_data.get("data", []):
                if acc.get("type") == "spot" and acc.get("state") == "working":
                    account_id = acc.get("id")
                    break

            if not account_id:
                raise ExchangeError("Spot account not found on HTX", exchange=self.id)

            # 2. Get balance
            bal_path = f"/v1/account/accounts/{account_id}/balance"
            bal_params = self._sign_request("GET", "api.huobi.pro", bal_path)
            bal_resp = await client.get(f"{self.default_base_url}{bal_path}", params=bal_params)
            data = bal_resp.json()
            self._handle_error(data, bal_resp.status_code)

            balances_map: Dict[str, Dict[str, float]] = {}
            for item in data.get("data", {}).get("list", []):
                currency = item.get("currency", "").upper()
                bal_type = item.get("type")  # trade or frozen
                val = float(item.get("balance", 0))

                if currency not in balances_map:
                    balances_map[currency] = {"free": 0.0, "locked": 0.0}
                if bal_type == "trade":
                    balances_map[currency]["free"] = val
                elif bal_type == "frozen":
                    balances_map[currency]["locked"] = val

            balances = []
            for asset, b in balances_map.items():
                total = b["free"] + b["locked"]
                if total > 0:
                    balances.append(Balance(asset=asset, free=b["free"], locked=b["locked"], total=total))

            return AccountBalances(
                exchange=self.id,
                market_type=market_type,
                balances=balances,
                timestamp=current_timestamp_ms(),
                raw=data
            )
        else:
            # Linear swap futures balance
            path = "/linear-swap-api/v1/swap_account_info"
            signed_params = self._sign_request("POST", "api.hbdm.com", path)
            resp = await client.post(f"{self.futures_base_url}{path}", params=signed_params, json={})
            data = resp.json()
            self._handle_error(data, resp.status_code)

            balances = []
            for item in data.get("data", []):
                free = float(item.get("withdraw_available", 0))
                total = float(item.get("margin_balance", 0))
                locked = total - free
                balances.append(Balance(
                    asset=item.get("margin_asset", "USDT"),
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
        htx_symbol = self.format_symbol(order.symbol, order.market_type)

        if order.market_type == MarketType.SPOT:
            # Need account id
            acc_params = self._sign_request("GET", "api.huobi.pro", "/v1/account/accounts")
            acc_resp = await client.get(f"{self.default_base_url}/v1/account/accounts", params=acc_params)
            acc_data = acc_resp.json()
            self._handle_error(acc_data, acc_resp.status_code)
            account_id = str(acc_data["data"][0]["id"])

            order_type_str = f"{order.side.value.lower()}-{order.order_type.value.lower()}"
            body = {
                "account-id": account_id,
                "symbol": htx_symbol,
                "type": order_type_str,
                "amount": str(order.quantity)
            }
            if order.order_type == OrderType.LIMIT:
                if not order.price:
                    raise InvalidOrderError("Limit orders require a price", exchange=self.id)
                body["price"] = str(order.price)

            if order.client_order_id:
                body["client-order-id"] = order.client_order_id

            path = "/v1/order/orders/place"
            signed_params = self._sign_request("POST", "api.huobi.pro", path)
            resp = await client.post(f"{self.default_base_url}{path}", params=signed_params, json=body)
            data = resp.json()
            self._handle_error(data, resp.status_code)

            return OrderResponse(
                exchange=self.id,
                order_id=str(data.get("data")),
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
        else:
            path = "/linear-swap-api/v1/swap_order"
            body = {
                "contract_code": htx_symbol,
                "direction": "buy" if order.side == OrderSide.BUY else "sell",
                "offset": "close" if order.reduce_only else "open",
                "volume": int(order.quantity),
                "order_price_type": "limit" if order.order_type == OrderType.LIMIT else "optimal_5"
            }
            if order.price:
                body["price"] = order.price

            signed_params = self._sign_request("POST", "api.hbdm.com", path)
            resp = await client.post(f"{self.futures_base_url}{path}", params=signed_params, json=body)
            data = resp.json()
            self._handle_error(data, resp.status_code)

            res = data.get("data", {})
            return OrderResponse(
                exchange=self.id,
                order_id=str(res.get("order_id")),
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

        if market_type == MarketType.SPOT:
            path = f"/v1/order/orders/{order_id}/submitcancel"
            signed_params = self._sign_request("POST", "api.huobi.pro", path)
            resp = await client.post(f"{self.default_base_url}{path}", params=signed_params)
        else:
            path = "/linear-swap-api/v1/swap_cancel"
            signed_params = self._sign_request("POST", "api.hbdm.com", path)
            body = {"order_id": order_id, "contract_code": self.format_symbol(symbol, market_type)}
            resp = await client.post(f"{self.futures_base_url}{path}", params=signed_params, json=body)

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

        path = f"/v1/order/orders/{order_id}"
        signed_params = self._sign_request("GET", "api.huobi.pro", path)
        resp = await client.get(f"{self.default_base_url}{path}", params=signed_params)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        o = data.get("data", {})
        state = o.get("state")
        status_map = {
            "submitted": OrderStatus.NEW,
            "partial-filled": OrderStatus.PARTIALLY_FILLED,
            "filled": OrderStatus.FILLED,
            "canceled": OrderStatus.CANCELED
        }

        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("id", order_id)),
            client_order_id=o.get("client-order-id"),
            symbol=symbol,
            side=OrderSide.BUY if o.get("type", "").startswith("buy") else OrderSide.SELL,
            order_type=OrderType.LIMIT if "limit" in o.get("type", "") else OrderType.MARKET,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("amount", 0)),
            filled_quantity=float(o.get("filled-amount", 0)),
            status=status_map.get(state, OrderStatus.UNKNOWN),
            timestamp=int(o.get("created-at", current_timestamp_ms())),
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        path = "/v1/order/openOrders"
        req_params: Dict[str, Any] = {}
        if symbol:
            req_params["symbol"] = self.format_symbol(symbol, market_type)

        signed_params = self._sign_request("GET", "api.huobi.pro", path, req_params)
        resp = await client.get(f"{self.default_base_url}{path}", params=signed_params)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data.get("data", []):
            sym = self.parse_symbol(o.get("symbol", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("id")),
                client_order_id=o.get("client-order-id"),
                symbol=sym,
                side=OrderSide.BUY if o.get("type", "").startswith("buy") else OrderSide.SELL,
                order_type=OrderType.LIMIT if "limit" in o.get("type", "") else OrderType.MARKET,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("amount", 0)),
                filled_quantity=float(o.get("filled-amount", 0)),
                status=OrderStatus.NEW,
                timestamp=int(o.get("created-at", current_timestamp_ms())),
                raw=o
            ))
        return res
