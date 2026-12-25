# -*- coding: utf-8 -*-
"""Bilingual (fa/en) crypto news pipeline: ingest endpoint for the automated
editorial pipeline (Make/Gemini), plus SEO/AEO/GEO server-rendered list and
article pages so every published story stays crawlable and indexable on both
ibo-ts.ir (fa) and ibo-ts.com (en).

Content safety: every inbound article is screened through the same
misleading-claims guard used by the Telegram editorial pipeline before it is
stored, and any accidental secret/token is redacted. This endpoint never
auto-approves financial-advice language — see MISLEADING_CLAIMS below.
"""

from __future__ import annotations

import os
import re
import unicodedata
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy.exc import ProgrammingError, OperationalError

from core.vault.database import get_db
from core.vault.models import NewsArticle, get_utc_now
from core.telegram_control_plane import redact_secrets
from core.telegram_editorial_pipeline import _MISLEADING_CLAIMS  # reuse the same compliance list

router = APIRouter(prefix="/api/v1/news", tags=["News"])  # ingest + JSON feed (private/API)
public_router = APIRouter(prefix="/news", tags=["News Public"])  # crawlable HTML pages

_SITE_FA = "https://ibo-ts.ir"
_SITE_EN = "https://ibo-ts.com"


def _slugify(text: str, fallback: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:80] if text else fallback


def _check_misleading(*texts: str) -> None:
    lowered = " ".join(t.lower() for t in texts if t)
    for phrase in _MISLEADING_CLAIMS:
        if phrase.lower() in lowered:
            raise HTTPException(
                status_code=422,
                detail=f"rejected_misleading_claim: content contains a disallowed phrase ('{phrase}')",
            )


class NewsIngestPayload(BaseModel):
    title_fa: str = Field(..., max_length=300)
    title_en: str = Field(..., max_length=300)
    body_fa: str
    body_en: str
    hashtags_fa: Optional[str] = None
    hashtags_en: Optional[str] = None
    pairs: Optional[str] = None
    trend: Optional[str] = None
    source_name: Optional[str] = None
    source_url: Optional[str] = None


def _require_ingest_secret(request: Request) -> None:
    expected = os.getenv("NEWS_INGEST_SECRET", "")
    provided = request.headers.get("x-ingest-secret", "")
    if not expected or provided != expected:
        raise HTTPException(status_code=401, detail="invalid_or_missing_ingest_secret")


