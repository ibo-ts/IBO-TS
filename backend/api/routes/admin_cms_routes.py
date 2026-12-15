from __future__ import annotations
import logging
"""Dedicated APK-only Persian RTL Admin CMS routes with Guardrails & Gemini AI."""

import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.auth_utils import create_access_token, verify_access_token
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel

from core.gemini_cms_assistant import auto_fix_config_error, section_ai_chat

router = APIRouter(prefix="/api/v1/admin-cms", tags=["admin-cms"])
logger = logging.getLogger(__name__)


ADMIN_APP_CLIENT_HEADER = "IBO-TS-ADMIN-APK/1.0"
CMS_STATE_FILE = Path(__file__).resolve().parents[2] / "data" / "admin_cms_state.json"

CMS_SCHEMA: List[Dict[str, Any]] = [
    {
        "id": "domains",
        "title": "دامنه‌ها و ایمیل دوگانه (.com / .ir)",
        "subtitle": "مدیریت مستقل نسخه بین‌المللی (EN/LTR) و نسخه ایران (FA/RTL)",
        "dos": [
            "دامنه ibo-ts.com همیشه باید با زبان پیش‌فرض en و فرستنده @ibo-ts.com باشد.",
            "دامنه ibo-ts.ir همیشه باید با زبان پیش‌فرض fa و فرستنده @ibo-ts.ir باشد.",
        ],
        "donts": [
            "هرگز ایمیل دامنه .ir را با کلید یا فرستنده .com ارسال نکنید.",
            "هرگز ALLOWED_ORIGINS را در محیط تولید روی * قرار ندهید.",
        ],
        "fields": [
            {"key": "com_default_lang", "label": "زبان پیش‌فرض ibo-ts.com", "type": "select", "options": ["en", "fa"], "default": "en"},
            {"key": "ir_default_lang", "label": "زبان پیش‌فرض ibo-ts.ir", "type": "select", "options": ["fa", "en"], "default": "fa"},
            {"key": "com_sender_domain", "label": "دامنه ایمیل ibo-ts.com", "type": "text", "default": "ibo-ts.com"},
            {"key": "ir_sender_domain", "label": "دامنه ایمیل ibo-ts.ir", "type": "text", "default": "ibo-ts.ir"},
            {"key": "allowed_origins", "label": "دامنه‌های مجاز CORS", "type": "text", "default": "https://ibo-ts.com,https://ibo-ts.ir"},
        ],
    },
    {
        "id": "telegram",
        "title": "ربات، کانال‌ها و گروه‌های تلگرام",
        "subtitle": "تنظیمات انتشار سیگنال، کانال VIP و گزارش‌دهی ساعتی",
        "dos": [
            "شناسه کانال VIP و کانال عمومی باید با -100 شروع شوند و متفاوت باشند.",
            "چت آیدی ادمین تلگرام باید عددی و معتبر باشد.",
        ],
        "donts": [
            "شناسه کانال VIP و کانال عمومی را یکسان نگذارید (باعث تداخل انتشار می‌شود).",
        ],
        "fields": [
            {"key": "telegram_vip_channel_id", "label": "آیدی کانال VIP", "type": "text", "default": "-1001111111111"},
            {"key": "telegram_public_channel_id", "label": "آیدی کانال عمومی", "type": "text", "default": "-1002222222222"},
            {"key": "telegram_hourly_telemetry", "label": "ارسال گزارش ساعتی تلگرام", "type": "boolean", "default": True},
        ],
    },
    {
        "id": "scanner",
        "title": "موتور اسکنر و مدیریت ریسک",
        "subtitle": "حد آستانه اطمینان، اهرم مجاز و وضعیت اجرای اسکنر",
        "dos": [
            "حداقل اطمینان سیگنال (Min Confidence) باید بین 50 تا 95 درصد باشد.",
            "حداکثر اهرم مجاز برای سیگنال‌های عادی باید <= 20 باشد.",
        ],
        "donts": [
            "اهرم بالای 50x یا اطمینان زیر 40% را در حالت خودکار فعال نکنید.",
        ],
        "fields": [
            {"key": "scanner_min_confidence", "label": "حداقل اطمینان سیگنال (%)", "type": "number", "default": 72},
            {"key": "scanner_max_leverage", "label": "حداکثر اهرم مجاز", "type": "number", "default": 10},
            {"key": "scanner_auto_publish", "label": "انتشار خودکار سیگنال", "type": "boolean", "default": True},
        ],
    },
    {
        "id": "subadmins",
        "title": "ساب‌ادمین‌ها و دسترسی‌ها",
        "subtitle": "تعریف نقش‌های محدود برای همکاران بدون دسترسی به تنظیمات حیاتی",
        "dos": [
            "به ساب‌ادمین فقط دسترسی بخش‌های غیرحیاتی (پشتیبانی/تلگرام) بدهید.",
        ],
        "donts": [
            "هرگز دسترسی تغییر کلیدهای امنیتی یا حذف مالک را به ساب‌ادمین ندهید.",
        ],
        "fields": [
            {"key": "subadmin_can_edit_domains", "label": "اجازه ویرایش دامنه‌ها برای ساب‌ادمین", "type": "boolean", "default": False},
            {"key": "subadmin_can_edit_scanner", "label": "اجازه ویرایش اسکنر برای ساب‌ادمین", "type": "boolean", "default": False},
        ],
    },
]


