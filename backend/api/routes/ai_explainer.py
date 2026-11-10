"""
AI Signal Explainer — LLM-powered signal rationale generator
==========================================================
Generates natural-language explanations for trading signals using LLM.
"""

import os
import json
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.config import settings
from core.vault.database import get_db
from core.vault.models import User, Subscription, get_utc_now
from api.routes.auth_routes import get_current_user


router = APIRouter(prefix="/api/v1/ai", tags=["AI Signal Explainer"])


class SignalExplanationRequest(BaseModel):
    symbol: str = Field(..., description="Trading symbol (e.g., BTCUSDT)")
    signal_type: str = Field(..., description="BUY or SELL")
    entry_price: float = Field(..., description="Entry price")
    tp_price: float = Field(..., description="Take profit price")
    sl_price: float = Field(..., description="Stop loss price")
    tp_pct: float = Field(..., description="Take profit percentage")
    sl_pct: float = Field(..., description="Stop loss percentage")
    confidence: float = Field(..., ge=0, le=100, description="Signal confidence 0-100")
    timeframe: str = Field(default="1h", description="Signal timeframe")
    indicators: Optional[Dict[str, Any]] = Field(default=None, description="Technical indicators used")
    market_context: Optional[str] = Field(default=None, description="Current market context")


class SignalExplanationResponse(BaseModel):
    explanation: str
    key_factors: List[str]
    risk_assessment: str
    confidence_explanation: str
    generated_at: datetime
    language: str = "fa"


class RiskDashboardResponse(BaseModel):
    portfolio_var_95: float
    portfolio_var_99: float
    max_drawdown_estimate: float
    current_drawdown: float
    sharpe_ratio: float
    sortino_ratio: float
    max_position_risk: float
    correlation_risk: float
    liquidation_risk: float
    risk_score: float
    recommendations: List[str]
    generated_at: datetime
    data_source: str = "portfolio"
    positions_evaluated: int = 0
    note: str = ""


# LLM Integration (OpenAI compatible)
class LLMClient:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.enabled = bool(self.api_key)

    async def generate_explanation(self, prompt: str, system_prompt: str) -> str:
        # 1. Explicit OpenAI key override if configured
        if self.enabled:
            try:
                import httpx
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": self.model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": prompt}
                            ],
                            "temperature": 0.7,
                            "max_tokens": 500,
                        },
                        timeout=30.0
                    )
                    response.raise_for_status()
                    data = response.json()
                    return data["choices"][0]["message"]["content"].strip()
            except Exception as e:
                print(f"[AI Explainer] OpenAI error: {e}")

        # 2. Automatic Jev / Gemini / OpenRouter Free Auto-Switcher (outside fast unit tests)
        if not os.getenv("PYTEST_CURRENT_TEST"):
            try:
                from core.ai_switcher import auto_switcher
                res = await auto_switcher.execute_completion(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    max_tokens=500,
                    timeout=15.0,
                )
                if res.get("ok") and res.get("is_live_ai") and res.get("text"):
                    return str(res["text"]).strip()
            except Exception as e:
                print(f"[AI Explainer] AutoSwitcher fallback error: {e}")

        return self._fallback_explanation()

    def _fallback_explanation(self) -> str:
        return (
            "این سیگنال بر اساس تحلیل تکنیکال و رفتار بازار تولید شده است. "
            "نقطه ورود، حد سود و حد ضرر بر اساس تحلیل ریسک/بازدهی محاسبه شده‌اند. "
            "لطفاً مدیریت سرمایه خود را رعایت کنید."
        )


llm_client = LLMClient()