@router.post("/ingest", include_in_schema=False)
async def ingest_news(
    payload: NewsIngestPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Called by the Make/Gemini editorial pipeline after it generates a bilingual draft."""
    _require_ingest_secret(request)
    _check_misleading(payload.title_fa, payload.body_fa, payload.title_en, payload.body_en)

    title_fa = redact_secrets(payload.title_fa)
    title_en = redact_secrets(payload.title_en)
    body_fa = redact_secrets(payload.body_fa)
    body_en = redact_secrets(payload.body_en)

    base_slug = _slugify(payload.title_en or payload.title_fa, fallback="news")
    slug = f"{base_slug}-{int(datetime.now(timezone.utc).timestamp())}"

    article = NewsArticle(
        slug=slug,
        title_fa=title_fa,
        title_en=title_en,
        body_fa=body_fa,
        body_en=body_en,
        hashtags_fa=payload.hashtags_fa,
        hashtags_en=payload.hashtags_en,
        pairs=payload.pairs,
        trend=payload.trend,
        source_name=payload.source_name,
        source_url=payload.source_url,
    )
    db.add(article)
    try:
        await db.commit()
    except (ProgrammingError, OperationalError) as exc:
        # Self-heal: the news_articles table may not exist yet if this is the
        # first deploy after adding the model (create_all can race with an
        # in-flight request on cold start). Create it once, then retry.
        if "does not exist" not in str(exc).lower():
            raise
        await db.rollback()
        await db.run_sync(lambda sync_session: NewsArticle.__table__.create(bind=sync_session.connection(), checkfirst=True))
        db.add(article)
        await db.commit()
    await db.refresh(article)

    return {
        "status": "ok",
        "slug": article.slug,
        "url_fa": f"{_SITE_FA}/news/{article.slug}",
        "url_en": f"{_SITE_EN}/news/{article.slug}",
    }


@router.get("/feed.json", include_in_schema=False)
async def list_news_json(
    limit: int = Query(30, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(NewsArticle).order_by(desc(NewsArticle.published_at)).limit(limit)
        )
    ).scalars().all()
    return {
        "status": "ok",
        "items": [
            {
                "slug": r.slug,
                "title_fa": r.title_fa,
                "title_en": r.title_en,
                "pairs": r.pairs,
                "trend": r.trend,
                "published_at": r.published_at.isoformat() if r.published_at else None,
            }
            for r in rows
        ],
    }


def _lang_from_host(request: Request) -> str:
    host = (request.headers.get("host") or "").lower()
    return "fa" if host.endswith(".ir") or "ibo-ts.ir" in host else "en"


_PROMO_FA = (
    '<div style="margin-top:2rem;padding:1.25rem 1.5rem;border-radius:16px;'
    'background:var(--canvas-alt,#F3F4F6);border:1px solid var(--border-light,#E5E7EB);">'
    '<div style="font-weight:800;color:var(--brand-indigo,#6366F1);margin-bottom:.4rem;">'
    "\U0001F4E3 تبلیغ | IBOTS</div>"
    "<p style=\"margin:0;\">معامله‌گر خسته نشو! ربات معامله‌گر هوشمند IBOTS به‌صورت ۲۴ ساعته بازار رو تحلیل می‌کنه. "
    'برای اشتراک و همکاری فروش: <a href="https://ibo-ts.ir">ibo-ts.ir</a></p></div>'
)
_PROMO_EN = (
    '<div style="margin-top:2rem;padding:1.25rem 1.5rem;border-radius:16px;'
    'background:var(--canvas-alt,#F3F4F6);border:1px solid var(--border-light,#E5E7EB);">'
    '<div style="font-weight:800;color:var(--brand-indigo,#6366F1);margin-bottom:.4rem;">'
    "\U0001F4E3 Ad | IBOTS</div>"
    '<p style="margin:0;">Your trading edge starts here! IBOTS\'s 24/7 trading signal bot analyzes the market for you. '
    'Subscriptions &amp; partnerships: <a href="https://ibo-ts.com">ibo-ts.com</a></p></div>'
)

_DISCLAIMER_FA = "این خبر صرفاً تحلیل خبری است، نه توصیه سرمایه‌گذاری."
_DISCLAIMER_EN = "This is market commentary, not financial advice."


@public_router.get("/{slug}", include_in_schema=False)
async def get_news_article_html(slug: str, request: Request, db: AsyncSession = Depends(get_db)):
    """Server-rendered, crawlable NewsArticle page — same SEO/AEO/GEO pattern as
    /performance/journal-article, available bilingually via hreflang alternates."""
    article = (
        await db.execute(select(NewsArticle).where(NewsArticle.slug == slug))
    ).scalar_one_or_none()
    if article is None:
        raise HTTPException(status_code=404, detail="news_article_not_found")

    lang = _lang_from_host(request)
    is_fa = lang == "fa"
    title = article.title_fa if is_fa else article.title_en
    body = article.body_fa if is_fa else article.body_en
    hashtags = (article.hashtags_fa if is_fa else article.hashtags_en) or ""
    promo = _PROMO_FA if is_fa else _PROMO_EN
    disclaimer = _DISCLAIMER_FA if is_fa else _DISCLAIMER_EN
    pairs_line = (
        f"\u062c\u0641\u062a\u200c\u0627\u0631\u0632\u0647\u0627\u06cc \u0645\u0631\u062a\u0628\u0637: {article.pairs} | \u0631\u0648\u0646\u062f: {article.trend}"
        if is_fa
        else f"Related pairs: {article.pairs} | Trend: {article.trend}"
    ) if article.pairs else ""

    published_iso = (article.published_at or get_utc_now()).isoformat()
    canonical = f"{_SITE_FA if is_fa else _SITE_EN}/news/{article.slug}"

    html = f"""<!DOCTYPE html>
<html lang="{'fa' if is_fa else 'en'}" dir="{'rtl' if is_fa else 'ltr'}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — IBO-TS News</title>
<meta name="description" content="{(body[:150] + '...') if len(body) > 150 else body}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="fa-IR" href="{_SITE_FA}/news/{article.slug}">
<link rel="alternate" hreflang="en" href="{_SITE_EN}/news/{article.slug}">
<link rel="alternate" hreflang="x-default" href="{_SITE_EN}/news/{article.slug}">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{(body[:150] + '...') if len(body) > 150 else body}">
<meta property="og:url" content="{canonical}">
<link rel="icon" type="image/png" href="/static/assets/icons/favicon.png">
<link rel="stylesheet" href="/static/design-system.css">
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "NewsArticle",
  "headline": "{title}",
  "description": "{(body[:200] + '...') if len(body) > 200 else body}",
  "datePublished": "{published_iso}",
  "dateModified": "{published_iso}",
  "author": {{"@type": "Organization", "name": "IBO-TS Editorial Desk"}},
  "publisher": {{"@type": "Organization", "name": "IBO-TS", "url": "{_SITE_EN}"}}
}}
</script>
</head>
<body>
<main style="max-width:760px;margin:0 auto;padding:2.5rem 1.5rem;">
  <div style="font-size:.85rem;color:var(--brand-indigo,#6366F1);font-weight:700;">IBO-TS NEWS</div>
  <h1 style="font-size:1.6rem;font-weight:900;margin:.5rem 0 1rem;">{title}</h1>
  <p style="line-height:2;white-space:pre-wrap;">{body}</p>
  {f'<p style="margin-top:1rem;font-weight:600;">{pairs_line}</p>' if pairs_line else ''}
  <p style="font-size:.8rem;color:#888;margin-top:.5rem;">{hashtags}</p>
  <p style="font-size:.75rem;color:#999;font-style:italic;">{disclaimer}</p>
  {promo}
  <p style="margin-top:2rem;"><a href="/news">{'بازگشت به اخبار' if is_fa else 'Back to news'}</a></p>
