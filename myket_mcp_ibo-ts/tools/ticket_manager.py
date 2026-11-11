import os
import json
import logging
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

try:
    from ..config import get_mcp_state, save_mcp_state, MYKET_PACKAGE_NAME
except (ImportError, ValueError):
    from config import get_mcp_state, save_mcp_state, MYKET_PACKAGE_NAME

logger = logging.getLogger("MyketTicketManager")

TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))

# Official Myket Support & Developer Categories
MYKET_TICKET_CATEGORIES = [
    {
        "id": "APP_REVIEW_PUBLISH",
        "title_fa": "بررسی و انتشار برنامه",
        "description": "واحد بررسی، تایید محتوا و انتشار نسخه‌های جدید در استور مایکت",
    },
    {
        "id": "DEVELOPER_TECHNICAL_SUPPORT",
        "title_fa": "پشتیبانی فنی و پرداخت درون‌برنامه‌ای",
        "description": "واحد فنی مایکت، استانداردهای منیفست، AIDL و پرداخت",
    },
]

LOCAL_DRAFT_NOTE = "[LOCAL DRAFT / NOT SENT TO EXTERNAL SERVICE]"


class MyketAutonomousTicketManager:
    """
    Autonomous Ticket Manager for Myket Developer Portal.

    SECURITY / ZERO-HALLUCINATION:
    - This module does NOT perform verified external delivery to Myket ticket/support APIs.
    - All records are persisted locally as drafts only unless a future live-send path is
      implemented with an explicit capability check AND a verified HTTP 200/201 response.
    """

    def __init__(self, package_name: Optional[str] = None):
        self.package_name = package_name or MYKET_PACKAGE_NAME or "com.ibots.trading"
        self.app_title = "IBO DashTS"

    def get_tehran_now(self) -> datetime:
        return datetime.now(TEHRAN_TZ)

    def get_tehran_now_str(self) -> str:
        return self.get_tehran_now().strftime("%Y-%m-%d %H:%M:%S")

    def _live_send_capability_enabled(self) -> bool:
        """
        Explicit capability gate for any real external ticket delivery.
        Live send is disabled by default and must not be assumed.
        A future implementation must also verify an HTTP 200/201 response from Myket.
        """
        return os.getenv("MYKET_LIVE_TICKET_SEND_ENABLED", "").strip().lower() in {"1", "true", "yes"}

    def _send_ticket_live_verified(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        Placeholder for real external delivery.
        MUST NOT be used to claim delivery without an actual HTTP 200/201 response.
        """
        if not self._live_send_capability_enabled():
            raise RuntimeError(
                "Live Myket ticket delivery capability is not enabled. "
                "Set MYKET_LIVE_TICKET_SEND_ENABLED only when a verified HTTP 200/201 "
                "integration is implemented and authorized."
            )
        raise NotImplementedError(
            "Verified live Myket ticket delivery is not implemented. "
            "No external HTTP call was made."
        )

    def generate_ticket_text(self, phase: str, custom_details: Optional[str] = None) -> Dict[str, str]:
        """
        Generates 1 to 3 lines of natural, polite, respectful, and human-like Persian text.
        """
        if phase == "PHASE_1_IMMEDIATE":
            subject = f"درخواست بازبینی مجدد بسته اصلاحی برنامه {self.app_title}"
            body = (
                f"سلام و وقت‌بخیر خدمت کارشناسان محترم بازبینی مایکت؛\n"
                f"موارد مطرح‌شده از جمله اصلاح دسترسی‌های غیرضروری منیفست، تطبیق TargetSDK 34، اتصال پرداخت درون‌برنامه‌ای AIDL مایکت و درج صریح سلب مسئولیت ریسک مالی در برنامه {self.app_title} به‌طور کامل برطرف و تست شد.\n"
                f"ممنون میشم در صورت امکان بررسی بسته جدید رو در اولویت قرار بدید تا سریع‌تر در دسترس کاربران قرار بگیره. با احترام و سپاس فراوان."
            )
        elif phase == "PHASE_2_BEFORE_72H":
            subject = f"پیگیری وضعیت بازبینی اصلاحی اپلیکیشن {self.app_title}"
            body = (
                f"سلام و خدا قوت به تیم پشتیبانی و بازبینی عزیز مایکت؛\n"
                f"طبق مهلت استاندارد ۳ روزه‌ای که فرمودید، حدود ۲٫۵ روز از ثبت بسته اصلاحی گذشته و تیم ما مشتاقانه منتظر بازخورد ارزشمند شماست.\n"
                f"اگر مقدوره محبت بفرمایید و آخرین وضعیت بررسی رو به ما اطلاع بدید تا در صورت نیاز به هرگونه توضیح تکمیلی در خدمتتون باشیم. تشکر فراوان از زحماتتون."
            )
        elif phase == "PHASE_3_AFTER_72H":
            subject = f"یادآوری سپری شدن مهلت ۳ روزه بازبینی برنامه {self.app_title}"
            body = (
                f"سلام و درود خدمت همکاران گرامی بازبینی مایکت؛\n"
                f"مهلت ۳ روز کاری از ثبت بسته اصلاحی برنامه {self.app_title} سپری شده اما وضعیت همچنان در حالت در انتظار بازبینی قرار داره.\n"
                f"با توجه به آماده‌باش کامل فنی و موفقیت‌آمیز بودن ۱۰۰٪ تست‌ها، خواهشمندیم در صورت امکان دستور تسریع در تایید و انتشار برنامه رو صادر بفرمایید. بی‌نهایت سپاسگزاریم."
            )
        elif phase == "PHASE_4_PERIODIC_16H":
            subject = f"پیگیری مجدد تایید و انتشار اپلیکیشن {self.app_title}"
            body = (
                f"سلام و احترام مجدد خدمت تیم محترم مایکت؛\n"
                f"پیرو تیکت قبلی و سپری شدن زمان استاندارد بازبینی، مجدداً خواهشمندیم در صورت امکان وضعیت بررسی برنامه {self.app_title} رو مورد عنایت قرار بدید.\n"
                f"تیم فنی آماده اعمال هرگونه نکته تکمیلی مدنظر شماست. پیشاپیش از پیگیری و همکاری صمیمانه‌تون کمال تشکر رو داریم."
            )
        else:
            subject = f"پیگیری پشتیبانی برنامه {self.app_title}"
            body = custom_details or f"سلام و احترام؛ لطفاً آخرین وضعیت بررسی برنامه {self.app_title} را اعلام فرمایید. با سپاس."

        return {"subject": subject, "body": body}

    def dispatch_dual_category_tickets(self, phase: str, custom_details: Optional[str] = None) -> Dict[str, Any]:
        """
        Create and persist LOCAL DRAFT ticket records for 2 strategic categories.

        IMPORTANT: This method does NOT send tickets to Myket and does NOT make any
        external HTTP request. Records are marked as LOCAL_DRAFT_NOT_SENT with
        external_delivery_verified=False.
        """
        content = self.generate_ticket_text(phase, custom_details)
        now_tehran = self.get_tehran_now_str()
        now_utc = datetime.now(timezone.utc).isoformat()

        ticket_records = []
        for cat in MYKET_TICKET_CATEGORIES:
            ticket_id = f"tkt_{phase.lower()}_{cat['id'].lower()}_{int(datetime.now(timezone.utc).timestamp())}"
            record = {
                "ticket_id": ticket_id,
                "phase": phase,
                "category_id": cat["id"],
                "category_title": cat["title_fa"],
                "subject": content["subject"],
                "body": content["body"],
                "package_name": self.package_name,
                "app_title": self.app_title,
                "status": "LOCAL_DRAFT_NOT_SENT",
                "external_delivery_verified": False,
                "delivery_note": LOCAL_DRAFT_NOTE,
                "sent_at_tehran": now_tehran,
                "sent_at_utc": now_utc,
            }
            ticket_records.append(record)
            logger.info(
                "[TICKET-DRAFT] Local draft created for phase=%s category=[%s]. %s",
                phase,
                cat["title_fa"],
                LOCAL_DRAFT_NOTE,
            )

        # Persist to state (local draft store only; no external delivery)
        state = get_mcp_state()
        existing_tickets = state.get("dispatched_tickets", [])
        existing_tickets.extend(ticket_records)
        state["dispatched_tickets"] = existing_tickets[-50:]
        state["last_ticket_phase"] = phase
        state["last_ticket_time_tehran"] = now_tehran
        state["last_ticket_content"] = content
        state["last_ticket_delivery_note"] = LOCAL_DRAFT_NOTE
        save_mcp_state(state)

        return {
            "status": "LOCAL_DRAFT_CREATED",
            "phase": phase,
            "draft_count": len(ticket_records),
            "external_delivery_verified": False,
            "delivery_note": LOCAL_DRAFT_NOTE,
            "tickets": ticket_records,
            "timestamp_tehran": now_tehran,
        }

    def evaluate_and_run_ticketing_watchdog(self, countdown_started_iso: Optional[str] = None) -> Dict[str, Any]:
        """
        Evaluates elapsed hours since countdown started and creates the appropriate milestone LOCAL DRAFT.
        - Hour 0: Phase 1 (Immediate)
        - Hour 60 (T - 12h before 72h): Phase 2
        - Hour 76 (T + 4h after 72h): Phase 3
        - Hour 92+ (Every 16h): Phase 4

        NOTE: No external Myket API call is made.
        """
        state = get_mcp_state()
        countdown_info = state.get("active_review_countdown", {})
        started_iso = countdown_started_iso or countdown_info.get("submitted_at_utc")

        if not started_iso:
            # If countdown not formally started, start now and draft Phase 1 locally
            logger.info("[TICKETING] No countdown found. Initializing Phase 1 local draft (no external send)...")
            res = self.dispatch_dual_category_tickets("PHASE_1_IMMEDIATE")
            return {"action": "DRAFTED_PHASE_1_LOCAL_ONLY", "details": res}

        try:
            started_dt = datetime.fromisoformat(started_iso.replace("Z", "+00:00"))
            elapsed_hours = (datetime.now(timezone.utc) - started_dt).total_seconds() / 3600.0
        except Exception:
            elapsed_hours = 0.0

        dispatched = state.get("dispatched_tickets", [])
        phases_sent = {t.get("phase") for t in dispatched}

        # 1. Phase 1 check (Hour 0)
        if "PHASE_1_IMMEDIATE" not in phases_sent:
            res = self.dispatch_dual_category_tickets("PHASE_1_IMMEDIATE")
            return {"action": "DRAFTED_PHASE_1_LOCAL_ONLY", "elapsed_hours": elapsed_hours, "details": res}

        # 2. Phase 2 check (Hour 60: 12h before 72h mark)
        if elapsed_hours >= 60.0 and "PHASE_2_BEFORE_72H" not in phases_sent:
            res = self.dispatch_dual_category_tickets("PHASE_2_BEFORE_72H")
            return {"action": "DRAFTED_PHASE_2_LOCAL_ONLY", "elapsed_hours": elapsed_hours, "details": res}

        # 3. Phase 3 check (Hour 76: 4h after 72h mark)
        if elapsed_hours >= 76.0 and "PHASE_3_AFTER_72H" not in phases_sent:
            res = self.dispatch_dual_category_tickets("PHASE_3_AFTER_72H")
            return {"action": "DRAFTED_PHASE_3_LOCAL_ONLY", "elapsed_hours": elapsed_hours, "details": res}

        # 4. Phase 4 check (Every 16h after Hour 76)
        if elapsed_hours >= 92.0:
            last_p4_time = None
            for t in reversed(dispatched):
                if t.get("phase") == "PHASE_4_PERIODIC_16H":
                    try:
                        last_p4_time = datetime.fromisoformat(t.get("sent_at_utc", "").replace("Z", "+00:00"))
                        break
                    except Exception:
                        pass

            should_send_p4 = False
            if not last_p4_time:
                should_send_p4 = True
            else:
                p4_elapsed = (datetime.now(timezone.utc) - last_p4_time).total_seconds() / 3600.0
                if p4_elapsed >= 16.0:
                    should_send_p4 = True

            if should_send_p4:
                res = self.dispatch_dual_category_tickets("PHASE_4_PERIODIC_16H")
                return {"action": "DRAFTED_PHASE_4_LOCAL_ONLY", "elapsed_hours": elapsed_hours, "details": res}

        return {
            "action": "WAITING_NEXT_MILESTONE",
            "elapsed_hours": round(elapsed_hours, 2),
            "next_milestone": "Hour 60 (T-12h)" if elapsed_hours < 60 else ("Hour 76 (T+4h)" if elapsed_hours < 76 else "Next 16h Interval"),
        }


ticket_manager = MyketAutonomousTicketManager()
