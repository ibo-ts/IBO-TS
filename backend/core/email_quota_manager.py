from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""Email Quota and Dynamic Rate-Limiter Manager for IBO-TS.

Manages Resend multi-account quotas, burn-rate velocity tracking,
dynamic auto-switching upon limit exhaustion/HTTP 429, and automated
Telegram emergency alerts upon critical quota depletion.
"""

logger = logging.getLogger(__name__)

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = REPO_ROOT / "data"
DEFAULT_QUOTA_FILE = DATA_DIR / "email_quota.json"

# Resend Free Tier Defaults
DEFAULT_DAILY_LIMIT = 100
DEFAULT_MONTHLY_LIMIT = 3000
DEFAULT_ALERT_THRESHOLD_PCT = 80.0
DEFAULT_AUTOSWITCH_THRESHOLD_PCT = 90.0


class EmailQuotaManager:
    """Tracks and regulates email sending across multiple Resend accounts."""

    def __init__(self, quota_file: Optional[Path] = None):
        self.quota_file = quota_file or DEFAULT_QUOTA_FILE
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        self.quota_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.quota_file.exists():
            initial_state = {
                "last_daily_reset": self._get_current_day(),
                "last_monthly_reset": self._get_current_month(),
                "accounts": {
                    "ir": {
                        "domain": "ibo-ts.ir",
                        "daily_sent": 0,
                        "monthly_sent": 0,
                        "daily_limit": int(os.getenv("RESEND_DAILY_LIMIT_IR", str(DEFAULT_DAILY_LIMIT))),
                        "monthly_limit": int(os.getenv("RESEND_MONTHLY_LIMIT_IR", str(DEFAULT_MONTHLY_LIMIT))),
                        "last_send_timestamp": 0.0,
                        "recent_sends": [],
                        "throttled_until": 0.0,
                    },
                    "com": {
                        "domain": "ibo-ts.com",
                        "daily_sent": 0,
                        "monthly_sent": 0,
                        "daily_limit": int(os.getenv("RESEND_DAILY_LIMIT_COM", str(DEFAULT_DAILY_LIMIT))),
                        "monthly_limit": int(os.getenv("RESEND_MONTHLY_LIMIT_COM", str(DEFAULT_MONTHLY_LIMIT))),
                        "last_send_timestamp": 0.0,
                        "recent_sends": [],
                        "throttled_until": 0.0,
                    },
                },
                "alerts_dispatched": {},
            }
            self._save_state(initial_state)

    def _get_current_day(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def _get_current_month(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m")

    def _load_state(self) -> Dict[str, Any]:
        try:
            if self.quota_file.exists():
                with open(self.quota_file, "r", encoding="utf-8") as f:
                    state = json.load(f)
            else:
                state = {}
        except Exception as exc:
            logger.debug("suppressed exception in email_quota_manager.py: %s", exc)
            state = {}

        return self._sanitize_and_reset_state(state)

    def _save_state(self, state: Dict[str, Any]) -> None:
        try:
            self.quota_file.parent.mkdir(parents=True, exist_ok=True)
            tmp_file = self.quota_file.with_suffix(".tmp")
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
            tmp_file.replace(self.quota_file)
        except Exception as exc:
            print(f"[QUOTA MANAGER] Failed to save state: {exc}")

    def _sanitize_and_reset_state(self, state: Dict[str, Any]) -> Dict[str, Any]:
        curr_day = self._get_current_day()
        curr_month = self._get_current_month()

        if "accounts" not in state or not isinstance(state["accounts"], dict):
            state["accounts"] = {}

        # Ensure base accounts exist
        for key, dom in [("ir", "ibo-ts.ir"), ("com", "ibo-ts.com")]:
            if key not in state["accounts"]:
                state["accounts"][key] = {
                    "domain": dom,
                    "daily_sent": 0,
                    "monthly_sent": 0,
                    "daily_limit": DEFAULT_DAILY_LIMIT,
                    "monthly_limit": DEFAULT_MONTHLY_LIMIT,
                    "last_send_timestamp": 0.0,
                    "recent_sends": [],
                    "throttled_until": 0.0,
                }

        if "alerts_dispatched" not in state:
            state["alerts_dispatched"] = {}

        last_day = state.get("last_daily_reset", "")
        last_month = state.get("last_monthly_reset", "")

        # Daily reset
        if last_day != curr_day:
            state["last_daily_reset"] = curr_day
            for acc in state["accounts"].values():
                acc["daily_sent"] = 0
            # Reset daily alerts
            state["alerts_dispatched"] = {
                k: v for k, v in state.get("alerts_dispatched", {}).items() if not k.endswith("_daily")
            }

        # Monthly reset
        if last_month != curr_month:
            state["last_monthly_reset"] = curr_month
            for acc in state["accounts"].values():
                acc["monthly_sent"] = 0
            state["alerts_dispatched"] = {}

        return state

    def get_account_stats(self, account_name: str) -> Dict[str, Any]:
        state = self._load_state()
        acc = state["accounts"].get(account_name)
        if not acc:
            return {}

        now = time.time()
        # Clean recent sends older than 1 hour
        recent = [t for t in acc.get("recent_sends", []) if now - t <= 3600]
        sends_last_hour = len(recent)

        daily_limit = max(1, acc.get("daily_limit", DEFAULT_DAILY_LIMIT))
        monthly_limit = max(1, acc.get("monthly_limit", DEFAULT_MONTHLY_LIMIT))
        daily_sent = acc.get("daily_sent", 0)
        monthly_sent = acc.get("monthly_sent", 0)

        daily_pct = round((daily_sent / daily_limit) * 100.0, 1)
        monthly_pct = round((monthly_sent / monthly_limit) * 100.0, 1)

        remaining_daily = max(0, daily_limit - daily_sent)
        burn_rate_per_hour = sends_last_hour
        hours_until_exhaustion = (
            round(remaining_daily / burn_rate_per_hour, 1) if burn_rate_per_hour > 0 else 999.0
        )

        return {
            "account": account_name,
            "domain": acc.get("domain", ""),
            "daily_sent": daily_sent,
            "daily_limit": daily_limit,
            "daily_pct": daily_pct,
            "monthly_sent": monthly_sent,
            "monthly_limit": monthly_limit,
            "monthly_pct": monthly_pct,
            "remaining_daily": remaining_daily,
            "burn_rate_per_hour": burn_rate_per_hour,
            "hours_until_exhaustion": hours_until_exhaustion,
            "is_throttled": now < acc.get("throttled_until", 0.0),
        }

    def can_send(self, account_name: str) -> bool:
        stats = self.get_account_stats(account_name)
        if not stats:
            return True
        if stats["is_throttled"]:
            return False
        if stats["daily_sent"] >= stats["daily_limit"]:
            return False
        if stats["monthly_sent"] >= stats["monthly_limit"]:
            return False
        return True

    def resolve_sending_credentials(
        self, target_domain_or_email: str
    ) -> Tuple[str, str, str, bool]:
        """Resolves (account_name, api_key, from_address, is_autoswitched).

        Auto-switches to the alternate account if primary has exceeded 90%
        or is throttled.
        """
        target = (target_domain_or_email or "").lower()
        is_com = "com" in target and "ir" not in target

        primary_acc = "com" if is_com else "ir"
        fallback_acc = "ir" if is_com else "com"

        primary_from = f"auth@ibo-ts.{primary_acc}"
        fallback_from = f"auth@ibo-ts.{fallback_acc}"

        try:
            import core.resend_mailer as rm
            primary_key = rm.get_resend_api_key(primary_from)
            fallback_key = rm.get_resend_api_key(fallback_from)
        except Exception as exc:
            logger.debug("suppressed exception in email_quota_manager.py: %s", exc)
            primary_key = (
                os.getenv("RESEND_API_KEY_COM", "").strip()
                if primary_acc == "com"
                else (os.getenv("RESEND_API_KEY_IR", "").strip() or os.getenv("RESEND_API_KEY", "").strip())
            )
            fallback_key = (
                os.getenv("RESEND_API_KEY_IR", "").strip() or os.getenv("RESEND_API_KEY", "").strip()
                if fallback_acc == "ir"
                else os.getenv("RESEND_API_KEY_COM", "").strip()
            )

        primary_stats = self.get_account_stats(primary_acc)
        switch_threshold = float(os.getenv("RESEND_AUTOSWITCH_THRESHOLD_PCT", str(DEFAULT_AUTOSWITCH_THRESHOLD_PCT)))

        # Evaluate if primary is overwhelmed or blocked
        needs_switch = False
        if primary_stats:
            if primary_stats["is_throttled"] or primary_stats["daily_pct"] >= switch_threshold:
                needs_switch = True

        if needs_switch and fallback_key and self.can_send(fallback_acc):
            print(
                f"[RESEND AUTO-SWITCH] Primary '{primary_acc}' at {primary_stats.get('daily_pct', 0)}% "
                f"quota/throttled. Dynamically auto-switching to '{fallback_acc}'!"
            )
            return fallback_acc, fallback_key, fallback_from, True

        return primary_acc, primary_key, primary_from, False

    def record_send(
        self,
        account_name: str,
        to_email: str,
        success: bool,
        status_code: int = 200,
        response_id: str = "",
    ) -> None:
        """Records a send event, updates rate counters, and fires Telegram alerts if needed."""
        state = self._load_state()
        now = time.time()

        if account_name not in state["accounts"]:
            return

        acc = state["accounts"][account_name]

        if status_code == 429:
            # Throttle for 15 minutes upon HTTP 429
            acc["throttled_until"] = now + 900.0
            self._save_state(state)
            self._dispatch_emergency_alert(
                account_name=account_name,
                alert_type="http_429",
                details="اکانت با محدودیت نرخ (HTTP 429) مواجه شد و برای ۱۵ دقیقه به حالت تعلیق رفت.",
            )
            return

        if success:
            acc["daily_sent"] = acc.get("daily_sent", 0) + 1
            acc["monthly_sent"] = acc.get("monthly_sent", 0) + 1
            acc["last_send_timestamp"] = now

            recent = [t for t in acc.get("recent_sends", []) if now - t <= 3600]
            recent.append(now)
            acc["recent_sends"] = recent

            self._save_state(state)

            # Check thresholds for alerts
            self._check_and_dispatch_quota_alerts(account_name)

    def _check_and_dispatch_quota_alerts(self, account_name: str) -> None:
        stats = self.get_account_stats(account_name)
        if not stats:
            return

        state = self._load_state()
        alerts = state.setdefault("alerts_dispatched", {})
        curr_day = self._get_current_day()
        now = time.time()

        alert_threshold = float(os.getenv("RESEND_ALERT_THRESHOLD_PCT", str(DEFAULT_ALERT_THRESHOLD_PCT)))
        daily_pct = stats["daily_pct"]
        burn_rate = stats["burn_rate_per_hour"]
        hours_left = stats["hours_until_exhaustion"]
        domain = stats["domain"]

        # Alert 1: Daily 80% Threshold reached
        alert_key_daily = f"{account_name}_80_daily"
        if daily_pct >= alert_threshold and alerts.get(alert_key_daily) != curr_day:
            alerts[alert_key_daily] = curr_day
            self._save_state(state)
            self._dispatch_emergency_alert(
                account_name=account_name,
                alert_type="threshold_80",
                details=(
                    f"⚠️ <b>هشدار مصرف سهمیه ایمیل ({domain})</b>\n\n"
                    f"📈 <b>مصرف روزانه:</b> {daily_pct}% ({stats['daily_sent']}/{stats['daily_limit']})\n"
                    f"📅 <b>مصرف ماهانه:</b> {stats['monthly_pct']}% ({stats['monthly_sent']}/{stats['monthly_limit']})\n"
                    f"💡 سامانه در آستانه سوییچ خودکار به اکانت موازی قرار دارد."
                ),
            )

        # Alert 2: High Velocity Burn Rate Alarm
        # Triggered if >= 10 sends/hr and remaining quota will exhaust in <= 2.5 hours
        alert_key_velocity = f"{account_name}_velocity_critical"
        last_velocity_alert = alerts.get(alert_key_velocity, 0.0)

        if burn_rate >= 10 and hours_left <= 2.5 and (now - last_velocity_alert > 3600):
            alerts[alert_key_velocity] = now
            self._save_state(state)
            self._dispatch_emergency_alert(
                account_name=account_name,
                alert_type="burn_rate_velocity",
                details=(
                    f"🚨 <b>هشدار بحرانی: سرعت بالای مصرف سهمیه Resend ({domain})</b>\n\n"
                    f"⚡ <b>وضعیت:</b> سهمیه ارسالی با سرعت بالا در حال تخلیه است.\n"
                    f"🔥 <b>سرعت ارسال لحظه‌ای:</b> {burn_rate} ایمیل در ساعت\n"
                    f"⏳ <b>زمان تخمینی اتمام سهمیه:</b> {hours_left} ساعت دیگر ({stats['remaining_daily']} ایمیل باقی‌مانده)\n"
                    f"📊 <b>درصد مصرف روزانه:</b> {daily_pct}%\n\n"
                    f"⚠️ <b>اقدام فوری سیستم:</b> تخصیص اکانت رزرو یا ایجاد کلید تکمیلی جهت جلوگیری از اختلال در ارسال تراکنش‌ها الزامی است."
                ),
            )

    def _dispatch_emergency_alert(self, account_name: str, alert_type: str, details: str) -> None:
        """Sends emergency notification to Admin Telegram."""
        try:
            from core.email_service import notify_admin_telegram
            notify_admin_telegram(details)
            print(f"[QUOTA ALERT SENT] account={account_name} type={alert_type}")
        except Exception as exc:
            print(f"[QUOTA ALERT FAILED] {exc}")

    def get_detailed_report(self) -> Dict[str, Any]:
        """Provides full structured statistics with exact % indicators."""
        state = self._load_state()
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "daily_reset": state.get("last_daily_reset"),
            "monthly_reset": state.get("last_monthly_reset"),
            "accounts": {},
        }
        for acc_name in state.get("accounts", {}).keys():
            report["accounts"][acc_name] = self.get_account_stats(acc_name)
        return report

    def format_pulse_message(self) -> str:
        """Generates clean Telegram/Markdown pulse message with % metrics."""
        rep = self.get_detailed_report()
        lines = [
            "📊 <b>گزارش پالس مصرف و سهمیه ایمیل‌های IBO-TS</b>",
            "━━━━━━━━━━━━━━━━━━━━━━",
        ]
        for acc_name, s in rep.get("accounts", {}).items():
            flag = "🇮🇷" if acc_name == "ir" else "🌐"
            dom = s["domain"]
            lines.append(
                f"{flag} <b>دامنه {dom} ({acc_name.upper()}):</b>\n"
                f"  • امروز: <code>{s['daily_sent']}/{s['daily_limit']}</code> (<b>{s['daily_pct']}%</b>)\n"
                f"  • این ماه: <code>{s['monthly_sent']}/{s['monthly_limit']}</code> (<b>{s['monthly_pct']}%</b>)\n"
                f"  • سرعت فعلی: <code>{s['burn_rate_per_hour']}</code> ایمیل/ساعت\n"
                f"  • باقی‌مانده امروز: <code>{s['remaining_daily']}</code> عدد\n"
                f"  • وضعیت: {'⛔ معلق (429)' if s['is_throttled'] else '✅ پایدار و فعال'}"
            )
        lines.append("━━━━━━━━━━━━━━━━━━━━━━")
        lines.append("🤖 <i>گزارش خودکار تیم مهندسی و پایلوت‌های سیستم IBO-TS</i>")
        return "\n".join(lines)


# Singleton Instance
quota_manager = EmailQuotaManager()
