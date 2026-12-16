from __future__ import annotations
"""Unified Dual-Domain Analytics & Growth Telemetry Engine for Super-Agent & Admin CMS.

Aggregates live data across both `ibo-ts.com` (Global EN) and `ibo-ts.ir` (Iran FA):
1. Cloudflare GraphQL Analytics (requests, unique visitors, top countries, threats).
2. Google Analytics 4 Data API (active users, sessions, conversions, peak hours).
3. Google Search Console API (top queries, clicks, impressions, CTR, average position).

All external APIs fail closed with clear status when credentials/tokens are missing.
"""


import datetime
import json
import logging
import os
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote, urlencode

import httpx

logger = logging.getLogger(__name__)

CREDENTIALS_DIR = Path(__file__).resolve().parent.parent / "credentials"
OAUTH_CLIENT_PATH = CREDENTIALS_DIR / "google_oauth_client.json"
OAUTH_TOKEN_PATH = CREDENTIALS_DIR / "google_oauth_token.json"

GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/analytics.readonly",
    "https://www.googleapis.com/auth/webmasters.readonly",
]

CLOUDFLARE_GQL_URL = "https://api.cloudflare.com/client/v4/graphql"
GA4_REPORT_URL = "https://analyticsdata.googleapis.com/v1beta/properties/{property_id}:runReport"
GSC_QUERY_URL = "https://www.googleapis.com/webmasters/v3/sites/{site_url}/searchAnalytics/query"


def _load_oauth_client() -> Optional[dict[str, Any]]:
    if not OAUTH_CLIENT_PATH.exists():
        return None
    try:
        data = json.loads(OAUTH_CLIENT_PATH.read_text(encoding="utf-8"))
        return data.get("installed") or data.get("web") or data
    except Exception as exc:
        logger.debug("suppressed exception in super_agent_analytics.py: %s", exc)
        return None


