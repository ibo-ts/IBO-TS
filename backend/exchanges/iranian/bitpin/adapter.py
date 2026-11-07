"""Bitpin Exchange Adapter (Popular Iranian Crypto Exchange - Spot Trading)."""

from typing import Dict, List, Optional, Any
from core.base_exchange import BaseExchange
from core.models import (
    MarketType, OrderSide, OrderType, OrderStatus,
    Ticker, OrderBook, OrderBookEntry, Balance, AccountBalances,
    OrderRequest, OrderResponse
)
from core.exceptions import (
    ExchangeError, AuthenticationError, InsufficientFundsError,
    RateLimitError, InvalidOrderError
)
from core.signature_utils import current_timestamp_ms


class BitpinExchange(BaseExchange):
    id = "bitpin"
    name = "Bitpin"
    region = "iranian"
    spot_supported = True
    futures_supported = False
    auth_methods = ["token", "api_key_secret"]
    supports_testnet = False  # Bitpin does not offer a public testnet API
    default_base_url = "https://api.bitpin.ir"
    testnet_spot_url = "https://api.bitpin.ir"  # Falls back to production
    testnet_futures_url = "https://api.bitpin.ir"  # Falls back to production
    documentation_url = "https://docs.bitpin.ir/"
    notes = "Bitpin Modern Crypto Trading Platform API supporting Toman and Tether Spot order matching."

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        # e.g. BTC/IRT -> BTC_IRT, BTCUSDT -> BTC_USDT
        s = unified_symbol.upper().strip()
        if "/" in s or "-" in s:
            return s.replace("/", "_").replace("-", "_")
        for quote in ["USDT", "IRT", "TOMAN", "RLS"]:
            if s.endswith(quote) and len(s) > len(quote):
                return f"{s[:-len(quote)]}_{quote}"
        return s

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.upper().strip()
        if "_" in s:
            return s.replace("_", "/")
        for quote in ["USDT", "IRT", "TOMAN", "RLS"]:
            if s.endswith(quote) and len(s) > len(quote):
                return f"{s[:-len(quote)]}/{quote}"
        return s

    def _headers(self) -> Dict[str, str]:
        token = self.api_key or self.secret_key
        return {
            "Authorization": f"Bearer {token}",
            "api-key": token,
            "Content-Type": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if status_code >= 400:
            msg = resp_data.get("message", resp_data.get("detail", str(resp_data))) if isinstance(resp_data, dict) else str(resp_data)
            if status_code in [401, 403]:
                raise AuthenticationError(f"Bitpin Auth Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429:
                raise RateLimitError(f"Bitpin Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Bitpin Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        bp_symbol = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/v1/mkt/tickers/"
        resp = await client.get(url)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        results = data.get("results", data)
        target = None
        for t in results if isinstance(results, list) else []:
            if t.get("symbol", "").upper() == bp_symbol:
                target = t
                break

        if not target:
            raise ExchangeError(
                f"Symbol {symbol} ({bp_symbol}) not found on {self.name}",
                exchange=self.id
            )

        price = float(target.get("price", 0)) if target else 0.0

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=price,
            bid_price=float(target.get("bid", price)) if target else None,
            ask_price=float(target.get("ask", price)) if target else None,
            high_24h=float(target.get("high", 0)) if target else None,
            low_24h=float(target.get("low", 0)) if target else None,
            volume_24h=float(target.get("volume", 0)) if target else None,
            quote_volume_24h=float(target.get("value", 0)) if target else None,
            change_24h_percent=float(target.get("change", 0)) if target else None,
            timestamp=current_timestamp_ms(),
            raw=target
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        bp_symbol = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/v2/mth/orderbook/{bp_symbol}/"
        resp = await client.get(url)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        orders = data.get("orders", data)
        bids = [OrderBookEntry(price=float(b[0]), quantity=float(b[1])) for b in orders.get("orders_buy", [])[:limit]]
        asks = [OrderBookEntry(price=float(a[0]), quantity=float(a[1])) for a in orders.get("orders_sell", [])[:limit]]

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

        url = f"{self.default_base_url}/v1/usr/wallets/"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        for w in data.get("results", data if isinstance(data, list) else []):
            cur = w.get("currency", {}).get("code", w.get("currency", "")).upper()
            total = float(w.get("balance", 0))
            locked = float(w.get("frozen", 0))
            free = total - locked
            if total > 0:
                balances.append(Balance(
                    asset="IRT" if cur in ["TOMAN", "RLS"] else cur,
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
        bp_symbol = self.format_symbol(order.symbol, order.market_type)

        body: Dict[str, Any] = {
            "symbol": bp_symbol,
            "side": order.side.value.lower(),
            "mode": "limit" if order.order_type == OrderType.LIMIT else "market",
            "amount": str(order.quantity)
        }
        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require a price on Bitpin", exchange=self.id)
            body["price"] = str(order.price)

        url = f"{self.default_base_url}/v1/odr/orders/"
        resp = await client.post(url, json=body, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        return OrderResponse(
            exchange=self.id,
            order_id=str(data.get("id")),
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

        url = f"{self.default_base_url}/v1/odr/orders/{order_id}/"
        resp = await client.delete(url, headers=self._headers())
        data = resp.json() if resp.text else {}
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

        url = f"{self.default_base_url}/v1/odr/orders/{order_id}/"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        return OrderResponse(
            exchange=self.id,
            order_id=str(data.get("id", order_id)),
            symbol=symbol,
            side=OrderSide.BUY if data.get("side") == "buy" else OrderSide.SELL,
            order_type=OrderType.LIMIT if data.get("mode") == "limit" else OrderType.MARKET,
            market_type=market_type,
            price=float(data.get("price", 0)),
            quantity=float(data.get("amount", 0)),
            filled_quantity=float(data.get("gain", 0)),
            status=OrderStatus.FILLED if data.get("state") == "closed" else OrderStatus.NEW,
            timestamp=current_timestamp_ms(),
            raw=data
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        params = {"state": "active"}
        if symbol:
            params["symbol"] = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/v1/odr/orders/"
        resp = await client.get(url, params=params, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data.get("results", data if isinstance(data, list) else []):
            sym = self.parse_symbol(o.get("symbol", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("id")),
                symbol=sym,
                side=OrderSide.BUY if o.get("side") == "buy" else OrderSide.SELL,
                order_type=OrderType.LIMIT if o.get("mode") == "limit" else OrderType.MARKET,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("amount", 0)),
                filled_quantity=float(o.get("gain", 0)),
                status=OrderStatus.NEW,
                timestamp=current_timestamp_ms(),
                raw=o
            ))
        return res
