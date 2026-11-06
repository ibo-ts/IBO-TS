import os, sys
from dotenv import load_dotenv

env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend', '.env'))
load_dotenv(env_path)
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from core.email_service import send_via_brevo_api

res = send_via_brevo_api(
    to_email="alikhani091666@gmail.com",
    subject="تست آزمایشی سیستم ایمیل رسمی IBO-TS",
    plain_text="این یک ایمیل تستی جهت بررسی وضعیت ارسال از طریق سرویس رسمی IBO-TS است.",
    html_text="<p dir='rtl'>این یک ایمیل تستی است.</p>",
    from_name="IBO-TS Official",
    from_email="auth@ibo-ts.com"
)
print("Brevo send test result:", res)