def _default_values() -> Dict[str, Any]:
    vals: Dict[str, Any] = {}
    for sec in CMS_SCHEMA:
        for f in sec["fields"]:
            vals[f["key"]] = f["default"]
    return vals


def _load_state() -> Dict[str, Any]:
    if CMS_STATE_FILE.exists():
        try:
            return json.loads(CMS_STATE_FILE.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.debug("suppressed exception in admin_cms_routes.py: %s", exc)
            pass
    return _default_values()


def _save_state(values: Dict[str, Any]) -> None:
    CMS_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CMS_STATE_FILE.write_text(
        json.dumps(values, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _require_apk_client(
    x_admin_app_client: Optional[str] = Header(default=None, alias="X-Admin-App-Client"),
) -> None:
    provided = (x_admin_app_client or "").strip()
    if not provided or not hmac.compare_digest(provided, ADMIN_APP_CLIENT_HEADER):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="دسترسی به پنل مدیریت فقط از طریق اپلیکیشن اندروید ادمین مجاز است.",
        )


def _require_admin_jwt(
    authorization: Optional[str] = Header(default=None),
    _: None = Depends(_require_apk_client),
) -> Dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="توکن احراز هویت ادمین ارسال نشده است.")
    token = authorization.split(" ", 1)[1].strip()
    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="توکن ادمین نامعتبر یا منقضی شده است.")
    if payload.get("role") not in {"admin", "owner_admin", "sub_admin"}:
        raise HTTPException(status_code=403, detail="نقش کاربری مجوز دسترسی به CMS را ندارد.")
    return payload


