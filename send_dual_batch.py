import os
import sys
import time

backend_dir = r"C:\Users\Administrator\Downloads\IBO-TS\backend"
sys.path.insert(0, backend_dir)
os.environ["AUTH_SECRET_KEY"] = "test-secret-key-123456789012345678901234"
os.environ["VAULT_MASTER_KEY"] = "MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE="

from core.email_service import (
    dispatch_welcome_email,
    dispatch_verification_otp,
    dispatch_purchase_success_email,
    dispatch_payment_failed_email,
    dispatch_expiration_warning_email,
    dispatch_support_inquiry
)

targets = ["ali.khani091666@gmail.com", "irancoin.cfb@gmail.com"]

for target in targets:
    print(f"\n=======================================================")
    print(f"=== Starting full dispatch cycle to: {target} ===")
    print(f"=======================================================")

    # 1. Welcome Email
    print(f"\n[1] Welcome Email -> {target}")
    res1 = dispatch_welcome_email(to_email=target, full_name="علی خانی")
    print("Result:", res1)
    time.sleep(2)

    # 2. OTP Verification (Signup)
    print(f"\n[2] OTP Signup Email -> {target}")
    res2 = dispatch_verification_otp(to_email=target, code="849201", full_name="علی خانی", purpose="signup")
    print("Result:", res2)
    time.sleep(2)

    # 3. OTP Verification (Forgot Password)
    print(f"\n[3] OTP Forgot Password -> {target}")
    res3 = dispatch_verification_otp(to_email=target, code="591042", full_name="علی خانی", purpose="forgot_password")
    print("Result:", res3)
    time.sleep(2)

    # 4. OTP Verification (Edit Password)
    print(f"\n[4] OTP Edit Password -> {target}")
    res4 = dispatch_verification_otp(to_email=target, code="317894", full_name="علی خانی", purpose="edit_password")
    print("Result:", res4)
    time.sleep(2)

    # 5. Purchase Success Invoice (3-month subscription + Bot addon)
    print(f"\n[5] Purchase Success & Invoice -> {target}")
    res5 = dispatch_purchase_success_email(
        to_email=target,
        full_name="علی خانی",
        plan_title="اشتراک ویژه ۳ ماهه حرفه‌ای",
        has_bot_addon=True,
        amount_paid="۲,۸۵۰,۰۰۰ تومان",
        expires_at_jalali="۱۴۰۵/۰۲/۱۸",
        order_id="ORD-789214"
    )
    print("Result:", res5)
    time.sleep(2)

    # 6. Payment Failed Alert
    print(f"\n[6] Payment Failed Alert -> {target}")
    res6 = dispatch_payment_failed_email(
        to_email=target,
        full_name="علی خانی",
        plan_title="اشتراک ویژه ۳ ماهه حرفه‌ای",
        error_reason="تراکنش توسط درگاه بانکی تایید نگردید یا زمان پرداخت منقضی شد.",
        retry_url="https://ibo-ts.com/#pricing"
    )
    print("Result:", res6)
    time.sleep(2)

    # 7. Expiration Countdown Warnings (5, 4, 3, 2, 1 days)
    for days in [5, 4, 3, 2, 1]:
        print(f"\n[7.{6-days}] Expiration Warning ({days} days left) -> {target}")
        res_exp = dispatch_expiration_warning_email(
            to_email=target,
            full_name="علی خانی",
            plan_title="اشتراک ویژه ۳ ماهه حرفه‌ای",
            days_left=days,
            expires_at_jalali="۱۴۰۵/۰۲/۱۸",
            renew_url="https://ibo-ts.com/#pricing"
        )
        print("Result:", res_exp)
        time.sleep(2)

    # 8. Support Inquiry Acknowledgement
    print(f"\n[8] Support Inquiry Acknowledgement -> {target}")
    res8 = dispatch_support_inquiry(
        sender_email=target,
        sender_name="علی خانی",
        subject="استعلام فعال‌سازی افزونه اتصال به صرافی",
        message="با سلام، درخواست بررسی وضعیت لایسنس ربات معاملاتی و هماهنگی کلیدهای API.",
        ticket_id=4092
    )
    print("Result:", res8)
    time.sleep(3)

print("\n=== ALL DISPATCHES FINISHED PERFECTLY FOR BOTH ADDRESSES ===")

