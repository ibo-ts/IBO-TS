"""Gate.io Exchange Adapter (V4 API - Spot & USDT-M Futures)."""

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
    current_timestamp_s, current_timestamp_ms, build_query_string,
    sha512_hex, hmac_sha512_hex
)


class GateIOExchange(BaseExchange):
    id = "gateio"
    name = "Gate.io"
    region = "international"
    spot_supported = True
    futures_supported = True
    auth_methods = ["api_key_secret"]
    supports_testnet = False  # Gate.io testnet available at fx-api-testnet.gateio.ws (not yet wired)
    default_base_url = "https://api.gateio.ws"
    futures_base_url = "https://api.gateio.ws"
    testnet_spot_url = "https://api.gateio.ws"  # Falls back to production
    testnet_futures_url = "https://api.gateio.ws"  # Falls back to production
    documentation_url = "https://www.gate.io/docs/developers/apiv4/en/"
    notes = "Gate.io V4 API supporting thousands of Spot crypto pairs and USDT-Margin Futures."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = self.testnet_spot_url
            self.futures_base_url = self.testnet_futures_url

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        # Standard format on Gate.io is BTC_USDT
        return unified_symbol.replace("/", "_").replace("-", "_").upper()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        return exchange_symbol.replace("_", "/").upper()

    def _sign(self, method: str, url_path: str, query_string: str, body: str, timestamp: int) -> str:
        # Gate.io V4 Signature format:
        # METHOD\nPATH\nQUERY_STRING\nHEX(SHA512(BODY))\nTIMESTAMP
        hashed_body = sha512_hex(body if body else "")
        message = f"{method.upper()}\n{url_path}\n{query_string}\n{hashed_body}\n{timestamp}"
        return hmac_sha512_hex(self.secret_key, message)

    def _headers(self, sign: str, timestamp: int) -> Dict[str, str]:
        return {
            "KEY": self.api_key,
            "Timestamp": str(timestamp),
            "SIGN": sign,
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if status_code >= 400:
            label = resp_data.get("label", "") if isinstance(resp_data, dict) else ""
            msg = resp_data.get("message", str(resp_data)) if isinstance(resp_data, dict) else str(resp_data)
            if label in ["INVALID_KEY", "AUTHENTICATION_FAILED", "SIGN_ERROR"]:
                raise AuthenticationError(f"Gate.io Auth Error ({label}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif label in ["BALANCE_NOT_ENOUGH"]:
                raise InsufficientFundsError(f"Gate.io Insufficient Funds: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429 or label in ["TOO_MANY_REQUESTS"]:
                raise RateLimitError(f"Gate.io Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Gate.io Error ({label}): {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        gate_symbol = self.format_symbol(symbol, market_type)

        if market_type == MarketType.FUTURES:
            url = f"{self.default_base_url}/api/v4/futures/usdt/tickers"
            resp = await client.get(url, params={"contract": gate_symbol})
        else:
            url = f"{self.default_base_url}/api/v4/spot/tickers"
            resp = await client.get(url, params={"currency_pair": gate_symbol})

        data = resp.json()
        self._handle_error(data, resp.status_code)

        if not data or not isinstance(data, list):
            raise ExchangeError(f"Ticker not found for {symbol}", exchange=self.id)
        t = data[0]

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=float(t.get("last", 0)),
            bid_price=float(t.get("highest_bid", t.get("highest_bid_price", 0))) if "highest_bid" in t or "highest_bid_price" in t else None,
            ask_price=float(t.get("lowest_ask", t.get("lowest_ask_price", 0))) if "lowest_ask" in t or "lowest_ask_price" in t else None,
            high_24h=float(t.get("high_24h", 0)),
            low_24h=float(t.get("low_24h", 0)),
            volume_24h=float(t.get("base_volume", t.get("volume_24h_base", 0))),
            quote_volume_24h=float(t.get("quote_volume", t.get("volume_24h_quote", 0))),
            change_24h_percent=float(t.get("change_percentage", 0)),
            timestamp=current_timestamp_ms(),
            raw=t
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        gate_symbol = self.format_symbol(symbol, market_type)

        if market_type == MarketType.FUTURES:
            url = f"{self.default_base_url}/api/v4/futures/usdt/order_book"
            resp = await client.get(url, params={"contract": gate_symbol, "limit": limit})
        else:
            url = f"{self.default_base_url}/api/v4/spot/order_book"
            resp = await client.get(url, params={"currency_pair": gate_symbol, "limit": limit})

        data = resp.json()
        self._handle_error(data, resp.status_code)

        bids = [OrderBookEntry(price=float(b[0] if isinstance(b, list) else b["p"]), quantity=float(b[1] if isinstance(b, list) else b["s"])) for b in data.get("bids", [])]
        asks = [OrderBookEntry(price=float(a[0] if isinstance(a, list) else a["p"]), quantity=float(a[1] if isinstance(a, list) else a["s"])) for a in data.get("asks", [])]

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
        ts = current_timestamp_s()

        path = "/api/v4/futures/usdt/accounts" if market_type == MarketType.FUTURES else "/api/v4/spot/accounts"
        sign = self._sign("GET", path, "", "", ts)
        headers = self._headers(sign, ts)

        resp = await client.get(f"{self.default_base_url}{path}", headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        if market_type == MarketType.SPOT:
            for b in data:
                free = float(b.get("available", 0))
                locked = float(b.get("locked", 0))
                total = free + locked
                if total > 0:
                    balances.append(Balance(
                        asset=b.get("currency", ""),
                        free=free,
                        locked=locked,
                        total=total
                    ))
        else:
            # Futures account summary
            total = float(data.get("total", 0))
            free = float(data.get("available", 0))
            locked = total - free
            balances.append(Balance(
                asset="USDT",
                free=free,
                locked=locked,
                total=total
            ))

        return AccountBalances(
            exchange=self.id,
            market_type=market_type,
            balances=balances,
            timestamp=current_timestamp_ms(),
            raw=data if isinstance(data, dict) else {"accounts": data}
        )

    async def create_order(self, order: OrderRequest) -> OrderResponse:
        self.validate_market_support(order.market_type)
        self.validate_credentials()
        client = await self.get_client()
        gate_symbol = self.format_symbol(order.symbol, order.market_type)
        ts = current_timestamp_s()

        if order.market_type == MarketType.SPOT:
            path = "/api/v4/spot/orders"
            body: Dict[str, Any] = {
                "currency_pair": gate_symbol,
                "side": order.side.value.lower(),
                "type": order.order_type.value.lower(),
                "amount": str(order.quantity)
            }
            if order.order_type == OrderType.LIMIT:
                if not order.price:
                    raise InvalidOrderError("Limit orders require a price", exchange=self.id)
                body["price"] = str(order.price)
                body["time_in_force"] = "gtc"
        else:
            path = "/api/v4/futures/usdt/orders"
            # In futures contracts, positive size = buy/long, negative size = sell/short
            contract_size = int(order.quantity) if order.side == OrderSide.BUY else -int(order.quantity)
            body = {
                "contract": gate_symbol,
                "size": contract_size,
                "price": str(order.price) if order.price else "0",
                "tif": "gtc" if order.order_type == OrderType.LIMIT else "ioc"
            }
            if order.reduce_only:
                body["reduce_only"] = True

        if order.client_order_id:
            body["text"] = f"t-{order.client_order_id}"

        if order.params:
            body.update(order.params)

        body_str = json.dumps(body)
        sign = self._sign("POST", path, "", body_str, ts)
        headers = self._headers(sign, ts)

        resp = await client.post(f"{self.default_base_url}{path}", content=body_str, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        return OrderResponse(
            exchange=self.id,
            order_id=str(data.get("id")),
            client_order_id=data.get("text"),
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
        gate_symbol = self.format_symbol(symbol, market_type)
        ts = current_timestamp_s()

        if market_type == MarketType.SPOT:
            path = f"/api/v4/spot/orders/{order_id}"
            query_str = f"currency_pair={gate_symbol}"
            sign = self._sign("DELETE", path, query_str, "", ts)
            headers = self._headers(sign, ts)
            resp = await client.delete(f"{self.default_base_url}{path}?{query_str}", headers=headers)
        else:
            path = f"/api/v4/futures/usdt/orders/{order_id}"
            sign = self._sign("DELETE", path, "", "", ts)
            headers = self._headers(sign, ts)
            resp = await client.delete(f"{self.default_base_url}{path}", headers=headers)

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
        gate_symbol = self.format_symbol(symbol, market_type)
        ts = current_timestamp_s()

        if market_type == MarketType.SPOT:
            path = f"/api/v4/spot/orders/{order_id}"
            query_str = f"currency_pair={gate_symbol}"
            sign = self._sign("GET", path, query_str, "", ts)
            headers = self._headers(sign, ts)
            resp = await client.get(f"{self.default_base_url}{path}?{query_str}", headers=headers)
        else:
            path = f"/api/v4/futures/usdt/orders/{order_id}"
            sign = self._sign("GET", path, "", "", ts)
            headers = self._headers(sign, ts)
            resp = await client.get(f"{self.default_base_url}{path}", headers=headers)

        data = resp.json()
        self._handle_error(data, resp.status_code)

        status_str = data.get("status", "open")
        status_map = {
            "open": OrderStatus.NEW,
            "closed": OrderStatus.FILLED,
            "cancelled": OrderStatus.CANCELED
        }

        return OrderResponse(
            exchange=self.id,
            order_id=str(data.get("id", order_id)),
            client_order_id=data.get("text"),
            symbol=symbol,
            side=OrderSide.BUY if data.get("side") == "buy" or int(data.get("size", 0)) > 0 else OrderSide.SELL,
            order_type=OrderType.LIMIT,
            market_type=market_type,
            price=float(data.get("price", 0)),
            quantity=float(data.get("amount", abs(int(data.get("size", 0))))),
            filled_quantity=float(data.get("filled_total", 0)),
            status=status_map.get(status_str, OrderStatus.NEW),
            timestamp=current_timestamp_ms(),
            raw=data
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()
        ts = current_timestamp_s()

        if market_type == MarketType.SPOT:
            path = "/api/v4/spot/open_orders"
            query_str = f"status=open"
            if symbol:
                query_str += f"&currency_pair={self.format_symbol(symbol, market_type)}"
            sign = self._sign("GET", path, query_str, "", ts)
            headers = self._headers(sign, ts)
            resp = await client.get(f"{self.default_base_url}{path}?{query_str}", headers=headers)
        else:
            path = "/api/v4/futures/usdt/orders"
            query_str = "status=open"
            if symbol:
                query_str += f"&contract={self.format_symbol(symbol, market_type)}"
            sign = self._sign("GET", path, query_str, "", ts)
            headers = self._headers(sign, ts)
            resp = await client.get(f"{self.default_base_url}{path}?{query_str}", headers=headers)

        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data if isinstance(data, list) else []:
            sym = self.parse_symbol(o.get("currency_pair", o.get("contract", "")))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("id")),
                client_order_id=o.get("text"),
                symbol=sym,
                side=OrderSide.BUY if o.get("side") == "buy" or int(o.get("size", 0)) > 0 else OrderSide.SELL,
                order_type=OrderType.LIMIT,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("amount", abs(int(o.get("size", 0))))),
                filled_quantity=0.0,
                status=OrderStatus.NEW,
                timestamp=current_timestamp_ms(),
                raw=o
            ))
        return res

    async def fetch_max_leverage(self, symbol: str) -> Optional[int]:
        """Max leverage of the USDT futures contract (public endpoint, real data)."""
        client = await self.get_client()
        gate_symbol = self.format_symbol(symbol, MarketType.FUTURES)
        resp = await client.get(f"{self.futures_base_url}/api/v4/futures/usdt/contracts/{gate_symbol}")
        data = resp.json()
        try:
            lev = float(data.get("leverage_max", 0) or 0)
            return int(lev) if lev > 0 else None
        except (TypeError, ValueError, AttributeError):
            return None

    async def set_leverage(self, symbol: str, leverage: int, margin_type: str = "cross") -> Dict[str, Any]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        gate_symbol = self.format_symbol(symbol, MarketType.FUTURES)
        ts = current_timestamp_s()

        path = f"/api/v4/futures/usdt/positions/{gate_symbol}/leverage"
        query_str = f"leverage={leverage}"
        sign = self._sign("POST", path, query_str, "", ts)
        headers = self._headers(sign, ts)

        resp = await client.post(f"{self.default_base_url}{path}?{query_str}", headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)
        return data

    async def fetch_positions(self, symbol: Optional[str] = None) -> List[Position]:
        self.validate_market_support(MarketType.FUTURES)
        self.validate_credentials()
        client = await self.get_client()
        ts = current_timestamp_s()

        path = "/api/v4/futures/usdt/positions"
        query_str = f"contract={self.format_symbol(symbol, MarketType.FUTURES)}" if symbol else ""
        sign = self._sign("GET", path, query_str, "", ts)
        headers = self._headers(sign, ts)

        url = f"{self.default_base_url}{path}" + (f"?{query_str}" if query_str else "")
        resp = await client.get(url, headers=headers)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        positions = []
        for p in data if isinstance(data, list) else []:
            size = int(p.get("size", 0))
            if size != 0:
                side = PositionSide.LONG if size > 0 else PositionSide.SHORT
                sym = self.parse_symbol(p.get("contract", ""))
                positions.append(Position(
                    symbol=sym,
                    exchange=self.id,
                    side=side,
                    size=abs(size),
                    entry_price=float(p.get("entry_price", 0)),
                    mark_price=float(p.get("mark_price", 0)),
                    unrealized_pnl=float(p.get("unrealised_pnl", 0)),
                    leverage=int(float(p.get("leverage", 1))),
                    liquidation_price=float(p.get("liq_price", 0)) if p.get("liq_price") else None,
                    margin_type="cross" if p.get("leverage_max") else "isolated",
                    timestamp=current_timestamp_ms(),
                    raw=p
                ))
        return positions
