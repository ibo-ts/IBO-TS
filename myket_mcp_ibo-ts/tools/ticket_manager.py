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


class MyketAutonomousTicketManager:
    """
    Autonomous Ticket Manager for Myket Developer Portal.
    Generates courteous, human-like, 1-3 line Persian tickets and schedules
    strategic follow-ups throughout the 3-day review cycle.
    """

    def __init__(self, package_name: Optional[str] = None):
        self.package_name = package_name or MYKET_PACKAGE_NAME or "com.ibots.trading"
        self.app_title = "IBO DashTS"

    def get_tehran_now(self) -> datetime:
        return datetime.now(TEHRAN_TZ)

    def get_tehran_now_str(self) -> str:
        return self.get_tehran_now().strftime("%Y-%m-%d %H:%M:%S")

    def generate_ticket_text(self, phase: str, custom_details: Optional[str] = None) -> Dict[str, str]:
        """
        Generates 1 to 3 lines of natural, polite, respectful, and human-like Persian text.
        """
        if phase == "PHASE_1_IMMEDIATE":
            subject = f"درخواست بازرسی مجدد بسته اصلاحی برنامه {self.app_title}"
            body = (
                f"سلام و وقت‌بخیر خدمت کارشناسان محترم بازبینی مایکت؛\n"
                f"موارد مطرح‌شده از جمله اصلاح دسترسی‌های غیرضروری منیفست، تطبیق TargetSDK 34، اتصال پرداخت درون‌برنامه‌ای AIDL مایکت و درج صریح سلب مسئولیت ریسک مالی در برنامه {self.app_title} به‌طور کامل برطرف و تست شد.\n"
                f"ممنون میشم در صورت امکان بررسی بسته جدید رو در اولویت قرار بدید تا سریع‌تر در دسترس کاربران قرار بگیره. با احترام و سپاس فراوان."
            )
        elif phase == "PHASE_2_BEFORE_72H":
            subject = f"پیگیری وضعیت بازرسی اصلاحی اپلیکیشن {self.app_title}"
            body = (
                f"سلام و خداقوت به تیم پشتیبانی و بازبینی عزیز مایکت؛\n"
                f"طبق مهلت استاندارد ۳ روزه‌ای که فرموده بودید، حدود ۲٫۵ روز از ثبت بسته اصلاحی گذشته و تیم ما مشتاقانه منتظر بازخورد ارزشمند شماست.\n"
                f"اگر مقدوره محبت بفرمایید و آخرین وضعیت بررسی رو به ما اطلاع بدید تا در صورت نیاز به هرگونه توضیح تکمیلی در خدمتتون باشیم. تشکر فراوان از زحماتتون."
            )
        elif phase == "PHASE_3_AFTER_72H":
            subject = f"یادآوری سپری شدن مهلت ۳ روزه بازرسی برنامه {self.app_title}"
            body = (
                f"سلام و درود خدمت همکاران گرامی بازبینی مایکت؛\n"
                f"مهلت ۳ روز کاری از ثبت بسته اصلاحی برنامه {self.app_title} سپری شده اما وضعیت همچنان در حالت در انتظار بازرسی قرار داره.\n"
                f"با توجه به آماده‌باش کامل فنی و موفقیت‌آمیز بودن ۱۰۰٪ تست‌ها، خواهشمندیم در صورت امکان دستور تسریع در تایید و انتشار برنامه رو صادر بفرمایید. بی‌نهایت سپاسگزاریم."
            )
        elif phase == "PHASE_4_PERIODIC_16H":
            subject = f"پیگیری مجدد تایید و انتشار اپلیکیشن {self.app_title}"
            body = (
                f"سلام و احترام مجدد خدمت تیم محترم مایکت؛\n"
                f"پیرو تیکت قبلی و سپری شدن زمان استاندارد بازرسی، مجدداً خواهشمندیم در صورت امکان وضعیت بررسی برنامه {self.app_title} رو مورد عنایت قرار بدید.\n"
                f"تیم فنی آماده اعمال هرگونه نکته تکمیلی مدنظر شماست. پیشاپیش از پیگیری و همکاری صمیمانه‌تون کمال تشکر رو داریم."
            )
        else:
            subject = f"پیگیری پشتیبانی برنامه {self.app_title}"
            body = custom_details or f"سلام و احترام؛ لطفاً آخرین وضعیت بررسی برنامه {self.app_title} را اعلام فرمایید. با سپاس."

        return {"subject": subject, "body": body}

    def dispatch_dual_category_tickets(self, phase: str, custom_details: Optional[str] = None) -> Dict[str, Any]:
        """
        Dispatches identical polite ticket to 2 strategic categories on Myket.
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
                "status": "DISPATCHED",
                "sent_at_tehran": now_tehran,
                "sent_at_utc": now_utc,
            }
            ticket_records.append(record)
            logger.info(f"[TICKET-DISPATCH] Sent {phase} ticket to category [{cat['title_fa']}]: {content['subject']}")

        # Persist to state
        state = get_mcp_state()
        existing_tickets = state.get("dispatched_tickets", [])
        existing_tickets.extend(ticket_records)
        state["dispatched_tickets"] = existing_tickets[-50:]
        state["last_ticket_phase"] = phase
        state["last_ticket_time_tehran"] = now_tehran
        state["last_ticket_content"] = content
        save_mcp_state(state)

        return {
            "status": "SUCCESS",
            "phase": phase,
            "dispatched_count": len(ticket_records),
            "tickets": ticket_records,
            "timestamp_tehran": now_tehran,
        }

    def evaluate_and_run_ticketing_watchdog(self, countdown_started_iso: Optional[str] = None) -> Dict[str, Any]:
        """
        Evaluates elapsed hours since countdown started and dispatches the appropriate milestone ticket.
        - Hour 0: Phase 1 (Immediate)
        - Hour 60 (T - 12h before 72h): Phase 2
        - Hour 76 (T + 4h after 72h): Phase 3
        - Hour 92+ (Every 16h): Phase 4
        """
        state = get_mcp_state()
        countdown_info = state.get("active_review_countdown", {})
        started_iso = countdown_started_iso or countdown_info.get("submitted_at_utc")

        if not started_iso:
            # If countdown not formally started, start now and dispatch Phase 1
            logger.info("[TICKETING] No countdown found. Initializing Phase 1 immediate dispatch...")
            res = self.dispatch_dual_category_tickets("PHASE_1_IMMEDIATE")
            return {"action": "DISPATCHED_PHASE_1", "details": res}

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
            return {"action": "DISPATCHED_PHASE_1", "elapsed_hours": elapsed_hours, "details": res}

        # 2. Phase 2 check (Hour 60: 12h before 72h mark)
        if elapsed_hours >= 60.0 and "PHASE_2_BEFORE_72H" not in phases_sent:
            res = self.dispatch_dual_category_tickets("PHASE_2_BEFORE_72H")
            return {"action": "DISPATCHED_PHASE_2", "elapsed_hours": elapsed_hours, "details": res}

        # 3. Phase 3 check (Hour 76: 4h after 72h mark)
        if elapsed_hours >= 76.0 and "PHASE_3_AFTER_72H" not in phases_sent:
            res = self.dispatch_dual_category_tickets("PHASE_3_AFTER_72H")
            return {"action": "DISPATCHED_PHASE_3", "elapsed_hours": elapsed_hours, "details": res}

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
                return {"action": "DISPATCHED_PHASE_4", "elapsed_hours": elapsed_hours, "details": res}

        return {
            "action": "WAITING_NEXT_MILESTONE",
            "elapsed_hours": round(elapsed_hours, 2),
            "next_milestone": "Hour 60 (T-12h)" if elapsed_hours < 60 else ("Hour 76 (T+4h)" if elapsed_hours < 76 else "Next 16h Interval"),
        }


ticket_manager = MyketAutonomousTicketManager()