def get_google_oauth_url() -> Optional[str]:
    """Build the 1-time Google OAuth2 consent URL for GA4 + Search Console read access."""
    client = _load_oauth_client()
    if not client:
        return None
    params = {
        "client_id": client["client_id"],
        "redirect_uri": (client.get("redirect_uris") or ["http://localhost"])[0],
        "response_type": "code",
        "scope": " ".join(GOOGLE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


async def exchange_google_oauth_code(code: str) -> dict[str, Any]:
    """Exchange an OAuth2 authorization code for access + refresh tokens and persist."""
    client = _load_oauth_client()
    if not client:
        return {"ok": False, "error": "google_oauth_client.json not found"}
    redirect_uri = (client.get("redirect_uris") or ["http://localhost"])[0]
    async with httpx.AsyncClient(timeout=15.0) as http:
        resp = await http.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code.strip(),
                "client_id": client["client_id"],
                "client_secret": client["client_secret"],
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
    data = resp.json() if resp.content else {}
    if resp.status_code == 200 and data.get("refresh_token"):
        CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
        OAUTH_TOKEN_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return {"ok": True, "message": "Google OAuth refresh token saved."}
    return {"ok": False, "error": data.get("error_description") or data.get("error") or f"HTTP {resp.status_code}"}


async def _get_google_access_token() -> Optional[str]:
    """Refresh and return a short-lived Google OAuth2 access token."""
    client = _load_oauth_client()
    if not client:
        return None
    refresh_token = os.getenv("GOOGLE_ANALYTICS_REFRESH_TOKEN", "").strip()
    if not refresh_token and OAUTH_TOKEN_PATH.exists():
        try:
            refresh_token = json.loads(OAUTH_TOKEN_PATH.read_text(encoding="utf-8")).get("refresh_token", "")
        except Exception as exc:
            logger.debug("suppressed exception in super_agent_analytics.py: %s", exc)
            refresh_token = ""
    if not refresh_token:
        return None

    try:
        async with httpx.AsyncClient(timeout=10.0) as http:
            resp = await http.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": client["client_id"],
                    "client_secret": client["client_secret"],
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
        if resp.status_code == 200:
            return resp.json().get("access_token")
    except Exception as exc:
        logger.warning("Google OAuth refresh failed: %s", exc)
    return None


async def fetch_cloudflare_zone_analytics(zone_id: str, days: int = 7) -> dict[str, Any]:
    """Query Cloudflare GraphQL API for requests, uniques, threats, and top countries."""
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    if not token or not zone_id:
        return {"ok": False, "error": "Cloudflare token or zone_id missing"}

    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=days)
    query = """
    query ($zoneTag: string!, $since: Date!, $until: Date!) {
      viewer {
        zones(filter: {zoneTag: $zoneTag}) {
          httpRequests1dGroups(limit: 14, filter: {date_geq: $since, date_leq: $until}, orderBy: [date_ASC]) {
            dimensions { date }
            sum {
              requests
              pageViews
              threats
              bytes
              countryMap { clientCountryName requests threats }
            }
            uniq { uniques }
          }
        }
      }
    }
    """
    try:
        async with httpx.AsyncClient(timeout=15.0) as http:
            resp = await http.post(
                CLOUDFLARE_GQL_URL,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json={
                    "query": query,
                    "variables": {
                        "zoneTag": zone_id,
                        "since": start_date.isoformat(),
                        "until": end_date.isoformat(),
                    },
                },
            )
        body = resp.json() if resp.content else {}
        zones = (((body.get("data") or {}).get("viewer") or {}).get("zones") or [])
        if not zones:
            return {"ok": False, "error": str(body.get("errors") or "No zone data")}

        groups = zones[0].get("httpRequests1dGroups") or []
        total_requests = sum((g.get("sum") or {}).get("requests", 0) for g in groups)
        total_pageviews = sum((g.get("sum") or {}).get("pageViews", 0) for g in groups)
        total_uniques = sum((g.get("uniq") or {}).get("uniques", 0) for g in groups)
        total_threats = sum((g.get("sum") or {}).get("threats", 0) for g in groups)

        countries: dict[str, int] = {}
        for g in groups:
            for c in (g.get("sum") or {}).get("countryMap") or []:
                name = c.get("clientCountryName") or "Unknown"
                countries[name] = countries.get(name, 0) + int(c.get("requests") or 0)
        top_countries = sorted(countries.items(), key=lambda x: x[1], reverse=True)[:10]

        return {
            "ok": True,
            "days": days,
            "requests": total_requests,
            "page_views": total_pageviews,
            "unique_visitors": total_uniques,
            "threats_blocked": total_threats,
            "top_countries": [{"country": k, "requests": v} for k, v in top_countries],
        }
    except Exception as exc:
        logger.warning("Cloudflare analytics fetch failed: %s", exc)
        return {"ok": False, "error": str(exc)}


async def fetch_ga4_summary(property_id: str, days: int = 7) -> dict[str, Any]:
    """Fetch GA4 active users, sessions, and top hours via GA4 Data API."""
    access_token = await _get_google_access_token()
    if not access_token or not property_id:
        return {"ok": False, "error": "Google OAuth token not authorized yet" if not access_token else "Property ID missing"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as http:
            resp = await http.post(
                GA4_REPORT_URL.format(property_id=property_id),
                headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                json={
                    "dateRanges": [{"startDate": f"{days}daysAgo", "endDate": "today"}],
                    "dimensions": [{"name": "sessionSourceMedium"}],
                    "metrics": [{"name": "activeUsers"}, {"name": "sessions"}],
                    "limit": 10,
                },
            )
        if resp.status_code != 200:
            return {"ok": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}"}
        data = resp.json()
        rows = []
        for r in data.get("rows") or []:
            src = ((r.get("dimensionValues") or [{}])[0]).get("value", "direct")
            vals = r.get("metricValues") or []
            rows.append({
                "source_medium": src,
                "active_users": int(vals[0].get("value", 0)) if len(vals) > 0 else 0,
                "sessions": int(vals[1].get("value", 0)) if len(vals) > 1 else 0,
            })
        return {"ok": True, "days": days, "sources": rows}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


async def fetch_gsc_top_queries(site_url: str, days: int = 7) -> dict[str, Any]:
    """Fetch top Search Console queries for `sc-domain:ibo-ts.com` or `sc-domain:ibo-ts.ir`."""
    access_token = await _get_google_access_token()
    if not access_token:
        return {"ok": False, "error": "Google OAuth token not authorized yet"}

    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=days)
    encoded_site = quote(site_url, safe="")
    try:
        async with httpx.AsyncClient(timeout=15.0) as http:
            resp = await http.post(
                GSC_QUERY_URL.format(site_url=encoded_site),
                headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                json={
                    "startDate": start_date.isoformat(),
                    "endDate": end_date.isoformat(),
                    "dimensions": ["query"],
                    "rowLimit": 15,
                },
            )
        if resp.status_code != 200:
            return {"ok": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}"}
        rows = resp.json().get("rows") or []
        return {
            "ok": True,
            "days": days,
            "queries": [
                {
                    "query": (r.get("keys") or [""])[0],
                    "clicks": r.get("clicks", 0),
                    "impressions": r.get("impressions", 0),
                    "ctr": round(float(r.get("ctr", 0)) * 100, 2),
                    "position": round(float(r.get("position", 0)), 1),
                }
                for r in rows
            ],
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


async def get_dual_domain_analytics_summary(days: int = 7) -> dict[str, Any]:
    """Return unified Cloudflare + GA4 + Search Console summary for both `.com` and `.ir`."""
    z_com = os.getenv("CLOUDFLARE_ZONE_ID_COM", "").strip()
    z_ir = os.getenv("CLOUDFLARE_ZONE_ID_IR", "").strip()
    ga_com = os.getenv("GA4_PROPERTY_ID_COM", "").strip()
    ga_ir = os.getenv("GA4_PROPERTY_ID_IR", "").strip()

    cf_com = await fetch_cloudflare_zone_analytics(z_com, days=days)
    cf_ir = await fetch_cloudflare_zone_analytics(z_ir, days=days)
    ga4_com = await fetch_ga4_summary(ga_com, days=days)
    ga4_ir = await fetch_ga4_summary(ga_ir, days=days)
    gsc_com = await fetch_gsc_top_queries("sc-domain:ibo-ts.com", days=days)
    gsc_ir = await fetch_gsc_top_queries("sc-domain:ibo-ts.ir", days=days)

    return {
        "status": "success",
        "days": days,
        "google_oauth_connected": bool(await _get_google_access_token()),
        "google_oauth_url": get_google_oauth_url(),
        "domains": {
            "ibo-ts.com": {"cloudflare": cf_com, "ga4": ga4_com, "search_console": gsc_com},
            "ibo-ts.ir": {"cloudflare": cf_ir, "ga4": ga4_ir, "search_console": gsc_ir},
        },
    }

