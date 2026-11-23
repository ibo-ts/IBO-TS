# دستور 09 — تست خودکار و CI قابل اعتماد

لایه‌های تست:
1. Static: Syntax، Import، Lint، Type و Schema.
2. Unit: امتیاز، Quorum، Registry، State machine و Archive.
3. Integration: Registry تا Runtime، Dispatch تا Session، Event تا Kanban.
4. Contract: Schema پیام، ابزار و API.
5. Security: Permission denial، Secret masking و path containment.
6. Failure: timeout، crash، retry، قطع ارتباط و داده ناقص.
7. End-to-end: یک Task بی‌خطر در محیط آزمایشی از ایجاد تا Review و Verified.
8. Regression: حفظ رفتار موجود IBO-TS.

قواعد:
- هیچ تستی سفارش، پرداخت، انتقال وجه یا تغییر حساب واقعی انجام ندهد.
- Mock/Sandbox را با Production اشتباه نگیر.
- هر تست ورودی، انتظار، نتیجه واقعی، مدت، نسخه و Exit Code داشته باشد.
- Skip پاس محسوب نمی‌شود.
- Failهای موجود را مخفی یا با حذف تست رفع نکن.
- نتیجه CI به Commit SHA دقیق متصل باشد.
- Coverage عددی به‌تنهایی اثبات کیفیت نیست.

خروجی: Test Plan، تست‌ها، گزارش CI، ماتریس پوشش و فهرست Blocked/Skipped.

- [ ] Unit و Integration برای مسیرهای حیاتی وجود دارد.
- [ ] Failهای قبلی بازتولید یا مستدل رد شده‌اند.
- [ ] هیچ تستی به حساب مالی واقعی متصل نیست.
- [ ] CI به SHA دقیق پیوند دارد.
- [ ] Skip به‌عنوان Pass گزارش نشده.