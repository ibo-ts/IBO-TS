from __future__ import annotations
import logging
"""Gemini Latest Free Auto-Switcher & Scoped CMS AI Assistant."""
logger = logging.getLogger(__name__)

import json
import os
from typing import Any, Dict, List, Optional

import httpx

GEMINI_FREE_MODELS: List[str] = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
    "gemini-1.5-flash",
]


async def _call_gemini_with_switcher(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
) -> Dict[str, Any]:
    """Call Gemini REST API with automatic fallback across latest free models."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return {
            "ok": False,
            "model": None,
            "text": "کلید GEMINI_API_KEY در فایل تنظیمات سرور یافت نشد.",
        }

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": temperature},
    }

    last_error = "خطای نامشخص"
    async with httpx.AsyncClient(timeout=20.0) as client:
        for model in GEMINI_FREE_MODELS:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={api_key}"
            )
            try:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates") or []
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        text = "".join(p.get("text", "") for p in parts).strip()
                        if text:
                            return {"ok": True, "model": model, "text": text}
                last_error = f"{model}: HTTP {resp.status_code}"
            except Exception as exc:
                last_error = f"{model}: {exc}"

    return {
        "ok": False,
        "model": None,
        "text": f"همه مدل‌های رایگان Gemini با خطا مواجه شدند ({last_error}).",
    }


async def auto_fix_config_error(
    error_item: Dict[str, Any],
    current_config: Dict[str, Any],
) -> Dict[str, Any]:
    """Use Gemini Auto-Switcher to propose a safe value for a single config error."""
    system_prompt = (
        "تو دستیار مهندسی پیکربندی سیستم IBO-TS هستی. فقط برای همین یک خطای پیکربندی، "
        "بهترین مقدار امن را پیشنهاد بده. خروجی را فقط به صورت JSON معتبر با کلیدهای "
        '{"recommended_value": ..., "explanation_fa": "..."} برگردان.'
    )
    user_prompt = json.dumps(
        {"error": error_item, "current_config": current_config},
        ensure_ascii=False,
    )
    res = await _call_gemini_with_switcher(system_prompt, user_prompt, temperature=0.1)
    if not res["ok"]:
        return {
            "ok": False,
            "model": res["model"],
            "recommended_value": error_item.get("recommended_value"),
            "explanation_fa": res["text"],
        }

    raw_text = res["text"].strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`").lstrip("json").strip()
    try:
        parsed = json.loads(raw_text)
        return {
            "ok": True,
            "model": res["model"],
            "recommended_value": parsed.get(
                "recommended_value", error_item.get("recommended_value")
            ),
            "explanation_fa": parsed.get("explanation_fa", "تنظیم پیشنهادی آماده شد."),
        }
    except Exception as exc:
        logger.debug("suppressed exception in gemini_cms_assistant.py: %s", exc)
        return {
            "ok": True,
            "model": res["model"],
            "recommended_value": error_item.get("recommended_value"),
            "explanation_fa": res["text"],
        }


async def section_ai_chat(
    section_id: str,
    section_title: str,
    section_schema: Dict[str, Any],
    current_values: Dict[str, Any],
    user_message: str,
) -> Dict[str, Any]:
    """Scoped AI chat assistant restricted to a single CMS section/card/modal."""
    system_prompt = (
        f"تو دستیار هوشمند اختصاصی بخش «{section_title}» (شناسه: {section_id}) در CMS مدیریت IBO-TS هستی.\n"
        "قوانین سخت‌گیرانه:\n"
        "1. فقط درباره تنظیمات همین بخش صحبت کن و از اسکیما و مقادیر فعلی همین بخش خارج نشو.\n"
        "2. به زبان فارسی روان، دقیق و کاربردی پاسخ بده.\n"
        "3. اگر کاربر درخواست تغییر تنظیمات را داشت، مقادیر پیشنهادی دقیق و سازگار با قوانین بایدها/نبایدها را اعلام کن.\n\n"
        f"اسکیمای بخش:\n{json.dumps(section_schema, ensure_ascii=False)}\n\n"
        f"مقادیر فعلی:\n{json.dumps(current_values, ensure_ascii=False)}"
    )
    return await _call_gemini_with_switcher(system_prompt, user_message, temperature=0.3)
