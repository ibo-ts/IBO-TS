"""
Bitunix Futures private (trading) client.

Endpoints / rules taken from the official docs (openapidoc.bitunix.com):
  POST /api/v1/futures/trade/place_order        (TP/SL can be attached: tpPrice/slPrice)
  GET  /api/v1/futures/position/get_pending_positions
  POST /api/v1/futures/account/change_leverage
  GET  /api/v1/futures/market/trading_pairs     (minTradeVolume, basePrecision, quotePrecision)

Authentication (headers: api-key, nonce, timestamp, sign):
  digest = SHA256(nonce + timestamp + api_key + queryParams + body)
  sign   = SHA256(digest + secret_key)
  - queryParams: query string params sorted by key (ASCII asc) and concatenated as key+value (no & or =)
  - body: the exact compact JSON string that is sent (no whitespace)
"""
import hashlib
import json
import logging
import math
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

import requests

BASE = "https://fapi.bitunix.com"
logger = logging.getLogger("BitunixTrader")


class TraderError(Exception):
    pass


def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class BitunixTrader:
    def __init__(self, api_key: str, api_secret: str, timeout: int = 8):
        self.api_key = api_key
        self.api_secret = api_secret
        self.timeout = timeout
        self.session = requests.Session()
        self._pairs: Dict[str, Dict[str, Any]] = {}
        self._pairs_ts = 0.0

    # ------------------------------------------------------------------ auth
    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.api_secret)

    def _headers(self, query_str: str, body_str: str) -> Dict[str, str]:
        nonce = uuid.uuid4().hex[:32]
        ts = str(int(time.time() * 1000))
        digest = _sha256(f"{nonce}{ts}{self.api_key}{query_str}{body_str}")
        sign = _sha256(digest + self.api_secret)
        return {
            "api-key": self.api_key,
            "nonce": nonce,
            "timestamp": ts,
            "sign": sign,
            "language": "en-US",
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, params: Optional[Dict[str, Any]] = None,
                 body: Optional[Dict[str, Any]] = None) -> Any:
        if not self.configured:
            raise TraderError("API key / secret not configured")
        params = {k: v for k, v in (params or {}).items() if v is not None}
        query_str = "".join(f"{k}{params[k]}" for k in sorted(params))
        body_str = json.dumps(body, separators=(",", ":")) if body is not None else ""
        headers = self._headers(query_str, body_str)
        url = BASE + path
        # IMPORTANT: send the exact string that was signed (data=), never json=
        resp = self.session.request(
            method, url, params=params or None,
            data=body_str if body is not None else None,
            headers=headers, timeout=self.timeout,
        )
        try:
            payload = resp.json()
        except Exception:
            raise TraderError(f"HTTP {resp.status_code}: non-JSON response")
        if payload.get("code") != 0:
            raise TraderError(f"code={payload.get('code')} msg={payload.get('msg')}")
        return payload.get("data")

    # ------------------------------------------------------------ market info
    def get_pair(self, symbol: str) -> Optional[Dict[str, Any]]:
        if time.time() - self._pairs_ts > 3600 or symbol not in self._pairs:
            r = self.session.get(f"{BASE}/api/v1/futures/market/trading_pairs", timeout=self.timeout)
            data = r.json().get("data") or []
            self._pairs = {p["symbol"]: p for p in data if "symbol" in p}
            self._pairs_ts = time.time()
        return self._pairs.get(symbol)

    def calc_qty(self, symbol: str, usdt: float, leverage: int, price: float) -> Tuple[Optional[float], str]:
        """qty (base coin) = usdt * leverage / price, floored to basePrecision. Never exceeds the budget."""
        pair = self.get_pair(symbol)
        if not pair or price <= 0:
            return None, "pair info unavailable"
        prec = int(pair.get("basePrecision", 4))
        step = 10 ** (-prec)
        qty = math.floor((usdt * max(1, leverage) / price) / step + 1e-9) * step
        qty = round(qty, prec)
        min_vol = float(pair.get("minTradeVolume", 0) or 0)
        if qty < min_vol or qty <= 0:
            need = min_vol * price / max(1, leverage)
            return None, f"below min volume {min_vol} (needs ~{need:.2f} USDT margin at x{leverage})"
        return qty, "ok"

    def fmt_price(self, symbol: str, price: float) -> str:
        pair = self.get_pair(symbol) or {}
        prec = int(pair.get("quotePrecision", 6))
        return f"{price:.{prec}f}"

    # ---------------------------------------------------------------- account
    def change_leverage(self, symbol: str, leverage: int) -> None:
        self._request("POST", "/api/v1/futures/account/change_leverage",
                      body={"symbol": symbol, "marginCoin": "USDT", "leverage": int(leverage)})

    def change_position_mode(self, mode: str = "HEDGE") -> bool:
        """Ensure account position mode matches HEDGE or ONE_WAY. Returns True if already set or switched."""
        target = "HEDGE" if str(mode).upper() == "HEDGE" else "ONE_WAY"
        try:
            acct = self._request("GET", "/api/v1/futures/account", params={"marginCoin": "USDT"})
            if isinstance(acct, dict) and str(acct.get("positionMode", "")).upper() == target:
                return True
        except Exception:
            pass
        try:
            self._request("POST", "/api/v1/futures/account/change_position_mode",
                          body={"positionMode": target})
            return True
        except TraderError as e:
            logger.warning("change_position_mode(%s) skipped: %s", target, e)
            return False

    def get_pending_positions(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        data = self._request("GET", "/api/v1/futures/position/get_pending_positions",
                             params={"symbol": symbol})
        if isinstance(data, dict):
            return data.get("positionList") or []
        return data or []

    def get_pending_tpsl_orders(self, symbol: Optional[str] = None,
                                position_id: Optional[str] = None) -> List[Dict[str, Any]]:
        data = self._request("GET", "/api/v1/futures/tpsl/get_pending_orders",
                             params={"symbol": symbol, "positionId": position_id})
        if isinstance(data, dict):
            return data.get("orderList") or data.get("list") or []
        return data or []

    def get_max_leverage(self, symbol: str) -> int:
        pair = self.get_pair(symbol)
        if pair and "maxLeverage" in pair:
            try:
                return int(pair["maxLeverage"])
            except Exception:
                pass
        return 50

    def find_open_position(self, symbol: str, is_long: bool) -> Optional[Dict[str, Any]]:
        """Finds matching pending position dict on Bitunix for symbol and direction."""
        try:
            positions = self.get_pending_positions(symbol)
            for p in positions:
                if p.get("symbol") != symbol:
                    continue
                vol = float(p.get("qty") or p.get("holdVol") or p.get("total") or 0.0)
                if vol <= 0:
                    continue
                side = str(p.get("side") or p.get("positionSide") or p.get("holdSide") or "").upper()
                if is_long and side in ("BUY", "LONG"):
                    return p
                if (not is_long) and side in ("SELL", "SHORT"):
                    return p
        except Exception as e:
            logger.warning("Error querying pending positions for %s: %s", symbol, e)
        return None

    def has_open_position(self, symbol: str, is_long: bool) -> bool:
        """Returns True if exchange already has an active position for symbol in the specified direction."""
        return self.find_open_position(symbol, is_long) is not None

    # ----------------------------------------------------------------- orders
    def place_market_order(self, symbol: str, is_long: bool, qty: float, tp_price: float,
                           sl_price: float, hedge_mode: bool = True,
                           client_id: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "symbol": symbol,
            "side": "BUY" if is_long else "SELL",
            "orderType": "MARKET",
            "qty": str(qty),
            "reduceOnly": False,
            "clientId": client_id or uuid.uuid4().hex[:24],
        }
        if tp_price > 0:
            body["tpPrice"] = self.fmt_price(symbol, tp_price)
            body["tpStopType"] = "LAST_PRICE"
            body["tpOrderType"] = "MARKET"
        if sl_price > 0:
            body["slPrice"] = self.fmt_price(symbol, sl_price)
            body["slStopType"] = "LAST_PRICE"
            body["slOrderType"] = "MARKET"

        if hedge_mode:
            body["tradeSide"] = "OPEN"
        data = self._request("POST", "/api/v1/futures/trade/place_order", body=body)
        return data or {}

    def disable_tp_set_trailing_sl(self, symbol: str, is_long: bool, sl_price: float,
                                   position_id: Optional[str] = None) -> Optional[str]:
        """Cancels fixed TP on the exchange (TP=OFF) and places/updates an SL-only protection order."""
        pid = position_id
        if not pid:
            pos = self.find_open_position(symbol, is_long)
            pid = pos.get("positionId") if pos else None
        if not pid:
            return None

        sl_str = self.fmt_price(symbol, sl_price)
        try:
            pending_tpsl = self.get_pending_tpsl_orders(symbol=symbol, position_id=pid)
            had_tp = any(float(o.get("tpPrice") or 0) > 0 for o in pending_tpsl)
            if had_tp:
                for o in pending_tpsl:
                    oid = o.get("id") or o.get("orderId")
                    if oid:
                        try:
                            self._request("POST", "/api/v1/futures/tpsl/cancel_order",
                                          body={"symbol": symbol, "orderId": str(oid)})
                        except TraderError as e:
                            logger.debug("cancel_order tpsl %s warning: %s", oid, e)
                self._request("POST", "/api/v1/futures/tpsl/place_order", body={
                    "symbol": symbol,
                    "positionId": str(pid),
                    "slPrice": sl_str,
                    "slStopType": "LAST_PRICE",
                    "slOrderType": "MARKET",
                })
            else:
                self._request("POST", "/api/v1/futures/tpsl/position/modify_order", body={
                    "symbol": symbol,
                    "positionId": str(pid),
                    "slPrice": sl_str,
                    "slStopType": "LAST_PRICE",
                })
        except TraderError as e:
            logger.warning("Exchange trailing SL sync failed for %s (%s): %s", symbol, pid, e)
        return str(pid)

    def close_market_position(self, symbol: str, is_long: bool, qty: float,
                              hedge_mode: bool = True, position_id: Optional[str] = None) -> Dict[str, Any]:
        """Closes an active position immediately on Bitunix (Hedge-mode safe using positionId)."""
        pid = position_id
        if not pid:
            pos = self.find_open_position(symbol, is_long)
            if pos:
                pid = pos.get("positionId")
                if not qty:
                    qty = float(pos.get("qty") or pos.get("holdVol") or 0.0)

        # Preferred full close in Hedge/One-Way when positionId is known
        if pid:
            try:
                data = self._request("POST", "/api/v1/futures/trade/flash_close_position",
                                     body={"positionId": str(pid)})
                return data or {}
            except TraderError as e:
                logger.warning("flash_close_position(%s) failed, trying place_order CLOSE: %s", pid, e)

        pair = self.get_pair(symbol)
        prec = int(pair.get("basePrecision", 4)) if pair else 4
        clean_qty = round(qty, prec)
        body: Dict[str, Any] = {
            "symbol": symbol,
            # Per Bitunix Hedge Mode docs: closing LONG uses side=BUY & tradeSide=CLOSE (+positionId)
            "side": ("BUY" if is_long else "SELL") if hedge_mode else ("SELL" if is_long else "BUY"),
            "orderType": "MARKET",
            "qty": str(clean_qty),
            "clientId": uuid.uuid4().hex[:24],
        }
        if hedge_mode:
            body["tradeSide"] = "CLOSE"
            if pid:
                body["positionId"] = str(pid)
        else:
            body["reduceOnly"] = True
        data = self._request("POST", "/api/v1/futures/trade/place_order", body=body)
        return data or {}
