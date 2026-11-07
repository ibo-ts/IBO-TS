import os, sys
from dotenv import load_dotenv

env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend', '.env'))
load_dotenv(env_path)
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

import asyncio
from core.vault.database import init_db, async_session
from core.vault.models import OutboundEmailLog
from core.email_service import (
    dispatch_welcome_email,
    dispatch_verification_otp,
    dispatch_purchase_success_email,
    dispatch_payment_failed_email,
    dispatch_expiration_warning_email,
    dispatch_support_inquiry
)

async def test_email_system():
    await init_db()
    test_user_email = "alikhani091666@gmail.com"
    test_user_name = "Ali Khani"

    print("Testing 1: Welcome Onboarding Email...")
    assert dispatch_welcome_email(test_user_email, test_user_name) is True

    print("Testing 2: 6-Digit OTP Email (Signup)...")
    assert dispatch_verification_otp(test_user_email, "849201", test_user_name, purpose="signup") is True

    print("Testing 3: 6-Digit OTP Email (Forgot Password)...")
    assert dispatch_verification_otp(test_user_email, "591042", test_user_name, purpose="forgot_password") is True

    print("Testing 4: 6-Digit OTP Email (Edit Password)...")
    assert dispatch_verification_otp(test_user_email, "317894", test_user_name, purpose="edit_password") is True

    print("Testing 5: Purchase Success & Invoice Email (3m Plan + Bot)...")
    assert dispatch_purchase_success_email(
        to_email=test_user_email,
        full_name=test_user_name,
        plan_title="اشتراک ۳ ماهه ویژه با ربات تریدر هوشمند",
        has_bot_addon=True,
        amount_paid="119.0 USDT",
        expires_at_jalali="۱۵ بهمن ۱۴۰۵",
        order_id="ORD-789214"
    ) is True

    print("Testing 6: Payment Failed Guidance Email...")
    assert dispatch_payment_failed_email(
        to_email=test_user_email,
        full_name=test_user_name,
        plan_title="اشتراک ۱ ماهه طلایی",
        error_reason="تراکنش شبکه در بازه زمانی تعیین‌شده دریافت نگردید یا کارمزد کسر شده کمتر از سقف فاکتور است."
    ) is True

    print("Testing 7: Expiration Warning Emails (5, 4, 3, 2, 1 Days)...")
    for d in [5, 4, 3, 2, 1]:
        assert dispatch_expiration_warning_email(
            to_email=test_user_email,
            full_name=test_user_name,
            plan_title="اشتراک ۳ ماهه ویژه",
            days_left=d,
            expires_at_jalali="۱۵ بهمن ۱۴۰۵"
        ) is True

    print("Testing 8: Support Inquiry Acknowledgement Email...")
    assert dispatch_support_inquiry(
        sender_email=test_user_email,
        sender_name=test_user_name,
        subject="پرسش در مورد اتصال کلیدهای صرافی نوبیتکس و بایننس",
        message="سلام، نحوه فعال‌سازی ترید دوطرفه روی اکانت چگونه است؟",
        ticket_id=1048
    ) is True

    print("ALL 8 EMAIL AUTOMATION SCENARIOS DISPATCHED SUCCESSFULLY!")

if __name__ == "__main__":
    asyncio.run(test_email_system())

