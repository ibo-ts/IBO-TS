"""Ramzinex Exchange Adapter (Leading Iranian Crypto Platform - Spot Trading)."""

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


class RamzinexExchange(BaseExchange):
    id = "ramzinex"
    name = "Ramzinex"
    region = "iranian"
    spot_supported = True
    futures_supported = False
    auth_methods = ["token", "api_key_secret"]
    supports_testnet = False  # Ramzinex does not offer a public testnet API
    default_base_url = "https://publicapi.ramzinex.com"
    documentation_url = "https://api-doc.ramzinex.com/"
    notes = "Ramzinex Public and Private Trading API supporting Toman and USDT Spot pairs."

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.testnet:
            self.default_base_url = "https://publicapi.ramzinex.com"

    def format_symbol(self, unified_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        # e.g. BTC/IRT -> btctoman
        parts = unified_symbol.replace("-", "/").split("/")
        if len(parts) == 2:
            base, quote = parts[0].lower(), parts[1].lower()
            if quote in ["irt", "rls"]:
                quote = "toman"
            return f"{base}{quote}"
        return unified_symbol.lower()

    def parse_symbol(self, exchange_symbol: str, market_type: MarketType = MarketType.SPOT) -> str:
        s = exchange_symbol.lower()
        if s.endswith("toman"):
            base = s[:-5].upper()
            return f"{base}/IRT"
        elif s.endswith("usdt"):
            base = s[:-4].upper()
            return f"{base}/USDT"
        return exchange_symbol.upper()

    def _headers(self) -> Dict[str, str]:
        token = self.api_key or self.secret_key
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def _handle_error(self, resp_data: Any, status_code: int):
        if status_code >= 400 or (isinstance(resp_data, dict) and resp_data.get("status") not in [0, 200, None]):
            msg = resp_data.get("msg", resp_data.get("message", str(resp_data))) if isinstance(resp_data, dict) else str(resp_data)
            if status_code in [401, 403]:
                raise AuthenticationError(f"Ramzinex Auth Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            elif status_code == 429:
                raise RateLimitError(f"Ramzinex Rate Limit: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)
            else:
                raise ExchangeError(f"Ramzinex Error: {msg}", exchange=self.id, status_code=status_code, raw_response=resp_data)

    async def fetch_ticker(self, symbol: str, market_type: MarketType = MarketType.SPOT) -> Ticker:
        self.validate_market_support(market_type)
        client = await self.get_client()
        rz_symbol = self.format_symbol(symbol, market_type)

        url = f"{self.default_base_url}/exchange/api/v1.0/exchange/pairs"
        resp = await client.get(url)
        data = resp.json()
        self._handle_error(data, resp.status_code)

        pair_data = None
        for p in data.get("data", []):
            if p.get("name_en", "").lower() == rz_symbol or p.get("url_name", "").lower() == rz_symbol:
                pair_data = p
                break

        if not pair_data:
            raise ExchangeError(f"Pair '{symbol}' (normalized '{rz_symbol}') not found on Ramzinex", exchange=self.id)

        buy_price = float(pair_data.get("buy", 0))
        sell_price = float(pair_data.get("sell", 0))

        return Ticker(
            symbol=symbol,
            exchange=self.id,
            market_type=market_type,
            last_price=buy_price,
            bid_price=buy_price,
            ask_price=sell_price,
            high_24h=float(pair_data.get("financial", {}).get("last24h", {}).get("highest", 0)),
            low_24h=float(pair_data.get("financial", {}).get("last24h", {}).get("lowest", 0)),
            volume_24h=float(pair_data.get("financial", {}).get("last24h", {}).get("base_volume", 0)),
            quote_volume_24h=float(pair_data.get("financial", {}).get("last24h", {}).get("quote_volume", 0)),
            change_24h_percent=float(pair_data.get("financial", {}).get("last24h", {}).get("change_percent", 0)),
            timestamp=current_timestamp_ms(),
            raw=pair_data
        )

    async def fetch_order_book(self, symbol: str, market_type: MarketType = MarketType.SPOT, limit: int = 20) -> OrderBook:
        self.validate_market_support(market_type)
        client = await self.get_client()
        rz_symbol = self.format_symbol(symbol, market_type)

        # Get pair id first or query directly
        url = f"{self.default_base_url}/exchange/api/v1.0/exchange/pairs"
        resp = await client.get(url)
        data = resp.json()
        pair_id = 1
        for p in data.get("data", []):
            if p.get("name_en", "").lower() == rz_symbol:
                pair_id = p.get("pair_id", 1)
                break

        ob_url = f"{self.default_base_url}/exchange/api/v1.0/exchange/orderbooks/{pair_id}/buys_sells"
        ob_resp = await client.get(ob_url)
        ob_data = ob_resp.json()
        self._handle_error(ob_data, ob_resp.status_code)

        d = ob_data.get("data", {})
        bids = [OrderBookEntry(price=float(b[0]), quantity=float(b[1])) for b in d.get("buys", [])[:limit]]
        asks = [OrderBookEntry(price=float(a[0]), quantity=float(a[1])) for a in d.get("sells", [])[:limit]]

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

        url = f"{self.default_base_url}/exchange/api/v1.0/exchange/users/wallets"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        balances = []
        for w in data.get("data", []):
            cur = w.get("symbol", "").upper()
            total = float(w.get("amount", 0))
            free = float(w.get("available_amount", total))
            locked = total - free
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
        rz_symbol = self.format_symbol(order.symbol, order.market_type)

        body: Dict[str, Any] = {
            "pair": rz_symbol,
            "type": order.side.value.lower(),
            "amount": order.quantity
        }
        if order.order_type == OrderType.LIMIT:
            if not order.price:
                raise InvalidOrderError("Limit orders require a price on Ramzinex", exchange=self.id)
            body["price"] = order.price

        url = f"{self.default_base_url}/exchange/api/v1.0/exchange/orders"
        resp = await client.post(url, json=body, headers=self._headers())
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

        url = f"{self.default_base_url}/exchange/api/v1.0/exchange/orders/{order_id}"
        resp = await client.delete(url, headers=self._headers())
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

        url = f"{self.default_base_url}/exchange/api/v1.0/exchange/orders/{order_id}"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        o = data.get("data", {})
        return OrderResponse(
            exchange=self.id,
            order_id=str(o.get("order_id", order_id)),
            symbol=symbol,
            side=OrderSide.BUY if o.get("type") == "buy" else OrderSide.SELL,
            order_type=OrderType.LIMIT,
            market_type=market_type,
            price=float(o.get("price", 0)),
            quantity=float(o.get("amount", 0)),
            filled_quantity=float(o.get("executed_amount", 0)),
            status=OrderStatus.FILLED if o.get("status") == "done" else OrderStatus.NEW,
            timestamp=current_timestamp_ms(),
            raw=o
        )

    async def fetch_open_orders(self, symbol: Optional[str] = None, market_type: MarketType = MarketType.SPOT) -> List[OrderResponse]:
        self.validate_market_support(market_type)
        self.validate_credentials()
        client = await self.get_client()

        url = f"{self.default_base_url}/exchange/api/v1.0/exchange/orders/active"
        resp = await client.get(url, headers=self._headers())
        data = resp.json()
        self._handle_error(data, resp.status_code)

        res = []
        for o in data.get("data", []):
            sym = self.parse_symbol(o.get("pair", ""))
            res.append(OrderResponse(
                exchange=self.id,
                order_id=str(o.get("order_id")),
                symbol=sym,
                side=OrderSide.BUY if o.get("type") == "buy" else OrderSide.SELL,
                order_type=OrderType.LIMIT,
                market_type=market_type,
                price=float(o.get("price", 0)),
                quantity=float(o.get("amount", 0)),
                filled_quantity=float(o.get("executed_amount", 0)),
                status=OrderStatus.NEW,
                timestamp=current_timestamp_ms(),
                raw=o
            ))
        return res
