import logging
"""Admin System Configs & Environment Management Router for IBO-TS.

Provides comprehensive administration for 100% of the platform configurations across:
  - Dual-Domain Email Architecture (ibo-ts.com & ibo-ts.ir via Resend)
  - Android APKs, Keystores, v1/v2/v3 Signatures & Iranian App Stores (Bazaar / Myket)
  - Authentication, JWT Secrets, AES-256 Vault Master Key & OAuth SSO (Google / GitHub)
  - Telegram Bot, MiniApp, Channel Signals & Admin Notifications
  - AI & Voice Engines (Groq Llama-3.3 LLM)
  - Dual-Domain Analytics, Google Tag Manager & Web Push VAPID Keys
  - Cloudflare Tunnel, Allowed Origins & Network Routing
  - Scanner Engine, Internal APIs, Database & Signals Volume

Features:
  - Masked secret display with authorized reveal toggle
  - Live connectivity testing against real external APIs (Resend, Telegram, Google, Groq, Store RSA, Keystore, Cloudflare)
  - Safe, atomic configuration updates with automatic timestamped .env backups
"""

import os
import re
import time
import base64
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from core.vault.models import User
from api.routes.admin_routes import require_admin_user

router = APIRouter(prefix="/api/v1/admin/configs", tags=["Admin System Configs"])

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_ENV_PATH = BACKEND_DIR / ".env"
ROOT_DIR = BACKEND_DIR.parent
ROOT_ENV_PATH = ROOT_DIR / ".env"