def build_explanation_prompt(request: SignalExplanationRequest, user_lang: str = "fa") -> tuple[str, str]:
    """Build prompt for LLM explanation."""
    
    if user_lang == "fa":
        system_prompt = """شما یک تحلیلگر ارز دیجیتال حرفه‌ای هستید. توضیحات را به فارسی، ساده، شفاف و قابل درک برای تریدرها بنویسید. از واژه‌های تخصصی پرهیز کنید یا آن‌ها را ساده توضیح دهید."""
        
        prompt = f"""سیگنال معاملاتی:
نماد: {request.symbol}
نوع: {request.signal_type}
قیمت ورود: {request.entry_price}
حد سود (TP): {request.tp_price} (+{request.tp_pct}%)
حد ضرر (SL): {request.sl_price} (-{request.sl_pct}%)
اطمینان: {request.confidence}%
تایم‌فریم: {request.timeframe}

اندیکاتورها: {json.dumps(request.indicators, ensure_ascii=False) if request.indicators else 'نامشخص'}
بازار: {request.market_context or 'نامشخص'}

لطفاً به زبان فارسی و به صورت ساختاریافته توضیح دهید:
1. چرا این سیگنال تولید شده؟ (عوامل کلیدی)
2. ارزیابی ریسک این معامله
3. چرا اعتماد {request.confidence}% به این سیگنال داریم؟
4. توصیه برای مدیریت موقعیت"""
        
        return system_prompt, prompt
    else:
        system_prompt = "You are a professional crypto analyst. Write clear, transparent explanations for traders."
        
        prompt = f"""Signal Details:
Symbol: {request.symbol}
Type: {request.signal_type}
Entry: {request.entry_price}
TP: {request.tp_price} (+{request.tp_pct}%)
SL: {request.sl_price} (-{request.sl_pct}%)
Confidence: {request.confidence}%
Timeframe: {request.timeframe}
Indicators: {json.dumps(request.indicators) if request.indicators else 'N/A'}
Market Context: {request.market_context or 'N/A'}

Please explain in English:
1. Why this signal was generated (key factors)
2. Risk assessment
3. Why {request.confidence}% confidence
4. Position management advice"""
        
        return system_prompt, prompt


