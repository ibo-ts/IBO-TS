# -*- coding: utf-8 -*-

with open("backend/api/routes/telegram_routes.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Update imports
import_target = "from core.vault.models import (\n    Subscription, TelegramLink, TelegramLinkCode, TelegramLoginSession, get_utc_now, ensure_aware,\n)"
import_replacement = "from core.vault.models import (\n    Subscription, TelegramLink, TelegramLinkCode, TelegramLoginSession, SupportMessage, EmailOtp, get_utc_now, ensure_aware,\n)"
assert import_target in code, "import_target not found"
code = code.replace(import_target, import_replacement, 1)

# 2. Add admin handlers before telegram_webhook
admin_handlers_code = r'''
ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "8952731444").strip()

def _admin_navbar_markup() -> Dict[str, Any]:
    return {
        "keyboard": [
            [{"text": "📬 صندوق تیکت‌ها و پیام‌ها"}, {"text": "🔑 آخرین کدهای تأیید ۶ رقمی"}],
            [{"text": "✉️ ارسال ایمیل رسمی"}, {"text": "🌐 وضعیت هاست ایمیل و کلودفلر"}],
            [{"text": "📊 گزارش وضعیت سرور"}, {"text": "🎧 تست پیام‌رسان هوشمند"}]
        ],
        "resize_keyboard": True,
        "is_persistent": True
    }

async def _handle_admin_message(db: AsyncSession, msg: Dict[str, Any], text: str) -> bool:
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    if chat_id != ADMIN_CHAT_ID:
        return False

    clean_text = text.strip()
    cmd, _, payload = clean_text.partition(" ")
    cmd = cmd.split("@")[0].lower()

    if clean_text in ("📬 صندوق تیکت‌ها و پیام‌ها", "/tickets"):
        res = await db.execute(select(SupportMessage).order_by(SupportMessage.id.desc()).limit(5))
        tickets = res.scalars().all()
        if not tickets:
            await _send(chat_id, "📬 هیچ پیام یا تیکت پشتیبانی جدیدی در سامانه یافت نشد.", _admin_navbar_markup())
            return True
        lines = ["📬 <b>آخرین پیام‌ها و تیکت‌های پشتیبانی کاربران:</b>\n"]
        for t in tickets:
            status_icon = "🟢 پاسخ داده شد" if t.status == "replied" else "🔴 در انتظار پاسخ"
            lines.append(
                f"📌 <b>تیکت #{t.id}</b> | {status_icon}\n"
                f"👤 <b>فرستنده:</b> {_html.escape(t.sender_name or 'کاربر')}\n"
                f"📧 <b>ایمیل:</b> <code>{_html.escape(t.sender_email)}</code>\n"
                f"📝 <b>موضوع:</b> {_html.escape(t.subject)}\n"
                f"💬 <b>پیام:</b> {_html.escape(t.message[:120])}...\n"
                f"✍️ <i>پاسخ با دستور:</i> <code>/reply {t.id} متن پاسخ</code>\n"
            )
        await _send(chat_id, "\n".join(lines), _admin_navbar_markup())
        return True

    elif clean_text in ("🔑 آخرین کدهای تأیید ۶ رقمی", "/otps"):
        res = await db.execute(select(EmailOtp).order_by(EmailOtp.id.desc()).limit(5))
        otps = res.scalars().all()
        if not otps:
            await _send(chat_id, "🔑 هیچ کد تأیید اخیری در پایگاه داده ثبت نشده است.", _admin_navbar_markup())
            return True
        lines = ["🔑 <b>آخرین کدهای تأیید ۶ رقمی صادر شده:</b>\n"]
        for o in otps:
            st = "تأییدشده" if o.is_verified else "در انتظار مصرف"
            lines.append(
                f"📧 <b>ایمیل:</b> <code>{_html.escape(o.email)}</code>\n"
                f"🔢 <b>کد:</b> <code>{o.code}</code> | وضعیت: {st}\n"
                f"⏰ <b>تاریخ:</b> {str(o.created_at)[:19]}\n"
            )
        await _send(chat_id, "\n".join(lines), _admin_navbar_markup())
        return True

    elif clean_text in ("✉️ ارسال ایمیل رسمی", "/sendmail_help"):
        guide = (
            "✉️ <b>ارسال ایمیل رسمی با دامنه ibo-ts.com</b>\n\n"
            "شما می‌توانید بدون خروج از تلگرام، مستقیماً به هر کاربری ایمیل رسمی ارسال فرمایید:\n\n"
            "فرمت دستور:\n"
            "<code>/sendmail user@example.com | موضوع ایمیل | متن پیام رسمی</code>\n\n"
            "نمونه:\n"
            "<code>/sendmail user@gmail.com | پاسخ درخواست VIP | حساب کاربری شما با موفقیت به پلن حرفه‌ای ارتقا یافت.</code>"
        )
        await _send(chat_id, guide, _admin_navbar_markup())
        return True

    elif cmd == "/sendmail":
        parts = [p.strip() for p in payload.split("|")]
        if len(parts) < 3 or "@" not in parts[0]:
            await _send(
                chat_id,
                "⚠️ فرمت ارسال نامعتبر است.\nلطفاً به این صورت ارسال فرمایید:\n<code>/sendmail user@example.com | موضوع | متن</code>",
                _admin_navbar_markup()
            )
            return True
        target_email, subject, body = parts[0], parts[1], parts[2]
        from core.email_service import send_system_email
        html_body = f"""<div dir="rtl" style="font-family:Tahoma,sans-serif;line-height:1.8;padding:20px;background:#f8fafc;border-radius:10px;">
          <h3 style="color:#4f46e5;">پیام رسمی از سامانه IBO-TS</h3>
          <p style="white-space:pre-wrap;">{_html.escape(body)}</p>
          <hr style="border:none;border-top:1px solid #e2e8f0;margin:16px 0;">
          <p style="font-size:12px;color:#64748b;">تیم مدیریت و پشتیبانی IBO-TS · <a href="https://ibo-ts.com">ibo-ts.com</a></p>
        </div>"""
        sent = send_system_email(target_email, subject, body, html_body, from_address="info@ibo-ts.com")
        if sent:
            await _send(chat_id, f"✅ ایمیل رسمی با موفقیت به <code>{target_email}</code> ارسال گردید.", _admin_navbar_markup())
        else:
            await _send(chat_id, f"⚠️ ارسال ایمیل به <code>{target_email}</code> با خطا مواجه شد یا سرور SMTP تنظیم نشده است.", _admin_navbar_markup())
        return True

    elif cmd == "/reply":
        parts = payload.strip().split(" ", 1)
        if len(parts) < 2 or not parts[0].isdigit():
            await _send(chat_id, "⚠️ فرمت معتبر: <code>/reply شماره_تیکت متن_پاسخ</code>", _admin_navbar_markup())
            return True
        ticket_id = int(parts[0])
        reply_body = parts[1].strip()
        res = await db.execute(select(SupportMessage).where(SupportMessage.id == ticket_id))
        ticket = res.scalar_one_or_none()
        if not ticket:
            await _send(chat_id, f"❌ تیکتی با شماره #{ticket_id} یافت نشد.", _admin_navbar_markup())
            return True
        ticket.status = "replied"
        ticket.reply_text = reply_body
        await db.commit()

        from core.auth_utils import send_support_reply_email
        send_support_reply_email(ticket.sender_email, ticket.subject, reply_body)
        await _send(
            chat_id,
            f"✅ پاسخ تیکت #{ticket_id} با موفقیت در سیستم ثبت و به ایمیل <code>{ticket.sender_email}</code> ارسال شد.",
            _admin_navbar_markup()
        )
        return True

    elif clean_text in ("🌐 وضعیت هاست ایمیل و کلودفلر", "/email_status"):
        smtp_configured = bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_USER"))
        status_text = (
            "🌐 <b>وضعیت سیستم یکپارچه ایمیل و کلودفلر IBO-TS</b>\n\n"
            "📨 <b>دامنه رسمی:</b> ibo-ts.com\n\n"
            "📬 <b>روتینگ دریافت ایمیل در کلودفلر:</b>\n"
            "تمامی پیام‌های دریافتی از کاربران به آدرس‌های زیر بلافاصله به جیمیل شخصی شما منتقل می‌شوند:\n"
            "• info@ibo-ts.com\n"
            "• support@ibo-ts.com\n"
            "• admin@ibo-ts.com\n"
            "• inbox@ibo-ts.com\n"
            "• welcome@ibo-ts.com\n"
            "• *@ibo-ts.com (تمام پیشوندهای دلخواه)\n\n"
            "🎯 <b>مقصد انتقال خودکار:</b>\n"
            "<code>iran.coin0916@gmail.com</code>\n\n"
            "⚙️ <b>وضعیت ارسال خروجی SMTP:</b>\n"
            f"{'فعال و متصل' if smtp_configured else 'در انتظار درج پسورد اختصاصی جیمیل یا رله'}\n\n"
            "📱 <b>پیام‌رسان متصل:</b> تلگرام ادمین با شناسه ۸۹۵۲۷۳۱۴۴۴ به صورت لحظه‌ای متصل است."
        )
        await _send(chat_id, status_text, _admin_navbar_markup())
        return True

    elif clean_text in ("📊 گزارش وضعیت سرور", "/stats"):
        from api.routes.auth_routes import User
        user_cnt = (await db.execute(select(User))).scalars().all()
        sub_cnt = (await db.execute(select(Subscription).where(Subscription.payment_status == 'active'))).scalars().all()
        stats_text = (
            "📊 <b>گزارش وضعیت لحظه‌ای سامانه IBO-TS</b>\n\n"
            f"👥 <b>تعداد کل کاربران ثبت‌شده:</b> {len(user_cnt)}\n"
            f"💎 <b>تعداد اشتراک‌های فعال:</b> {len(sub_cnt)}\n"
            f"🤖 <b>ربات سیگنال‌دهی تلگرام:</b> فعال\n"
            f"🛡 <b>دروازه امنیتی دی‌ان‌اس:</b> کلودفلر فعال\n"
            f"⏰ <b>زمان هماهنگ سرور UTC:</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}"
        )
        await _send(chat_id, stats_text, _admin_navbar_markup())
        return True

    elif clean_text in ("🎧 تست پیام‌رسان هوشمند", "/test_messenger"):
        await _send(
            chat_id,
            "✅ <b>پیام‌رسان هوشمند مدیریت کاملاً آنلاین و فعال است.</b>\n"
            "تمام کدهای ۶ رقمی و پیام‌های ارسالی کاربران به صورت آنی در این پنجره نمایش داده خواهند شد.",
            _admin_navbar_markup()
        )
        return True

    elif cmd in ("/admin", "/menu") or (cmd == "/start" and not payload):
        await _send(
            chat_id,
            "🎛 <b>منوی مدیریت و پیام‌رسان هوشمند IBO-TS</b>\n\n"
            "به پنل کنترل خوش آمدید. از دکمه‌های ناوبری زیر برای مدیریت تیکت‌ها، مشاهده کدهای ۶ رقمی و ارسال ایمیل استفاده فرمایید.",
            _admin_navbar_markup()
        )
        return True

    return False
'''

webhook_target = "@router.post(\"/webhook\")"
assert webhook_target in code, "webhook_target not found"
code = code.replace(webhook_target, admin_handlers_code + "\n" + webhook_target, 1)

# 3. Hook _handle_admin_message inside telegram_webhook
hook_target = """        text = str(msg.get("text") or "").strip()
        cmd, _, payload = text.partition(" ")
        cmd = cmd.split("@")[0].lower()"""

hook_replacement = """        text = str(msg.get("text") or "").strip()
        if await _handle_admin_message(db, msg, text):
            return {"ok": True}
        cmd, _, payload = text.partition(" ")
        cmd = cmd.split("@")[0].lower()"""

assert hook_target in code, "hook_target not found"
code = code.replace(hook_target, hook_replacement, 1)

with open("backend/api/routes/telegram_routes.py", "w", encoding="utf-8") as f:
    f.write(code)

print("telegram_routes.py updated successfully!")