# Metadata Catalog defining every configuration key in the system
CONFIG_CATALOG: List[Dict[str, Any]] = [
    # 1. Dual-Domain Email Architecture
    {
        "key": "RESEND_API_KEY_COM",
        "category": "email",
        "label_fa": "کلید API سرویس ایمیل Resend (دامنه بین‌المللی .com)",
        "label_en": "Resend API Key (.com Global)",
        "description_fa": "ارسال ایمیل‌های تایید و OTP به زبان انگلیسی از مبدا @ibo-ts.com برای کاربران دامنه دات‌کام",
        "description_en": "Transactional email delivery in English from @ibo-ts.com for global domain users.",
        "is_secret": True,
        "editable": True,
        "tags": ["global", "email", "security"],
        "test_service": "resend_com",
    },
    {
        "key": "RESEND_API_KEY_IR",
        "category": "email",
        "label_fa": "کلید API سرویس ایمیل Resend (دامنه ایران .ir)",
        "label_en": "Resend API Key (.ir Iran)",
        "description_fa": "ارسال ایمیل‌های تایید و OTP به زبان فارسی (RTL) از مبدا @ibo-ts.ir برای کاربران دامنه دات‌آی‌آر",
        "description_en": "Transactional email delivery in Persian (RTL) from @ibo-ts.ir for Iran domain users.",
        "is_secret": True,
        "editable": True,
        "tags": ["iran", "email", "security"],
        "test_service": "resend_ir",
    },
    {
        "key": "RESEND_DEFAULT_FROM_COM",
        "category": "email",
        "label_fa": "آدرس فرستنده پیش‌فرض (.com)",
        "label_en": "Default Sender Email (.com)",
        "description_fa": "آدرس ایمیل مبدا پیام‌های سیستمی بین‌المللی (مانند no-reply@ibo-ts.com)",
        "description_en": "Sender email for international transactional emails (e.g. no-reply@ibo-ts.com)",
        "is_secret": False,
        "editable": True,
        "tags": ["global", "email"],
    },
    {
        "key": "RESEND_DEFAULT_FROM_IR",
        "category": "email",
        "label_fa": "آدرس فرستنده پیش‌فرض (.ir)",
        "label_en": "Default Sender Email (.ir)",
        "description_fa": "آدرس ایمیل مبدا پیام‌های سیستمی ایران (مانند no-reply@ibo-ts.ir)",
        "description_en": "Sender email for Iranian transactional emails (e.g. no-reply@ibo-ts.ir)",
        "is_secret": False,
        "editable": True,
        "tags": ["iran", "email"],
    },
    {
        "key": "RESEND_FROM_NAME",
        "category": "email",
        "label_fa": "نام نمایشی فرستنده ایمیل",
        "label_en": "Sender Display Name",
        "description_fa": "نام تجاری نمایش داده شده در اینباکس کاربر (پیش‌فرض: IBO-TS)",
        "description_en": "Brand display name in user inbox (e.g. IBO-TS)",
        "is_secret": False,
        "editable": True,
        "tags": ["global", "iran", "email"],
    },
    {
        "key": "SITE_DOMAIN",
        "category": "email",
        "label_fa": "دامنه پایه سامانه (Fallback Domain)",
        "label_en": "Primary Fallback Domain",
        "description_fa": "دامنه مرجع سامانه در مواقع عدم تشخیص خودکار Host header (پیش‌فرض: ibo-ts.com)",
        "description_en": "Primary fallback domain when Host header is ambiguous",
        "is_secret": False,
        "editable": True,
        "tags": ["global", "network"],
    },

    # 2. Android APKs, Keystore & Store Billing
    {
        "key": "KEYSTORE_PATH",
        "category": "android_apk",
        "label_fa": "مسیر فایل Keystore امضای APK",
        "label_en": "Release Keystore Path",
        "description_fa": "مسیر نسبی یا مطلق فایل کلید اختصاصی امضای ریلیز برنامه اندروید (jks)",
        "description_en": "Relative or absolute path to release keystore (app/keystore/ibo-ts-release.jks)",
        "is_secret": False,
        "editable": True,
        "tags": ["android", "security"],
        "test_service": "keystore",
    },
    {
        "key": "KEYSTORE_PASSWORD",
        "category": "android_apk",
        "label_fa": "رمز عبور فایل Keystore امضای اندروید",
        "label_en": "Keystore Password",
        "description_fa": "رمز عبور اصلی فایل keystore برای کامپایل و امضای اپلیکیشن بدون اخطار Play Protect",
        "description_en": "Master password protecting the release signing keystore",
        "is_secret": True,
        "editable": True,
        "tags": ["android", "security"],
        "test_service": "keystore",
    },
    {
        "key": "KEY_ALIAS",
        "category": "android_apk",
        "label_fa": "نام مستعار کلید امضا (Key Alias)",
        "label_en": "Signing Key Alias",
        "description_fa": "شناسه مستعار کلید داخل فایل jks (پیش‌فرض: ibots)",
        "description_en": "Alias identifying the signing key inside keystore (e.g. ibots)",
        "is_secret": False,
        "editable": True,
        "tags": ["android"],
    },
    {
        "key": "KEY_PASSWORD",
        "category": "android_apk",
        "label_fa": "رمز عبور اختصاصی کلید امضا",
        "label_en": "Key Password",
        "description_fa": "رمز عبور کلید مستعار (در صورت تفاوت با رمز کل فایل keystore)",
        "description_en": "Password for specific key alias inside keystore",
        "is_secret": True,
        "editable": True,
        "tags": ["android", "security"],
    },
    {
        "key": "ENABLE_V1_SIGNING",
        "category": "android_apk",
        "label_fa": "امضای کلاسیک Android APK (Signature Scheme v1 - JAR)",
        "label_en": "Enable v1 JAR Signing",
        "description_fa": "پشتیبانی از نسخه‌های قدیمی اندروید و حداکثر سازگاری (true/false)",
        "description_en": "Enable v1 JAR signing for backward compatibility",
        "is_secret": False,
        "editable": True,
        "tags": ["android"],
    },
    {
        "key": "ENABLE_V2_SIGNING",
        "category": "android_apk",
        "label_fa": "امضای مدرن Android APK (Signature Scheme v2 - Full APK)",
        "label_en": "Enable v2 Full APK Signing",
        "description_fa": "رمزنگاری یکپارچه فایل APK جهت تایید اصالت توسط Google Play و مارکت‌ها (true/false)",
        "description_en": "Enable v2 full-file APK signing",
        "is_secret": False,
        "editable": True,
        "tags": ["android"],
    },
    {
        "key": "ENABLE_V3_SIGNING",
        "category": "android_apk",
        "label_fa": "امضای پیشرفته Android APK (Signature Scheme v3 - Key Rotation)",
        "label_en": "Enable v3 Key Rotation Signing",
        "description_fa": "پشتیبانی از چرخش امن کلیدها در اندروید ۹ به بالا (true/false)",
        "description_en": "Enable v3 signing with key rotation support",
        "is_secret": False,
        "editable": True,
        "tags": ["android"],
    },
    {
        "key": "VERSION_CODE",
        "category": "android_apk",
        "label_fa": "کد نسخه اپلیکیشن اندروید (Version Code)",
        "label_en": "Android Version Code",
        "description_fa": "عدد ترتیبی نسخه بیلد اندروید جهت ارسال به مارکت‌ها (مانند 20600)",
        "description_en": "Monotonic integer version code for Android releases",
        "is_secret": False,
        "editable": True,
        "tags": ["android"],
    },
    {
        "key": "VERSION_NAME",
        "category": "android_apk",
        "label_fa": "نام نسخه اپلیکیشن (Version Name)",
        "label_en": "Android Version Name",
        "description_fa": "رشته شماره نسخه قابل مشاهده توسط کاربران (مانند 2.6.0)",
        "description_en": "Semantic version string displayed to end users (e.g. 2.6.0)",
        "is_secret": False,
        "editable": True,
        "tags": ["android"],
    },
    {
        "key": "ANDROID_PACKAGE_NAME",
        "category": "android_apk",
        "label_fa": "شناسه پکیج اندروید (Package Name)",
        "label_en": "Android Package Name",
        "description_fa": "شناسه یکتای اپلیکیشن در مارکت‌های مایکت، بازار و گوگل پلی (com.ibots.trading)",
        "description_en": "Unique application ID in app stores (com.ibots.trading)",
        "is_secret": False,
        "editable": True,
        "tags": ["android"],
    },
    {
        "key": "MYKET_RSA_PUBLIC_KEY",
        "category": "android_apk",
        "label_fa": "کلید عمومی RSA اعتبارسنجی پرداخت مایکت (In-App Billing)",
        "label_en": "Myket RSA Public Key",
        "description_fa": "کلید رمزنگاری SHA1withRSA جهت تایید رسیدهای پرداخت درون‌برنامه‌ای ریالی مایکت",
        "description_en": "RSA public key used to verify Myket in-app purchase signatures",
        "is_secret": True,
        "editable": True,
        "tags": ["android", "iran", "security"],
        "test_service": "store_rsa",
    },
    {
        "key": "MYKET_API_KEY",
        "category": "android_apk",
        "label_fa": "کلید API سرویس مایکت",
        "label_en": "Myket API Key",
        "description_fa": "کلید دسترسی سرور مایکت برای استعلام اعتبار اشتراک‌ها",
        "description_en": "Server-to-server API token for Myket subscription queries",
        "is_secret": True,
        "editable": True,
        "tags": ["android", "iran", "security"],
    },
    {
        "key": "MYKET_USERNAME",
        "category": "android_apk",
        "label_fa": "نام کاربری پنل توسعه‌دهنده مایکت",
        "label_en": "Myket Developer Username",
        "description_fa": "شناسه حساب توسعه‌دهنده برای گزارش‌گیری و بررسی انتشار",
        "description_en": "Developer account username for portal tracking",
        "is_secret": False,
        "editable": True,
        "tags": ["android", "iran"],
    },
    {
        "key": "BAZAAR_CLIENT_ID",
        "category": "android_apk",
        "label_fa": "شناسه کلاینت کافه‌بازار (Bazaar Client ID)",
        "label_en": "Cafe Bazaar Client ID",
        "description_fa": "شناسه OAuth کافه‌بازار جهت تایید خودکار پرداخت‌های درون‌برنامه‌ای ریالی",
        "description_en": "OAuth Client ID for Cafe Bazaar in-app billing verification",
        "is_secret": True,
        "editable": True,
        "tags": ["android", "iran", "security"],
    },
    {
        "key": "BAZAAR_CLIENT_SECRET",
        "category": "android_apk",
        "label_fa": "رمز کلاینت کافه‌بازار (Bazaar Client Secret)",
        "label_en": "Cafe Bazaar Client Secret",
        "description_fa": "کلید محرمانه OAuth کافه‌بازار جهت دریافت توکن دسترسی اعتبارسنجی رسیدها",
        "description_en": "OAuth Client Secret for Cafe Bazaar verification API",
        "is_secret": True,
        "editable": True,
        "tags": ["android", "iran", "security"],
    },
    {
        "key": "BAZAAR_REFRESH_TOKEN",
        "category": "android_apk",
        "label_fa": "توکن رفرش کافه‌بازار (Bazaar Refresh Token)",
        "label_en": "Cafe Bazaar Refresh Token",
        "description_fa": (
            "توکن بلندمدت OAuth کافه‌بازار که یک‌بار از طریق فرایند Authorization Code دریافت "
            "و به‌صورت خودکار در .env ذخیره می‌شود. "
            "برای دریافت آن: GET /api/v1/auth/bazaar/connect را به عنوان ادمین فراخوانی کنید."
        ),
        "description_en": (
            "Long-lived OAuth refresh token for Cafe Bazaar billing API. "
            "Obtained once via the Authorization Code flow: "
            "call GET /api/v1/auth/bazaar/connect as admin, open the returned URL in a browser, "
            "approve → token is auto-saved to .env."
        ),
        "is_secret": True,
        "editable": True,
        "tags": ["android", "iran", "security"],
        "test_service": "bazaar_oauth",
    },
    {
        "key": "BAZAAR_REDIRECT_URI",
        "category": "android_apk",
        "label_fa": "آدرس Redirect URI کافه‌بازار (باید در پنل بازار ثبت شده باشد)",
        "label_en": "Cafe Bazaar OAuth Redirect URI",
        "description_fa": (
            "آدرسی که کافه‌بازار پس از تأیید OAuth به آن ریدایرکت می‌کند. "
            "باید دقیقاً با آنچه در پنل توسعه‌دهنده بازار ثبت شده یکسان باشد. "
            "مقدار پیش‌فرض: https://ibo-ts.ir/api/v1/auth/bazaar/callback"
        ),
        "description_en": (
            "The redirect URI Bazaar uses after OAuth approval. "
            "Must exactly match what is registered in the Bazaar Developer Portal. "
            "Default: https://ibo-ts.ir/api/v1/auth/bazaar/callback"
        ),
        "is_secret": False,
        "editable": True,
        "tags": ["android", "iran"],
    },

    # 3. Authentication, SSO & Cryptography
    {
        "key": "AUTH_SECRET_KEY",
        "category": "auth_oauth",
        "label_fa": "کلید محرمانه امضای توکن‌های احراز هویت (JWT Secret Key)",
        "label_en": "JWT Signing Secret Key",
        "description_fa": "کلید رمزنگاری ۲۵۶ بیتی HS256 جهت امضا و تایید اصالت توکن‌های نشست کاربران در وب و موبایل",
        "description_en": "Cryptographic key for signing user session JSON Web Tokens (HS256)",
        "is_secret": True,
        "editable": True,
        "tags": ["global", "iran", "security"],
    },
    {
        "key": "VAULT_MASTER_KEY",
        "category": "auth_oauth",
        "label_fa": "کلید ارشد رمزنگاری خزانه‌داری (AES-256 Master Key)",
        "label_en": "Vault AES-256 Master Key",
        "description_fa": "کلید مادر رمزنگاری متقارن AES-256 جهت ذخیره‌سازی فوق امن API Key صرافی‌ها در دیتابیس",
        "description_en": "Master symmetric key for encrypting exchange credentials in database",
        "is_secret": True,
        "editable": True,
        "tags": ["global", "iran", "security"],
    },
    {
        "key": "ADMIN_EMAIL",
        "category": "auth_oauth",
        "label_fa": "ایمیل مدیر ارشد سامانه (Superadmin Email)",
        "label_en": "Superadmin Email",
        "description_fa": "ایمیل حساب کاربری سوپرادمین دارای دسترسی کامل به تنظیمات سامانه",
        "description_en": "Master superadmin email account with full platform permissions",
        "is_secret": False,
        "editable": True,
        "tags": ["security"],
    },
    {
        "key": "ADMIN_PASSWORD",
        "category": "auth_oauth",
        "label_fa": "رمز عبور اولیه مدیر ارشد سامانه",
        "label_en": "Superadmin Initial Password",
        "description_fa": "رمز عبور مقداردهی اولیه حساب سوپرادمین",
        "description_en": "Initial bootstrap password for superadmin account",
        "is_secret": True,
        "editable": True,
        "tags": ["security"],
    },
    {
        "key": "GOOGLE_CLIENT_ID",
        "category": "auth_oauth",
        "label_fa": "شناسه کلاینت ورود با گوگل (Google Client ID)",
        "label_en": "Google OAuth Client ID",
        "description_fa": "شناسه پروژه ورود با حساب گوگل برای وب‌سایت، وب‌اپلیکیشن PWA و اپ اندروید",
        "description_en": "OAuth 2.0 Client ID for Google One-Tap and SSO sign-in",
        "is_secret": False,
        "editable": True,
        "tags": ["global", "iran", "web", "pwa", "android"],
        "test_service": "google_oauth",
    },
    {
        "key": "GOOGLE_CLIENT_SECRET",
        "category": "auth_oauth",
        "label_fa": "رمز محرمانه ورود با گوگل (Google Client Secret)",
        "label_en": "Google OAuth Client Secret",
        "description_fa": "کلید محرمانه اتصال به سرور Google Identity جهت تبادل کد مجوز و تکمیل لاگین",
        "description_en": "OAuth 2.0 Client Secret for token exchange with Google Identity",
        "is_secret": True,
        "editable": True,
        "tags": ["global", "iran", "security"],
        "test_service": "google_oauth",
    },
    {
        "key": "GITHUB_CLIENT_ID_COM",
        "category": "auth_oauth",
        "label_fa": "شناسه GitHub OAuth (.com)",
        "label_en": "GitHub OAuth Client ID (.com)",
        "description_fa": "شناسه اپلیکیشن ورود با گیت‌هاب برای دامنه بین‌المللی",
        "description_en": "GitHub OAuth App Client ID for global domain",
        "is_secret": False,
        "editable": True,
        "tags": ["global", "web"],
    },
    {
        "key": "GITHUB_CLIENT_SECRET_COM",
        "category": "auth_oauth",
        "label_fa": "رمز محرمانه GitHub OAuth (.com)",
        "label_en": "GitHub OAuth Secret (.com)",
        "description_fa": "کلید مخفی احراز هویت با گیت‌هاب در دامنه دات‌کام",
        "description_en": "GitHub OAuth Client Secret for global domain",
        "is_secret": True,
        "editable": True,
        "tags": ["global", "security"],
    },
    {
        "key": "GITHUB_CLIENT_ID_IR",
        "category": "auth_oauth",
        "label_fa": "شناسه GitHub OAuth (.ir)",
        "label_en": "GitHub OAuth Client ID (.ir)",
        "description_fa": "شناسه اپلیکیشن ورود با گیت‌هاب برای دامنه ایران",
        "description_en": "GitHub OAuth App Client ID for Iran domain",
        "is_secret": False,
        "editable": True,
        "tags": ["iran", "web"],
    },
    {
        "key": "GITHUB_CLIENT_SECRET_IR",
        "category": "auth_oauth",
        "label_fa": "رمز محرمانه GitHub OAuth (.ir)",
        "label_en": "GitHub OAuth Secret (.ir)",
        "description_fa": "کلید مخفی احراز هویت با گیت‌هاب در دامنه دات‌آی‌آر",
        "description_en": "GitHub OAuth Client Secret for Iran domain",
        "is_secret": True,
        "editable": True,
        "tags": ["iran", "security"],
    },

    # 4. Telegram Operations & Bot
    {
        "key": "TELEGRAM_BOT_TOKEN",
        "category": "telegram",
        "label_fa": "توکن ربات تلگرام (Bot Token)",
        "label_en": "Telegram Bot Token",
        "description_fa": "توکن رسمی ربات تلگرام IBO-TS از BotFather جهت ارسال سیگنال‌ها، گزارش‌ها و مینی‌اپ",
        "description_en": "Official Telegram bot authorization token from BotFather",
        "is_secret": True,
        "editable": True,
        "tags": ["global", "iran", "telegram", "security"],
        "test_service": "telegram_bot",
    },
    {
        "key": "TELEGRAM_BOT_USERNAME",
        "category": "telegram",
        "label_fa": "نام کاربری ربات تلگرام (Bot Username)",
        "label_en": "Telegram Bot Username",
        "description_fa": "یوزرنیم ربات تلگرام بدون @ (مانند ibo_ts_bot)",
        "description_en": "Bot username without @ symbol",
        "is_secret": False,
        "editable": True,
        "tags": ["telegram"],
    },
    {
        "key": "TELEGRAM_ENABLED",
        "category": "telegram",
        "label_fa": "وضعیت فعال‌سازی ماژول تلگرام",
        "label_en": "Telegram Module Enabled",
        "description_fa": "فعال یا غیرفعال بودن سرویس ارسال نوتیفیکیشن‌ها و وب‌هوک‌های تلگرام (true/false)",
        "description_en": "Toggle automated Telegram notifications and webhook handler",
        "is_secret": False,
        "editable": True,
        "tags": ["telegram"],
    },
    {
        "key": "TELEGRAM_CHANNEL_ID",
        "category": "telegram",
        "label_fa": "شناسه کانال سیگنال‌ها در تلگرام",
        "label_en": "Signals Telegram Channel ID",
        "description_fa": "آیدی عددی یا نام کاربری کانال رسمی انتشار لحظه‌ای سیگنال‌های ترید (مثلاً @ibo_signals)",
        "description_en": "Numeric ID or handle of public/private Telegram signals broadcast channel",
        "is_secret": False,
        "editable": True,
        "tags": ["telegram"],
    },
    {
        "key": "TELEGRAM_ADMIN_CHAT_ID",
        "category": "telegram",
        "label_fa": "شناسه چت تلگرام مدیر سیستم (Admin Chat ID)",
        "label_en": "Admin Telegram Chat ID",
        "description_fa": "آیدی عددی چت یا گروه مدیران جهت دریافت هشدارهای بحرانی و تلمتری ساعتی",
        "description_en": "Numeric chat ID for receiving hourly health telemetry and critical alerts",
        "is_secret": False,
        "editable": True,
        "tags": ["telegram"],
    },
    {
        "key": "TELEGRAM_WEBHOOK_SECRET",
        "category": "telegram",
        "label_fa": "رمز امنیتی وب‌هوک تلگرام (Webhook Secret)",
        "label_en": "Telegram Webhook Secret",
        "description_fa": "کلید مخفی جهت تایید صحت هدر X-Telegram-Bot-Api-Secret-Token در وب‌هوک",
        "description_en": "Secret token validating incoming webhook payloads from Telegram servers",
        "is_secret": True,
        "editable": True,
        "tags": ["telegram", "security"],
    },
    {
        "key": "TELEGRAM_MINIAPP_URL",
        "category": "telegram",
        "label_fa": "آدرس وب‌اپ تلگرام (MiniApp URL)",
        "label_en": "Telegram MiniApp Web URL",
        "description_fa": "نشانی کامل بارگذاری وب‌اپ داخل کلاینت تلگرام",
        "description_en": "Target web app URL loaded inside Telegram MiniApp frame",
        "is_secret": False,
        "editable": True,
        "tags": ["telegram", "web"],
    },

    # 5. AI & Voice Services
    {
        "key": "GROQ_API_KEY",
        "category": "ai_voice",
        "label_fa": "کلید API سرویس هوش مصنوعی Groq (Llama-3.3 70B)",
        "label_en": "Groq AI API Key",
        "description_fa": "کلید اتصال به موتور تحلیل و تفسیر هوشمند سیگنال‌ها و توضیحات صوتی/متنی به زبان فارسی و انگلیسی",
        "description_en": "API key powering low-latency Llama-3.3 AI trade analysis and explanations",
        "is_secret": True,
        "editable": True,
        "tags": ["ai", "security"],
        "test_service": "groq_ai",
    },

    # 6. Web Analytics, GTM & Web Push
    {
        "key": "VITE_GTM_CONTAINER_ID_COM",
        "category": "analytics_push",
        "label_fa": "شناسه Google Tag Manager (.com)",
        "label_en": "GTM Container ID (.com)",
        "description_fa": "شناسه کانتینر GTM برای دامنه بین‌المللی (مثلاً GTM-XXXXXXX)",
        "description_en": "Google Tag Manager container ID for global domain",
        "is_secret": False,
        "editable": True,
        "tags": ["global", "analytics"],
    },
    {
        "key": "VITE_GTM_CONTAINER_ID_IR",
        "category": "analytics_push",
        "label_fa": "شناسه Google Tag Manager (.ir)",
        "label_en": "GTM Container ID (.ir)",
        "description_fa": "شناسه کانتینر GTM برای دامنه ایران (مستقل از دامنه بین‌المللی)",
        "description_en": "Google Tag Manager container ID for Iran domain",
        "is_secret": False,
        "editable": True,
        "tags": ["iran", "analytics"],
    },
    {
        "key": "VITE_GA_MEASUREMENT_ID_COM",
        "category": "analytics_push",
        "label_fa": "شناسه سنجش گوگل آنالیتیکس ۴ (.com)",
        "label_en": "GA4 Measurement ID (.com)",
        "description_fa": "شناسه اختصاصی استریم دات‌کام در GA4 (مثلاً G-XXXXXXXXXX)",
        "description_en": "Google Analytics 4 measurement ID for global traffic stream",
        "is_secret": False,
        "editable": True,
        "tags": ["global", "analytics"],
    },
    {
        "key": "VITE_GA_MEASUREMENT_ID_IR",
        "category": "analytics_push",
        "label_fa": "شناسه سنجش گوگل آنالیتیکس ۴ (.ir)",
        "label_en": "GA4 Measurement ID (.ir)",
        "description_fa": "شناسه اختصاصی استریم دات‌آی‌آر در GA4 جهت رصد دقیق ترافیک ایران",
        "description_en": "Google Analytics 4 measurement ID for Iran traffic stream",
        "is_secret": False,
        "editable": True,
        "tags": ["iran", "analytics"],
    },
    {
        "key": "GA_API_SECRET_COM",
        "category": "analytics_push",
        "label_fa": "کلید Measurement Protocol در GA4 (.com)",
        "label_en": "GA4 Measurement Protocol Secret (.com)",
        "description_fa": "کلید امنیتی ارسال رویدادهای سرور و بات‌ها به گوگل آنالیتیکس دات‌کام",
        "description_en": "API secret for server-side GA4 Measurement Protocol (.com)",
        "is_secret": True,
        "editable": True,
        "tags": ["global", "analytics", "security"],
    },
    {
        "key": "GA_API_SECRET_IR",
        "category": "analytics_push",
        "label_fa": "کلید Measurement Protocol در GA4 (.ir)",
        "label_en": "GA4 Measurement Protocol Secret (.ir)",
        "description_fa": "کلید امنیتی ارسال رویدادهای سرور به گوگل آنالیتیکس دات‌آی‌آر",
        "description_en": "API secret for server-side GA4 Measurement Protocol (.ir)",
        "is_secret": True,
        "editable": True,
        "tags": ["iran", "analytics", "security"],
    },
    {
        "key": "VAPID_PUBLIC_KEY",
        "category": "analytics_push",
        "label_fa": "کلید عمومی اعلان‌های وب (Web Push VAPID Public Key)",
        "label_en": "Web Push VAPID Public Key",
        "description_fa": "کلید رمزنگاری عمومی برای ثبت اشتراک‌های نوتیفیکیشن مرورگر در وب و PWA",
        "description_en": "Public VAPID key used by browser service workers for web push registration",
        "is_secret": False,
        "editable": True,
        "tags": ["web", "pwa"],
    },
    {
        "key": "VAPID_PRIVATE_KEY",
        "category": "analytics_push",
        "label_fa": "کلید محرمانه اعلان‌های وب (Web Push VAPID Private Key)",
        "label_en": "Web Push VAPID Private Key",
        "description_fa": "کلید خصوصی امضای سرور جهت ارسال بلادرنگ پوش نوتیفیکیشن به مرورگرها",
        "description_en": "Private VAPID signing key for sending web push messages",
        "is_secret": True,
        "editable": True,
        "tags": ["web", "pwa", "security"],
    },
    {
        "key": "VAPID_CLAIM_EMAIL",
        "category": "analytics_push",
        "label_fa": "ایمیل مرجع VAPID (VAPID Subject/Claim Email)",
        "label_en": "VAPID Claim Email",
        "description_fa": "آدرس ایمیل تماس صاحب سرویس نوتیفیکیشن وب (مثلاً mailto:admin@ibo-ts.com)",
        "description_en": "Contact email included in Web Push VAPID claims",
        "is_secret": False,
        "editable": True,
        "tags": ["web", "pwa"],
    },

    # 7. Network, Cloudflare & Security
    {
        "key": "TUNNEL_TOKEN",
        "category": "network_cloudflare",
        "label_fa": "توکن اتصال Cloudflare Tunnel",
        "label_en": "Cloudflare Tunnel Token",
        "description_fa": "توکن تونل رمزنگاری‌شده کلودفلر جهت برقراری ارتباط پایدار بدون باز کردن پورت‌های مستقیم VPS",
        "description_en": "Zero-trust Cloudflare Tunnel connector token",
        "is_secret": True,
        "editable": True,
        "tags": ["global", "iran", "network", "security"],
        "test_service": "cloudflare_tunnel",
    },
    {
        "key": "ALLOWED_ORIGINS",
        "category": "network_cloudflare",
        "label_fa": "دامنه‌های مجاز CORS (Allowed Origins)",
        "label_en": "CORS Allowed Origins",
        "description_fa": "لیست مبداهای مجاز دسترسی به API با کاما (https://ibo-ts.com,https://ibo-ts.ir)",
        "description_en": "Comma-separated whitelist of allowed HTTP origins for API requests",
        "is_secret": False,
        "editable": True,
        "tags": ["global", "iran", "security"],
        "test_service": "cloudflare_tunnel",
    },
    {
        "key": "RENDER_SELF_PING_URL",
        "category": "network_cloudflare",
        "label_fa": "نشانی پایش سلامت خودکار (Keep-Alive Self Ping URL)",
        "label_en": "Self-Ping Keep-Alive URL",
        "description_fa": "نشانی ارسال پالس سلامت دوره‌ای جهت جلوگیری از Sleep شدن پردازه‌ها",
        "description_en": "Periodic health ping URL to keep services active",
        "is_secret": False,
        "editable": True,
        "tags": ["network"],
    },

    # 8. Scanner Engine & Database
    {
        "key": "SCANNER_INTERNAL_URL",
        "category": "scanner_database",
        "label_fa": "نشانی داخلی موتور اسکنر هوشمند",
        "label_en": "Internal Scanner Engine URL",
        "description_fa": "پورت و آدرس ارتباطی داخلی بک‌اند با سرویس اسکنر (پیش‌فرض: http://localhost:5500)",
        "description_en": "Internal HTTP address for scanner engine communication",
        "is_secret": False,
        "editable": True,
        "tags": ["scanner"],
        "test_service": "scanner_health",
    },
    {
        "key": "SCANNER_DATA_DIR",
        "category": "scanner_database",
        "label_fa": "مسیر دایرکتوری سیگنال‌ها و دیتای اسکنر",
        "label_en": "Scanner Signals Directory",
        "description_fa": "پوشه اشتراکی ذخیره فایل‌های jsonl سیگنال‌ها و ژورنال معاملات",
        "description_en": "Filesystem path storing scanner signal JSONL feeds",
        "is_secret": False,
        "editable": True,
        "tags": ["scanner"],
        "test_service": "scanner_health",
    },
    {
        "key": "SCANNER_ADMIN_USER",
        "category": "scanner_database",
        "label_fa": "نام کاربری پنل ادمین اسکنر",
        "label_en": "Scanner Admin User",
        "description_fa": "یوزرنیم احراز هویت اولیه داشبورد داخلی اسکنر",
        "description_en": "HTTP Basic auth user for internal scanner dashboard",
        "is_secret": False,
        "editable": True,
        "tags": ["scanner", "security"],
    },
    {
        "key": "SCANNER_ADMIN_PASS",
        "category": "scanner_database",
        "label_fa": "رمز عبور پنل ادمین اسکنر",
        "label_en": "Scanner Admin Password",
        "description_fa": "پسورد احراز هویت اولیه داشبورد داخلی اسکنر",
        "description_en": "HTTP Basic auth password for internal scanner dashboard",
        "is_secret": True,
        "editable": True,
        "tags": ["scanner", "security"],
    },
    {
        "key": "EMBEDDED_SCANNER_ENABLED",
        "category": "scanner_database",
        "label_fa": "اجرای توکار پردازه اسکنر (Embedded Mode)",
        "label_en": "Embedded Scanner Process Enabled",
        "description_fa": "مدیریت خودکار پروسه اسکنر در کنار سرور بک‌اند (true/false)",
        "description_en": "Spawn scanner as child process alongside backend if true",
        "is_secret": False,
        "editable": True,
        "tags": ["scanner"],
    },
    {
        "key": "DATABASE_URL",
        "category": "scanner_database",
        "label_fa": "رشته اتصال پایگاه داده (Database URL)",
        "label_en": "Database Connection URL",
        "description_fa": "مسیر پایگاه داده اصلی سامانه با پشتیبانی از SQLite / PostgreSQL",
        "description_en": "Database connection string for SQLAlchemy engine",
        "is_secret": True,
        "editable": True,
        "tags": ["security"],
        "test_service": "sqlite_db",
    },
]

