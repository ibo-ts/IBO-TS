# -*- coding: utf-8 -*-
"""Google Analytics 4 (GA4) Server-Side Measurement Protocol Service.

Provides full dual-domain server-side event tracking for:
- ibo-ts.ir (G-VSQ9QVPZ1B) using GA_API_SECRET_IR
- ibo-ts.com (G-XE3NG3M502) using GA_API_SECRET_COM

Supports asynchronous (httpx) and synchronous execution with built-in validation
against GA4 debug endpoints (https://www.google-analytics.com/debug/mp/collect).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import uuid
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger("ga_measurement_protocol")

GA_MP_COLLECT_URL = "https://www.google-analytics.com/mp/collect"
GA_MP_DEBUG_URL = "https://www.google-analytics.com/debug/mp/collect"

# Domain Configuration Registry (non-secret metadata only; secrets read exclusively from environment)
DOMAIN_CONFIG = {
    "ir": {
        "measurement_id_env": "VITE_GA_MEASUREMENT_ID_IR",
        "secret_env": "GA_API_SECRET_IR",
        "default_measurement_id": "G-VSQ9QVPZ1B",
        "default_currency": "IRR",
        "domain_name": "ibo-ts.ir",
        "locale": "fa-IR",
    },
    "com": {
        "measurement_id_env": "VITE_GA_MEASUREMENT_ID_COM",
        "secret_env": "GA_API_SECRET_COM",
        "default_measurement_id": "G-XE3NG3M502",
        "default_currency": "USD",
        "domain_name": "ibo-ts.com",
        "locale": "en-US",
    },
}


def resolve_domain_key(domain_or_host: Optional[str]) -> str:
    """Normalize input domain, hostname or TLD to 'ir' or 'com'."""
    if not domain_or_host:
        return "com"
    lower = domain_or_host.lower().strip()
    if lower.endswith(".ir") or "ibo-ts.ir" in lower or lower == "ir":
        return "ir"
    return "com"


def hash_user_id(user_identifier: str) -> str:
    """Generate a privacy-compliant salted SHA-256 pseudonymous user_id."""
    salt = (os.getenv("GA_USER_HASH_SALT") or os.getenv("AUTH_SECRET_KEY") or "").strip()[:16]
    if not salt:
        salt = "unconfigured"
    return hashlib.sha256(f"{salt}:{user_identifier}".encode("utf-8")).hexdigest()[:32]


class GAMeasurementProtocolService:
    """Enterprise GA4 Measurement Protocol Client with dual-domain routing."""

    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout

    def get_credentials(self, domain_key: str) -> tuple[str, str]:
        """Retrieve Measurement ID and API Secret strictly from environment variables."""
        d_key = resolve_domain_key(domain_key)
        cfg = DOMAIN_CONFIG.get(d_key, DOMAIN_CONFIG["com"])
        m_id = os.getenv(cfg["measurement_id_env"], cfg["default_measurement_id"]).strip()
        secret = os.getenv(cfg["secret_env"], "").strip()
        return m_id, secret

    def build_payload(
        self,
        events: List[Dict[str, Any]],
        client_id: Optional[str] = None,
        user_id: Optional[str] = None,
        user_properties: Optional[Dict[str, Any]] = None,
        consent_analytics: bool = True,
    ) -> Dict[str, Any]:
        """Construct a standardized GA4 Measurement Protocol payload."""
        cid = client_id or str(uuid.uuid4())
        payload: Dict[str, Any] = {
            "client_id": cid,
            "events": events,
        }

        if user_id:
            payload["user_id"] = hash_user_id(user_id)

        if user_properties:
            payload["user_properties"] = {
                k: {"value": v} for k, v in user_properties.items()
            }

        # Consent Mode v2 support
        payload["consent"] = {
            "ad_user_data": "DENIED",
            "ad_personalization": "DENIED",
        }

        return payload

    async def send_event_async(
        self,
        event_name: str,
        params: Optional[Dict[str, Any]] = None,
        domain: str = "com",
        client_id: Optional[str] = None,
        user_id: Optional[str] = None,
        debug: bool = False,
    ) -> Dict[str, Any]:
        """Send a single GA4 event asynchronously via httpx."""
        d_key = resolve_domain_key(domain)
        m_id, secret = self.get_credentials(d_key)
        if not m_id or not secret:
            return {
                "status_code": 503,
                "success": False,
                "configured": False,
                "error": "GA4 Measurement Protocol API secret is not configured in environment.",
                "domain": d_key,
            }

        event_params = dict(params or {})
        event_params.setdefault("engagement_time_msec", 100)
        event_params.setdefault("domain_tld", d_key)

        events = [{"name": event_name, "params": event_params}]
        payload = self.build_payload(events, client_id=client_id, user_id=user_id)

        endpoint = GA_MP_DEBUG_URL if debug else GA_MP_COLLECT_URL
        url = f"{endpoint}?measurement_id={m_id}&api_secret={secret}"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.post(url, json=payload)
                status = res.status_code
                data: Dict[str, Any] = {}
                try:
                    data = res.json()
                except Exception as exc:
                    logger.debug("suppressed exception in ga_measurement_protocol.py: %s", exc)
                    data = {"text": res.text}

                return {
                    "status_code": status,
                    "success": (status == 200 or status == 204),
                    "measurement_id": m_id,
                    "domain": d_key,
                    "debug": debug,
                    "response": data,
                }
        except Exception as exc:
            logger.error("GA4 async dispatch error (%s): %s", d_key, exc)
            return {
                "status_code": 500,
                "success": False,
                "error": str(exc),
                "domain": d_key,
            }

    def send_event_sync(
        self,
        event_name: str,
        params: Optional[Dict[str, Any]] = None,
        domain: str = "com",
        client_id: Optional[str] = None,
        user_id: Optional[str] = None,
        debug: bool = False,
    ) -> Dict[str, Any]:
        """Send a single GA4 event synchronously (useful in background threads or tools)."""
        d_key = resolve_domain_key(domain)
        m_id, secret = self.get_credentials(d_key)
        if not m_id or not secret:
            return {
                "status_code": 503,
                "success": False,
                "configured": False,
                "error": "GA4 Measurement Protocol API secret is not configured in environment.",
                "domain": d_key,
            }

        event_params = dict(params or {})
        event_params.setdefault("engagement_time_msec", 100)
        event_params.setdefault("domain_tld", d_key)

        events = [{"name": event_name, "params": event_params}]
        payload = self.build_payload(events, client_id=client_id, user_id=user_id)

        endpoint = GA_MP_DEBUG_URL if debug else GA_MP_COLLECT_URL
        url = f"{endpoint}?measurement_id={m_id}&api_secret={secret}"

        try:
            with httpx.Client(timeout=self.timeout) as client:
                res = client.post(url, json=payload)
                status = res.status_code
                data: Dict[str, Any] = {}
                try:
                    data = res.json()
                except Exception as exc:
                    logger.debug("suppressed exception in ga_measurement_protocol.py: %s", exc)
                    data = {"text": res.text}

                return {
                    "status_code": status,
                    "success": (status == 200 or status == 204),
                    "measurement_id": m_id,
                    "domain": d_key,
                    "debug": debug,
                    "response": data,
                }
        except Exception as exc:
            logger.error("GA4 sync dispatch error (%s): %s", d_key, exc)
            return {
                "status_code": 500,
                "success": False,
                "error": str(exc),
                "domain": d_key,
            }

    # =========================================================================
    # High-Level Event Tracking Helpers
    # =========================================================================

    async def track_pageview(
        self,
        page_location: str,
        page_title: str,
        domain: str = "com",
        client_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Track server-side page view (SSR or API rendered pages)."""
        params = {
            "page_location": page_location,
            "page_title": page_title,
            "page_referrer": "",
        }
        return await self.send_event_async("page_view", params, domain=domain, client_id=client_id, user_id=user_id)

    async def track_ai_crawler_visit(
        self,
        bot_name: str,
        target_path: str,
        domain: str = "com",
        client_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Track AI crawler and search bot discovery (ChatGPT, Perplexity, Claude, Gemini)."""
        params = {
            "ai_bot_name": bot_name,
            "target_path": target_path,
            "crawler_category": "generative_engine_ai",
            "domain": resolve_domain_key(domain),
        }
        return await self.send_event_async("ai_agent_discovery", params, domain=domain, client_id=client_id)

    async def track_subscription_conversion(
        self,
        transaction_id: str,
        plan_name: str,
        amount: float,
        currency: str,
        domain: str = "com",
        client_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Track subscription purchase conversion event."""
        params = {
            "transaction_id": transaction_id,
            "value": amount,
            "currency": currency,
            "items": [
                {
                    "item_id": plan_name.lower().replace(" ", "_"),
                    "item_name": plan_name,
                    "price": amount,
                    "quantity": 1,
                }
            ],
        }
        return await self.send_event_async("purchase", params, domain=domain, client_id=client_id, user_id=user_id)

    async def track_scanner_signal(
        self,
        symbol: str,
        direction: str,
        strategy_name: str,
        exchange: str,
        confidence_pct: float,
        domain: str = "com",
    ) -> Dict[str, Any]:
        """Track high-confidence trading signal generated by the smart engine."""
        params = {
            "symbol": symbol,
            "signal_direction": direction,
            "strategy": strategy_name,
            "exchange": exchange,
            "confidence": confidence_pct,
        }
        return await self.send_event_async("signal_triggered", params, domain=domain)

    async def track_voice_stt(
        self,
        model: str,
        audio_duration_sec: float,
        domain: str = "ir",
    ) -> Dict[str, Any]:
        """Track Persian Voice STT processing via Groq Whisper."""
        params = {
            "service_provider": "Groq",
            "model_name": model,
            "audio_duration_seconds": audio_duration_sec,
        }
        return await self.send_event_async("voice_transcription", params, domain=domain)


# Global singleton instance
ga_service = GAMeasurementProtocolService()