def validate_cms_config(values: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Pre-save conflict & safety validation engine."""
    errors: List[Dict[str, Any]] = []

    if values.get("com_default_lang") != "en":
        errors.append({
            "field": "com_default_lang",
            "section_id": "domains",
            "reason": "دامنه بین‌المللی ibo-ts.com باید همیشه روی زبان انگلیسی (en) باشد.",
            "fix_steps": "مقدار زبان پیش‌فرض ibo-ts.com را به en تغییر دهید.",
            "recommended_value": "en",
        })
    if values.get("ir_default_lang") != "fa":
        errors.append({
            "field": "ir_default_lang",
            "section_id": "domains",
            "reason": "دامنه ایران ibo-ts.ir باید همیشه روی زبان فارسی (fa) باشد.",
            "fix_steps": "مقدار زبان پیش‌فرض ibo-ts.ir را به fa تغییر دهید.",
            "recommended_value": "fa",
        })
    if str(values.get("allowed_origins", "")).strip() == "*":
        errors.append({
            "field": "allowed_origins",
            "section_id": "domains",
            "reason": "قرار دادن * برای CORS در محیط واقعی ریسک امنیتی دارد.",
            "fix_steps": "دامنه‌های دقیق https://ibo-ts.com,https://ibo-ts.ir را وارد کنید.",
            "recommended_value": "https://ibo-ts.com,https://ibo-ts.ir",
        })

    vip_id = str(values.get("telegram_vip_channel_id", "")).strip()
    pub_id = str(values.get("telegram_public_channel_id", "")).strip()
    if vip_id and pub_id and vip_id == pub_id:
        errors.append({
            "field": "telegram_public_channel_id",
            "section_id": "telegram",
            "reason": "آیدی کانال VIP و کانال عمومی یکسان است و باعث انتشار سیگنال‌های پولی در کانال عمومی می‌شود.",
            "fix_steps": "یک آیدی کانال مجزا برای کانال عمومی وارد کنید.",
            "recommended_value": "-1002222222222",
        })

    try:
        conf = float(values.get("scanner_min_confidence", 0))
    except Exception as exc:
        logger.debug("suppressed exception in admin_cms_routes.py: %s", exc)
        conf = 0
    if conf < 50 or conf > 95:
        errors.append({
            "field": "scanner_min_confidence",
            "section_id": "scanner",
            "reason": "حداقل اطمینان سیگنال باید بین 50 تا 95 درصد باشد.",
            "fix_steps": "مقدار را روی بازه استاندارد (مثلاً 72) تنظیم کنید.",
            "recommended_value": 72,
        })

    try:
        lev = float(values.get("scanner_max_leverage", 0))
    except Exception as exc:
        logger.debug("suppressed exception in admin_cms_routes.py: %s", exc)
        lev = 0
    if lev < 1 or lev > 20:
        errors.append({
            "field": "scanner_max_leverage",
            "section_id": "scanner",
            "reason": "اهرم بالای 20x یا کمتر از 1x ریسک لیکوئید شدن کاربران را به‌شدت بالا می‌برد.",
            "fix_steps": "حداکثر اهرم را بین 1 تا 20 (پیشنهادی: 10) قرار دهید.",
            "recommended_value": 10,
        })

    if values.get("subadmin_can_edit_domains") is True:
        errors.append({
            "field": "subadmin_can_edit_domains",
            "section_id": "subadmins",
            "reason": "ساب‌ادمین نباید اجازه تغییر تنظیمات حیاتی دامنه‌ها را داشته باشد.",
            "fix_steps": "این گزینه را غیرفعال (false) نگه دارید.",
            "recommended_value": False,
        })

    return errors


class AdminLoginRequest(BaseModel):
    username: str
    password: str


class ValidateSaveRequest(BaseModel):
    values: Dict[str, Any]


class AutoFixRequest(BaseModel):
    error_item: Dict[str, Any]
    current_config: Dict[str, Any]


class SectionChatRequest(BaseModel):
    section_id: str
    current_values: Dict[str, Any]
    message: str


@router.post("/login")
async def admin_cms_login(
    body: AdminLoginRequest,
    _: None = Depends(_require_apk_client),
) -> Dict[str, Any]:
    expected_user = (os.getenv("ADMIN_CMS_USERNAME") or "").strip()
    expected_pass = os.getenv("ADMIN_CMS_PASSWORD") or ""
    if not expected_user or not expected_pass:
        raise HTTPException(status_code=503, detail="ورود ادمین CMS روی سرور پیکربندی نشده است.")

    user_ok = hmac.compare_digest(body.username.strip(), expected_user)
    pass_ok = hmac.compare_digest(body.password, expected_pass)
    if not (user_ok and pass_ok):
        raise HTTPException(status_code=401, detail="نام کاربری یا رمز عبور ادمین اشتباه است.")

    token = create_access_token(
        user_id=expected_user,
        email=os.getenv("ADMIN_EMAIL", "inbox@ibo-ts.com"),
        role="admin",
    )
    return {
        "status": "success",
        "access_token": token,
        "role": "admin",
        "cms_role": "owner_admin",
        "username": expected_user,
    }


@router.get("/schema")
async def get_cms_schema(
    admin: Dict[str, Any] = Depends(_require_admin_jwt),
) -> Dict[str, Any]:
    return {
        "status": "success",
        "admin": {"username": admin.get("sub"), "role": admin.get("role")},
        "sections": CMS_SCHEMA,
        "values": _load_state(),
    }


@router.post("/validate-and-save")
async def validate_and_save_cms(
    body: ValidateSaveRequest,
    _: Dict[str, Any] = Depends(_require_admin_jwt),
) -> Dict[str, Any]:
    errors = validate_cms_config(body.values)
    if errors:
        return {
            "status": "blocked",
            "saved": False,
            "errors": errors,
            "message": "به دلیل وجود خطا یا تداخل در پیکربندی، ذخیره و اجرا متوقف شد.",
        }
    _save_state(body.values)
    return {
        "status": "success",
        "saved": True,
        "errors": [],
        "message": "تنظیمات بدون تداخل تایید و با موفقیت ذخیره شد.",
    }


@router.post("/ai/auto-fix")
async def ai_auto_fix(
    body: AutoFixRequest,
    _: Dict[str, Any] = Depends(_require_admin_jwt),
) -> Dict[str, Any]:
    return await auto_fix_config_error(body.error_item, body.current_config)


@router.post("/ai/section-chat")
async def ai_section_chat(
    body: SectionChatRequest,
    _: Dict[str, Any] = Depends(_require_admin_jwt),
) -> Dict[str, Any]:
    section = next((s for s in CMS_SCHEMA if s["id"] == body.section_id), None)
    if not section:
        section = {
            "id": body.section_id,
            "title": body.current_values.get("section_title", body.section_id),
            "subtitle": "مدیریت و پیکربندی بخش تخصصی پنل مدیریت IBO-TS",
            "dos": ["قبل از هر تغییر در دیتابیس کاربران یا اشتراک‌ها، شناسه و وضعیت کاربر را بررسی کنید."],
            "donts": ["هرگز دسترسی مالک سیستم یا کلیدهای حیاتی را تغییر ندهید."],
            "fields": [],
        }
    return await section_ai_chat(
        section_id=section["id"],
        section_title=section["title"],
        section_schema=section,
        current_values=body.current_values,
        user_message=body.message,
    )