</main>
</body>
</html>"""
    return HTMLResponse(content=html)


@public_router.get("", include_in_schema=False, name="news_list_html")
async def get_news_list_html(request: Request, db: AsyncSession = Depends(get_db)):
    if "application/json" in (request.headers.get("accept") or ""):
        return await list_news_json(limit=30, db=db)

    rows = (
        await db.execute(select(NewsArticle).order_by(desc(NewsArticle.published_at)).limit(30))
    ).scalars().all()
    lang = _lang_from_host(request)
    is_fa = lang == "fa"
    site = _SITE_FA if is_fa else _SITE_EN

    items_html = "".join(
        f'<li style="margin-bottom:1.25rem;"><a href="/news/{r.slug}" style="font-weight:700;">'
        f'{r.title_fa if is_fa else r.title_en}</a></li>'
        for r in rows
    )
    title = "اخبار کریپتو — IBO-TS" if is_fa else "Crypto News — IBO-TS"
    html = f"""<!DOCTYPE html>
<html lang="{'fa' if is_fa else 'en'}" dir="{'rtl' if is_fa else 'ltr'}">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{'آخرین اخبار و تحلیل‌های بازار کریپتو، به‌روزرسانی مداوم توسط IBO-TS' if is_fa else 'Latest crypto market news and analysis, continuously updated by IBO-TS'}">
<link rel="canonical" href="{site}/news">
<link rel="alternate" hreflang="fa-IR" href="{_SITE_FA}/news">
<link rel="alternate" hreflang="en" href="{_SITE_EN}/news">
<link rel="stylesheet" href="/static/design-system.css">
</head>
<body>
<main style="max-width:760px;margin:0 auto;padding:2.5rem 1.5rem;">
  <h1 style="font-size:1.6rem;font-weight:900;margin-bottom:1.5rem;">{title}</h1>
  <ul style="list-style:none;padding:0;">{items_html}</ul>
</main>
</body>
</html>"""
    return HTMLResponse(content=html)