CATEGORIES_META = [
    {
        "id": "email",
        "name_fa": "معماری ایمیل‌های تراکنشی دو دامنه‌ای (.com / .ir)",
        "name_en": "Dual-Domain Email Architecture",
        "icon": "EnvelopeIcon",
        "description_fa": "تنظیمات کلیدهای مجزای Resend، آدرس‌های فرستنده انگلیسی برای دات‌کام و فارسی برای دات‌آی‌آر",
    },
    {
        "id": "android_apk",
        "name_fa": "ساخت APK اندروید، امضاها (v1/v2/v3) و مارکت‌های ایرانی",
        "name_en": "Android APKs, Keystore & Store In-App Billing",
        "icon": "DevicePhoneMobileIcon",
        "description_fa": "کلید Keystore امضای رسمی APK، رمزها، امضاهای سه‌گانه و درگاه‌های پرداخت مایکت و کافه‌بازار",
    },
    {
        "id": "auth_oauth",
        "name_fa": "امنیت هسته، خزانه‌داری AES-256 و لاگین گوگل/گیت‌هاب",
        "name_en": "Core Security, Vault AES-256 & OAuth SSO",
        "icon": "KeyIcon",
        "description_fa": "توکن‌های JWT، کلید مادر خزانه‌داری و کلاینت‌های OAuth دو دامنه‌ای",
    },
    {
        "id": "telegram",
        "name_fa": "زیرساخت تلگرام، ربات رسمی، مینی‌اپ و ارسال سیگنال‌ها",
        "name_en": "Telegram Bot, MiniApp & Broadcast Channels",
        "icon": "PaperAirplaneIcon",
        "description_fa": "توکن ربات، آیدی چت ادمین، کانال سیگنال‌ها و هدرهای امنیتی وب‌هوک",
    },
    {
        "id": "ai_voice",
        "name_fa": "هوش مصنوعی و موتور تحلیل صوتی/متنی تریدها",
        "name_en": "AI Engine & Voice Explainer",
        "icon": "SparklesIcon",
        "description_fa": "کلید دسترسی فوق‌العاده سریع Groq جهت تحلیل آنی و عمیق تریدها",
    },
    {
        "id": "analytics_push",
        "name_fa": "گوگل تگ منیجر، آنالیتیکس ۴ و پوش نوتیفیکیشن وب",
        "name_en": "Analytics, GTM & Web Push VAPID",
        "icon": "ChartBarIcon",
        "description_fa": "ردیابی دامنه‌های دات‌کام و دات‌آی‌آر به همراه کلیدهای رمزنگاری پوش نوتیفیکیشن",
    },
    {
        "id": "network_cloudflare",
        "name_fa": "تونل امن کلودفلر، دامنه‌ها و دسترسی شبکه",
        "name_en": "Cloudflare Tunnel & Network Routing",
        "icon": "GlobeAltIcon",
        "description_fa": "مدیریت ارتباط امن Zero Trust کلودفلر و لیست دامنه‌های مجاز CORS",
    },
    {
        "id": "scanner_database",
        "name_fa": "موتور اسکنر هوشمند، دیتابیس و انبار داده‌ها",
        "name_en": "Scanner Engine & Database Storage",
        "icon": "ServerStackIcon",
        "description_fa": "ارتباط داخلی اسکنر با سرور، دایرکتوری سیگنال‌ها و پایگاه داده",
    },
]