@router.post("/explain-signal", response_model=SignalExplanationResponse)
async def explain_signal(
    request: SignalExplanationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate AI-powered explanation for a trading signal.
    Requires active subscription.
    """
    # Check subscription
    result = await db.execute(
        select(Subscription).where(
            Subscription.user_id == current_user.id,
            Subscription.payment_status == "active",
            Subscription.expires_at > get_utc_now()
        ).order_by(Subscription.expires_at.desc())
    )
    subscription = result.scalars().first()

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="اشتراک فعال لازم است برای استفاده از توضیح‌دهی هوشمند"
        )
    
    # Generate explanation
    system_prompt, prompt = build_explanation_prompt(request, "fa")
    explanation = await llm_client.generate_explanation(prompt, system_prompt)
    
    # Extract key factors from indicators
    key_factors = []
    if request.indicators:
        if request.indicators.get("rsi") is not None:
            rsi = request.indicators["rsi"]
            if rsi > 70:
                key_factors.append(f"RSI در سطح اشباع خرید ({rsi:.1f})")
            elif rsi < 30:
                key_factors.append(f"RSI در سطح اشباع فروش ({rsi:.1f})")
        if request.indicators.get("macd_signal") == "bullish":
            key_factors.append("MACD سیگنال صعودی صادر کرده")
        elif request.indicators.get("macd_signal") == "bearish":
            key_factors.append("MACD سیگنال نزولی صادر کرده")
        if request.indicators.get("volume_spike"):
            key_factors.append("حجم معاملات غیرعادی بالا")
        if request.indicators.get("breakout"):
            key_factors.append("شکست سطح کلیدی")
    
    if not key_factors:
        key_factors = ["تحلیل تکنیکال ترکیبی", "بررسی رفتار قیمت", "بررسی حجم معاملات"]
    
    # Risk assessment
    risk_reward = request.tp_pct / request.sl_pct if request.sl_pct > 0 else 0
    if risk_reward >= 3:
        risk_assessment = "ریسک/بازدهی عالی (1:3 یا بالاتر)"
    elif risk_reward >= 2:
        risk_assessment = "ریسک/بازدهی خوب (1:2 تا 1:3)"
    elif risk_reward >= 1.5:
        risk_assessment = "ریسک/بازدهی قابل قبول (1:1.5 تا 1:2)"
    else:
        risk_assessment = "ریسک/بازدهی پایین - مدیریت سرمایه سخت‌گیرانه لازم"
    
    # Confidence explanation
    if request.confidence >= 80:
        confidence_explanation = "اطمینان بالا بر اساس هم‌سویی چند اندیکاتور و ساختار بازار"
    elif request.confidence >= 60:
        confidence_explanation = "اطمینان متوسط بر اساس سیگنال‌های جزئی"
    else:
        confidence_explanation = "اطمینان پایین - سیگنال آزمایشی، با احتیاط معامله کنید"
    
    return SignalExplanationResponse(
        explanation=explanation,
        key_factors=key_factors,
        risk_assessment=risk_assessment,
        confidence_explanation=confidence_explanation,
        generated_at=datetime.now(timezone.utc)
    )


@router.get("/risk-dashboard", response_model=RiskDashboardResponse)
async def get_risk_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Predictive risk dashboard computed from the user's real connected
    exchange balances and open positions. Requires an active subscription
    with the bot addon.
    """
    result = await db.execute(
        select(Subscription).where(
            Subscription.user_id == current_user.id,
            Subscription.payment_status == "active",
            Subscription.expires_at > get_utc_now(),
            Subscription.has_bot_addon == True
        ).order_by(Subscription.expires_at.desc())
    )
    subscription = result.scalars().first()

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="اشتراک فعال با افزونه ربات لازم است"
        )

    from core.central.portfolio_service import PortfolioService

    summary = await PortfolioService.get_user_portfolio_summary(db, current_user.id)
    equity = float(summary.get("total_equity_usdt") or 0.0)
    positions = summary.get("positions") or []
    unrealized = float(summary.get("unrealized_pnl_usdt") or 0.0)

    if not positions or equity <= 0:
        return RiskDashboardResponse(
            portfolio_var_95=0.0,
            portfolio_var_99=0.0,
            max_drawdown_estimate=0.0,
            current_drawdown=0.0,
            sharpe_ratio=0.0,
            sortino_ratio=0.0,
            max_position_risk=0.0,
            correlation_risk=0.0,
            liquidation_risk=0.0,
            risk_score=0.0,
            recommendations=[
                "برای محاسبه ریسک، ابتدا API صرافی را در بخش کیف پول ثبت کنید",
                "پس از اتصال، این داشبورد بر اساس موقعیت‌های واقعی به‌روزرسانی می‌شود",
            ],
            generated_at=datetime.now(timezone.utc),
            data_source="no_portfolio",
            positions_evaluated=0,
            note="No connected exchange positions were found for this account.",
        )

    notional = 0.0
    max_notional = 0.0
    liquidation_risk = 0.0
    symbols = set()

    for p in positions:
        size = abs(float(p.get("size") or 0.0))
        mark = float(p.get("mark_price") or p.get("entry_price") or 0.0)
        pos_notional = size * mark
        notional += pos_notional
        max_notional = max(max_notional, pos_notional)
        if p.get("symbol"):
            symbols.add(str(p["symbol"]))
        liq = p.get("liquidation_price")
        if liq and mark > 0:
            distance_pct = abs(mark - float(liq)) / mark * 100.0
            liquidation_risk = max(liquidation_risk, max(0.0, 100.0 - min(distance_pct, 100.0)))

    # Parametric VaR (explicit assumption: 3% daily volatility for crypto majors)
    daily_vol = 0.03
    var95 = notional * 1.645 * daily_vol
    var99 = notional * 2.326 * daily_vol

    max_position_risk = (max_notional / equity * 100.0) if equity > 0 else 0.0
    current_drawdown = max(0.0, (-unrealized / equity * 100.0)) if equity > 0 else 0.0
    concentration_risk = (1.0 - (len(symbols) / len(positions))) * 100.0 if positions else 0.0
    max_drawdown_estimate = current_drawdown

    risk_score = min(
        100.0,
        0.35 * min(max_position_risk, 100.0)
        + 0.35 * min(current_drawdown, 100.0)
        + 0.20 * concentration_risk
        + 0.10 * liquidation_risk,
    )

    recommendations = []
    if max_position_risk > 25:
        recommendations.append("سایز بزرگ‌ترین پوزیشن را کاهش دهید")
    if current_drawdown > 10:
        recommendations.append("حد ضرر موقعیت‌های زیان‌ده را بازبینی کنید")
    if concentration_risk > 50:
        recommendations.append("تنوع‌دهی در نمادها را افزایش دهید")
    if liquidation_risk > 50:
        recommendations.append("فاصله تا قیمت لیکویید شدن را افزایش دهید")
    if not recommendations:
        recommendations.append("وضعیت ریسک در محدوده قابل قبول است")

    return RiskDashboardResponse(
        portfolio_var_95=round(var95, 2),
        portfolio_var_99=round(var99, 2),
        max_drawdown_estimate=round(max_drawdown_estimate, 2),
        current_drawdown=round(current_drawdown, 2),
        sharpe_ratio=0.0,
        sortino_ratio=0.0,
        max_position_risk=round(max_position_risk, 2),
        correlation_risk=round(concentration_risk, 2),
        liquidation_risk=round(liquidation_risk, 2),
        risk_score=round(risk_score, 2),
        recommendations=recommendations,
        generated_at=datetime.now(timezone.utc),
        data_source="portfolio",
        positions_evaluated=len(positions),
        note="Parametric VaR assumes 3% daily volatility; Sharpe/Sortino need return history and are not computed.",
    )