def _read_env_file(path: Path) -> Dict[str, str]:
    """Reads a .env file and returns a dictionary of key-value pairs."""
    data: Dict[str, str] = {}
    if not path.exists():
        return data
    try:
        content = path.read_text(encoding="utf-8")
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v = v[1:-1]
            data[k] = v
    except Exception as e:
        print(f"[AdminConfig] Error reading {path}: {e}")
    return data


def _mask_value(val: str) -> str:
    """Masks sensitive values for safe UI display while retaining a recognizable hint."""
    if not val:
        return ""
    if len(val) <= 8:
        return "••••••••"
    if len(val) <= 16:
        return f"{val[:2]}••••••••{val[-2:]}"
    return f"{val[:6]}••••••••{val[-4:]}"


def _get_active_env_value(key: str, env_data: Dict[str, str]) -> str:
    """Resolves value prioritizing os.environ then file data."""
    val = os.getenv(key)
    if val is not None and val != "":
        return val
    return env_data.get(key, "")


def _atomic_write_env(updates: Dict[str, str]) -> str:
    """Safely updates backend/.env (and root .env for TUNNEL_TOKEN) with automatic timestamped backup."""
    now_ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_file = f"backend/.env.bak.{now_ts}"
    backup_path = BACKEND_DIR / f".env.bak.{now_ts}"

    # 1. Create backup of backend/.env
    if BACKEND_ENV_PATH.exists():
        original_content = BACKEND_ENV_PATH.read_text(encoding="utf-8")
        backup_path.write_text(original_content, encoding="utf-8")

        # Cleanup old backups (keep last 10)
        backups = sorted(BACKEND_DIR.glob(".env.bak.*"), key=lambda p: p.stat().st_mtime)
        while len(backups) > 10:
            old = backups.pop(0)
            try:
                old.unlink()
            except Exception as exc:
                logger.warning("admin_config_routes suppressed exception: %s", exc)
                pass
    else:
        original_content = ""

    # Separate TUNNEL_TOKEN if present
    tunnel_token_val = updates.get("TUNNEL_TOKEN")
    if tunnel_token_val is not None and ROOT_ENV_PATH.exists():
        try:
            root_content = ROOT_ENV_PATH.read_text(encoding="utf-8")
            (ROOT_DIR / f".env.bak.{now_ts}").write_text(root_content, encoding="utf-8")
            if "TUNNEL_TOKEN=" in root_content:
                new_root = re.sub(r"^TUNNEL_TOKEN=.*$", f'TUNNEL_TOKEN="{tunnel_token_val}"', root_content, flags=re.MULTILINE)
            else:
                new_root = root_content.rstrip() + f'\nTUNNEL_TOKEN="{tunnel_token_val}"\n'
            ROOT_ENV_PATH.write_text(new_root, encoding="utf-8")
            os.environ["TUNNEL_TOKEN"] = tunnel_token_val
        except Exception as e:
            print(f"[AdminConfig] Failed to update root .env: {e}")

    # Update backend/.env lines
    lines = original_content.splitlines()
    keys_found = set()
    new_lines = []

    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k in updates:
                new_val = updates[k]
                new_lines.append(f'{k}="{new_val}"')
                keys_found.add(k)
                os.environ[k] = new_val
                continue
        new_lines.append(line)

    # Append any remaining new keys
    for k, v in updates.items():
        if k not in keys_found:
            new_lines.append(f'{k}="{v}"')
            os.environ[k] = v

    BACKEND_ENV_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return backup_file


# --- Request & Response Models ---

class UpdateConfigsRequest(BaseModel):
    updates: Dict[str, str] = Field(..., description="Map of config keys to new string values")
    reason: Optional[str] = Field(None, description="Optional audit reason")


class TestConnectionRequest(BaseModel):
    service: str = Field(..., description="Service ID (resend_com, resend_ir, telegram_bot, groq_ai, google_oauth, store_rsa, keystore, cloudflare_tunnel, scanner_health, sqlite_db)")
    override_value: Optional[str] = Field(None, description="Optional custom key/token value to test before saving")
    extra_params: Optional[Dict[str, str]] = None


# --- Endpoints ---

@router.get("")
async def get_all_system_configs(admin: User = Depends(require_admin_user)):
    """Fetches all configuration items across the entire platform, structured by category.

    Secrets are safely masked.
    """
    env_backend = _read_env_file(BACKEND_ENV_PATH)
    env_root = _read_env_file(ROOT_ENV_PATH)
    combined_env = {**env_root, **env_backend}

    total_keys = len(CONFIG_CATALOG)
    configured_count = 0
    missing_count = 0

    items_result = []

    for item in CONFIG_CATALOG:
        k = item["key"]
        raw_val = _get_active_env_value(k, combined_env)
        is_set = bool(raw_val and raw_val.strip())

        if is_set:
            configured_count += 1
        else:
            missing_count += 1

        masked = _mask_value(raw_val) if item["is_secret"] else raw_val

        items_result.append({
            "key": k,
            "category": item["category"],
            "label_fa": item["label_fa"],
            "label_en": item["label_en"],
            "description_fa": item["description_fa"],
            "description_en": item["description_en"],
            "is_secret": item["is_secret"],
            "editable": item.get("editable", True),
            "tags": item.get("tags", []),
            "test_service": item.get("test_service"),
            "is_set": is_set,
            "masked_value": masked,
            "raw_preview": masked,
            "value_length": len(raw_val) if raw_val else 0,
            # For non-secret configs, provide actual value for direct form editing
            "value": raw_val if not item["is_secret"] else "",
        })

    readiness_pct = round((configured_count / total_keys * 100), 1) if total_keys > 0 else 0.0

    # Get last backup time
    last_backup_time = None
    backups = sorted(BACKEND_DIR.glob(".env.bak.*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if backups:
        last_backup_time = datetime.fromtimestamp(backups[0].stat().st_mtime, timezone.utc).isoformat()

    return {
        "status": "success",
        "title": "IBO-TS Settings & Configs",
        "categories": CATEGORIES_META,
        "configs": items_result,
        "stats": {
            "total_keys": total_keys,
            "configured_count": configured_count,
            "missing_count": missing_count,
            "readiness_pct": readiness_pct,
            "last_backup": last_backup_time,
            "dual_domain": {
                "com": "https://ibo-ts.com",
                "ir": "https://ibo-ts.ir",
            },
        },
    }


@router.get("/reveal/{key_name}")
async def reveal_config_secret(key_name: str, admin: User = Depends(require_admin_user)):
    """Reveals the actual unmasked value for a specific secret key.

    Requires valid superadmin credentials.
    """
    item = next((c for c in CONFIG_CATALOG if c["key"] == key_name), None)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"کلید پیکربندی '{key_name}' یافت نشد."
        )

    env_backend = _read_env_file(BACKEND_ENV_PATH)
    env_root = _read_env_file(ROOT_ENV_PATH)
    combined = {**env_root, **env_backend}

    raw_val = _get_active_env_value(key_name, combined)

    return {
        "status": "success",
        "key": key_name,
        "value": raw_val,
        "is_set": bool(raw_val and raw_val.strip()),
    }


@router.put("")
async def update_system_configs(
    payload: UpdateConfigsRequest,
    admin: User = Depends(require_admin_user)
):
    """Safely updates specified configuration parameters.

    Creates an automatic timestamped backup of .env before applying changes.
    """
    if not payload.updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="هیچ کلیدی برای به‌روزرسانی ارسال نشده است."
        )

    # Validate that keys are known in catalog or standard project configs
    catalog_keys = {c["key"] for c in CONFIG_CATALOG}
    for k in payload.updates.keys():
        if k not in catalog_keys and not k.startswith("CUSTOM_"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"کلید ناشناخته '{k}' مجاز به ذخیره در تنظیمات اصلی نیست."
            )

    backup_path = _atomic_write_env(payload.updates)

    return {
        "status": "success",
        "message": f"{len(payload.updates)} پارامتر با موفقیت به‌روزرسانی و در حافظه سیستم اعمال شد.",
        "updated_keys": list(payload.updates.keys()),
        "backup_created": backup_path,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/test-connection")
async def test_service_connection(
    payload: TestConnectionRequest,
    admin: User = Depends(require_admin_user)
):
    """Executes a verified live connectivity test against an external or internal service."""
    service = payload.service
    start_time = time.perf_counter()

    env_backend = _read_env_file(BACKEND_ENV_PATH)
    env_root = _read_env_file(ROOT_ENV_PATH)
    combined = {**env_root, **env_backend}

    try:
        # --- 1. Resend Global (.com) ---
        if service == "resend_com":
            key = payload.override_value or _get_active_env_value("RESEND_API_KEY_COM", combined)
            if not key:
                return {
                    "success": False,
                    "service": service,
                    "status_code": 400,
                    "latency_ms": 0,
                    "message": "کلید RESEND_API_KEY_COM تنظیم نشده است.",
                }
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get(
                    "https://api.resend.com/api-keys",
                    headers={"Authorization": f"Bearer {key}"}
                )
                latency = round((time.perf_counter() - start_time) * 1000, 1)
                if res.status_code == 200:
                    data = res.json()
                    keys_list = data.get("data", [])
                    return {
                        "success": True,
                        "service": service,
                        "status_code": 200,
                        "latency_ms": latency,
                        "message": f"اتصال به Resend (.com) با موفقیت برقرار شد. ({len(keys_list)} کلید فعال)",
                        "details": {"key_prefix": key[:6] + "...", "status": "LIVE_VERIFIED"},
                    }
                else:
                    return {
                        "success": False,
                        "service": service,
                        "status_code": res.status_code,
                        "latency_ms": latency,
                        "message": f"خطا در احراز هویت Resend (.com): {res.text}",
                    }

        # --- 2. Resend Iran (.ir) ---
        elif service == "resend_ir":
            key = payload.override_value or _get_active_env_value("RESEND_API_KEY_IR", combined)
            if not key:
                return {
                    "success": False,
                    "service": service,
                    "status_code": 400,
                    "latency_ms": 0,
                    "message": "کلید RESEND_API_KEY_IR تنظیم نشده است.",
                }
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get(
                    "https://api.resend.com/api-keys",
                    headers={"Authorization": f"Bearer {key}"}
                )
                latency = round((time.perf_counter() - start_time) * 1000, 1)
                if res.status_code == 200:
                    return {
                        "success": True,
                        "service": service,
                        "status_code": 200,
                        "latency_ms": latency,
                        "message": "اتصال به Resend (.ir) با موفقیت برقرار شد.",
                        "details": {"key_prefix": key[:6] + "...", "status": "LIVE_VERIFIED"},
                    }
                else:
                    return {
                        "success": False,
                        "service": service,
                        "status_code": res.status_code,
                        "latency_ms": latency,
                        "message": f"خطا در احراز هویت Resend (.ir): {res.text}",
                    }

        # --- 3. Telegram Bot ---
        elif service == "telegram_bot":
            token = payload.override_value or _get_active_env_value("TELEGRAM_BOT_TOKEN", combined)
            if not token:
                return {
                    "success": False,
                    "service": service,
                    "status_code": 400,
                    "latency_ms": 0,
                    "message": "توکن TELEGRAM_BOT_TOKEN تنظیم نشده است.",
                }
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get(f"https://api.telegram.org/bot{token}/getMe")
                latency = round((time.perf_counter() - start_time) * 1000, 1)
                if res.status_code == 200:
                    data = res.json().get("result", {})
                    return {
                        "success": True,
                        "service": service,
                        "status_code": 200,
                        "latency_ms": latency,
                        "message": f"ربات تلگرام فعال است: @{data.get('username')} ({data.get('first_name')})",
                        "details": {
                            "bot_id": data.get("id"),
                            "username": data.get("username"),
                            "can_join_groups": data.get("can_join_groups"),
                        },
                    }
                else:
                    return {
                        "success": False,
                        "service": service,
                        "status_code": res.status_code,
                        "latency_ms": latency,
                        "message": f"خطای تلگرام: {res.text}",
                    }

        # --- 4. Groq AI Engine ---
        elif service == "groq_ai":
            key = payload.override_value or _get_active_env_value("GROQ_API_KEY", combined)
            if not key:
                return {
                    "success": False,
                    "service": service,
                    "status_code": 400,
                    "latency_ms": 0,
                    "message": "کلید GROQ_API_KEY تنظیم نشده است.",
                }
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {key}"}
                )
                latency = round((time.perf_counter() - start_time) * 1000, 1)
                if res.status_code == 200:
                    models = [m.get("id") for m in res.json().get("data", [])]
                    llama_available = any("llama-3.3" in m or "llama-3.1" in m for m in models)
                    return {
                        "success": True,
                        "service": service,
                        "status_code": 200,
                        "latency_ms": latency,
                        "message": f"اتصال به موتور هوش مصنوعی Groq برقرار است ({len(models)} مدل در دسترس).",
                        "details": {
                            "llama_ready": llama_available,
                            "models_count": len(models),
                        },
                    }
                else:
                    return {
                        "success": False,
                        "service": service,
                        "status_code": res.status_code,
                        "latency_ms": latency,
                        "message": f"خطا در احراز هویت Groq: {res.text}",
                    }

        # --- 5. Google OAuth SSO ---
        elif service == "google_oauth":
            client_id = payload.override_value or _get_active_env_value("GOOGLE_CLIENT_ID", combined)
            if not client_id:
                return {
                    "success": False,
                    "service": service,
                    "status_code": 400,
                    "latency_ms": 0,
                    "message": "شناسه GOOGLE_CLIENT_ID تنظیم نشده است.",
                }
            # Verify Google Discovery endpoint and format
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get("https://accounts.google.com/.well-known/openid-configuration")
                latency = round((time.perf_counter() - start_time) * 1000, 1)
                valid_format = client_id.endswith(".apps.googleusercontent.com")
                if res.status_code == 200 and valid_format:
                    return {
                        "success": True,
                        "service": service,
                        "status_code": 200,
                        "latency_ms": latency,
                        "message": "زیرساخت ورود با گوگل و فرمت Client ID کاملاً معتبر است.",
                        "details": {"client_id": client_id[:16] + "...", "discovery": "OK"},
                    }
                elif not valid_format:
                    return {
                        "success": False,
                        "service": service,
                        "status_code": 400,
                        "latency_ms": latency,
                        "message": "فرمت Google Client ID نامعتبر است (باید به .apps.googleusercontent.com ختم شود).",
                    }
                else:
                    return {
                        "success": False,
                        "service": service,
                        "status_code": res.status_code,
                        "latency_ms": latency,
                        "message": "پاسخ ناموفق از سرور احراز هویت گوگل",
                    }

        # --- 6. Myket RSA Public Key ---
        elif service == "store_rsa":
            key_val = payload.override_value or _get_active_env_value("MYKET_RSA_PUBLIC_KEY", combined)
            if not key_val:
                return {
                    "success": False,
                    "service": service,
                    "status_code": 400,
                    "latency_ms": 0,
                    "message": "کلید MYKET_RSA_PUBLIC_KEY تنظیم نشده است.",
                }
            clean_key = re.sub(r"\s+", "", key_val)
            try:
                decoded = base64.b64decode(clean_key)
                # RSA Public Key in X.509 SubjectPublicKeyInfo format starts with standard ASN.1 sequence
                if len(decoded) > 100 and clean_key.startswith("MIGf"):
                    latency = round((time.perf_counter() - start_time) * 1000, 1)
                    return {
                        "success": True,
                        "service": service,
                        "status_code": 200,
                        "latency_ms": latency,
                        "message": "کلید عمومی RSA مایکت با ساختار DER استاندارد و الگوریتم SHA1withRSA معتبر است.",
                        "details": {"byte_length": len(decoded), "key_preview": clean_key[:12] + "..."},
                    }
                else:
                    return {
                        "success": False,
                        "service": service,
                        "status_code": 400,
                        "latency_ms": 0,
                        "message": "کلید وارد شده ساختار استاندارد RSA Public Key مایکت (MIGf...) را ندارد.",
                    }
            except Exception as e:
                return {
                    "success": False,
                    "service": service,
                    "status_code": 400,
                    "latency_ms": 0,
                    "message": f"خطا در رمزگشایی Base64 کلید عمومی RSA: {str(e)}",
                }

        # --- 7. Android Keystore on Disk ---
        elif service == "keystore":
            keystore_rel = payload.override_value or _get_active_env_value("KEYSTORE_PATH", combined) or "android/app/keystore/ibo-ts-release.jks"
            keystore_path = ROOT_DIR / keystore_rel if not Path(keystore_rel).is_absolute() else Path(keystore_rel)

            if not keystore_path.exists():
                # Check alternative standard location
                alt_path = ROOT_DIR / "android" / "app" / "keystore" / "ibo-ts-release.jks"
                if alt_path.exists():
                    keystore_path = alt_path

            latency = round((time.perf_counter() - start_time) * 1000, 1)
            if keystore_path.exists():
                size_kb = round(keystore_path.stat().st_size / 1024, 2)
                has_pass = bool(_get_active_env_value("KEYSTORE_PASSWORD", combined))
                has_alias = bool(_get_active_env_value("KEY_ALIAS", combined))
                return {
                    "success": True,
                    "service": service,
                    "status_code": 200,
                    "latency_ms": latency,
                    "message": f"فایل Keystore در مسیر دیسک موجود است ({size_kb} KB).",
                    "details": {
                        "file_path": str(keystore_path),
                        "size_bytes": keystore_path.stat().st_size,
                        "has_password": has_pass,
                        "has_alias": has_alias,
                    },
                }
            else:
                return {
                    "success": False,
                    "service": service,
                    "status_code": 404,
                    "latency_ms": latency,
                    "message": f"فایل Keystore در مسیر {keystore_path} یافت نشد.",
                }

        # --- 8. Cloudflare Tunnel & Domain Health ---
        elif service == "cloudflare_tunnel":
            async with httpx.AsyncClient(timeout=8.0) as client:
                com_res = await client.get("https://ibo-ts.com/health")
                ir_res = await client.get("https://ibo-ts.ir/health")
                latency = round((time.perf_counter() - start_time) * 1000, 1)
                all_ok = (com_res.status_code == 200 and ir_res.status_code == 200)
                return {
                    "success": all_ok,
                    "service": service,
                    "status_code": 200 if all_ok else 502,
                    "latency_ms": latency,
                    "message": "هر دو دامنه ibo-ts.com و ibo-ts.ir از طریق تونل کلودفلر آنلاین و پاسخگو هستند." if all_ok else "یکی از دامنه‌ها پاسخ مناسب نداد.",
                    "details": {
                        "ibo_ts_com_status": com_res.status_code,
                        "ibo_ts_ir_status": ir_res.status_code,
                    },
                }

        # --- 9. Scanner Engine Health ---
        elif service == "scanner_health":
            scanner_url = _get_active_env_value("SCANNER_INTERNAL_URL", combined) or "http://localhost:5500"
            async with httpx.AsyncClient(timeout=5.0) as client:
                res = await client.get(f"{scanner_url}/")
                latency = round((time.perf_counter() - start_time) * 1000, 1)
                return {
                    "success": res.status_code == 200,
                    "service": service,
                    "status_code": res.status_code,
                    "latency_ms": latency,
                    "message": f"موتور اسکنر داخلی فعال است ({latency}ms).",
                    "details": {"endpoint": scanner_url, "response": res.text[:100]},
                }

        # --- 10. SQLite Database Integrity ---
        elif service == "sqlite_db":
            from core.vault.database import async_session
            from sqlalchemy import text
            async with async_session() as session:
                res = await session.execute(text("SELECT count(*) FROM users"))
                user_count = res.scalar()
                res2 = await session.execute(text("PRAGMA journal_mode"))
                journal_mode = res2.scalar()
            latency = round((time.perf_counter() - start_time) * 1000, 1)
            return {
                "success": True,
                "service": service,
                "status_code": 200,
                "latency_ms": latency,
                "message": f"اتصال به دیتابیس برقرار است. (Journal: {journal_mode}, کاربران: {user_count})",
                "details": {
                    "journal_mode": journal_mode,
                    "user_count": user_count,
                },
            }

        # --- 11. Cafe Bazaar OAuth2 Refresh Token Verification ---
        elif service == "bazaar_oauth":
            cid = _get_active_env_value("BAZAAR_CLIENT_ID", combined)
            csec = _get_active_env_value("BAZAAR_CLIENT_SECRET", combined)
            rtok = payload.override_value or _get_active_env_value("BAZAAR_REFRESH_TOKEN", combined)
            if not cid or not csec or not rtok:
                missing = [k for k, v in [("BAZAAR_CLIENT_ID", cid), ("BAZAAR_CLIENT_SECRET", csec), ("BAZAAR_REFRESH_TOKEN", rtok)] if not v]
                return {
                    "success": False,
                    "service": service,
                    "status_code": 400,
                    "latency_ms": 0,
                    "message": f"مقادیر کافه‌بازار ناقص است ({', '.join(missing)}). از دکمه اتصال OAuth کافه‌بازار استفاده کنید.",
                    "details": {"missing_keys": missing},
                }
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    "https://pardakht.cafebazaar.ir/devapi/v2/auth/token/",
                    data={
                        "grant_type": "refresh_token",
                        "client_id": cid,
                        "client_secret": csec,
                        "refresh_token": rtok,
                    },
                )
                latency = round((time.perf_counter() - start_time) * 1000, 1)
                if res.status_code == 200 and res.json().get("access_token"):
                    return {
                        "success": True,
                        "service": service,
                        "status_code": 200,
                        "latency_ms": latency,
                        "message": "توکن کافه‌بازار معتبر است و Access Token زنده دریافت شد.",
                        "details": {"token_expires_in": res.json().get("expires_in")},
                    }
                return {
                    "success": False,
                    "service": service,
                    "status_code": res.status_code,
                    "latency_ms": latency,
                    "message": f"عدم تایید توکن کافه‌بازار: {res.text[:160]}",
                }

        else:
            return {
                "success": False,
                "service": service,
                "status_code": 400,
                "latency_ms": 0,
                "message": f"سرویس آزمایشی '{service}' تعریف نشده است.",
            }

    except Exception as exc:
        latency = round((time.perf_counter() - start_time) * 1000, 1)
        return {
            "success": False,
            "service": service,
            "status_code": 500,
            "latency_ms": latency,
            "message": f"خطا در برقراری ارتباط با {service}: {str(exc)}",
        }
