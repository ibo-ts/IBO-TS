# -*- coding: utf-8 -*-
"""Populates the IBO-TS Kanban board with all specialist squad tasks."""
import subprocess
import sys
import shutil

HERMES_BIN = shutil.which("hermes") or r"C:\Users\Administrator\AppData\Local\hermes\bin\hermes.exe"

TASKS = [
    # Historical / Verified Done Tasks
    {
        "title": "[توسعه و پایداری] ممیزی و بازسازی ابزارهای نامطمئن chief_inspector و archive_manager",
        "assignee": "chief-inspector",
        "body": "جایگزینی مقادیر ساختگی با متدهای تجربی، برقراری کوئوروم ۴ نفره شورا و حفاظت از داده‌های اسکنر.",
        "status": "done"
    },
    {
        "title": "[جهش به سمت بهتر شدن] یکپارچه‌سازی رجیستری ۱۴ ایجنت و استاندارد پکیج سه‌فایلی",
        "assignee": "qa-lead",
        "body": "یکپارچه‌سازی رجیستری ۱۴ ایجنت با پکیج‌های README، SYSTEM_PROMPT و agent.json و پوشش ۱۰۰٪ تست‌ها.",
        "status": "done"
    },
    {
        "title": "[امنیت و حاکمیت] استقرار گیت‌وی مخفی داشبورد بر روی دامنه ایران با تایید هویت HTTP Basic",
        "assignee": "devops-sre",
        "body": "پروکسی پورت ۹۱۱۹ روی ibo-ts.ir/admin با احراز هویت alikhani0916 و عدم نشت URL در کلاینت یا robots.txt.",
        "status": "done"
    },
    {
        "title": "[جهش به سمت بهتر شدن] یکپارچه‌سازی فول‌آپشن پروتکل اندازه‌گیری سرور GA4 و مانیتورینگ خزنده‌های هوش مصنوعی (GEO/AEO)",
        "assignee": "strategic-planner",
        "body": "پیاده‌سازی ماژول سرور-ساید GA4 Measurement Protocol با سکرت‌های اختصاصی هر دو دامنه (G-VSQ9QVPZ1B و G-XE3NG3M502)، تایید اعتبار ۱۰۰٪ بدون خطا در دیباگ اندپوینت گوگل و پایش بی‌درنگ خزنده‌های AI.",
        "status": "done"
    },
    {
        "title": "[بهینه‌سازی سیستم] بهینه‌سازی موتورهای مولد (GEO) و پاسخ‌های مستقیم (AEO) برای استناددهی Perplexity و ChatGPT",
        "assignee": "strategic-planner",
        "body": "ارتقای گراف داده‌های ساختاریافته Schema.org JSON-LD، پاسخ‌های مستقیم با چگالی بالا (Direct Facts) برای ۱۸ صرافی، نسبت شارپ ۱۲.۸۲ و کمیسیون ۱۵٪ آنی تتر جهت حداکثر استناد در موتورهای هوش مصنوعی.",
        "status": "ready"
    },
    {
        "title": "[توسعه و پایداری] موتور ایده‌پردازی هوشمند افزایش ترافیک ارگانیک، صفحات تبادل و ارتقای سئوی محتوایی",
        "assignee": "strategic-planner",
        "body": "طراحی کمپین‌های ترافیک ارگانیک، ایجاد صفحات اختصاصی تبادل صرافی‌ها (برنامه‌ریزی سئو برای نوبیتکس، بایننس، والکس و...) و استراتژی ویروسی همکاری در فروش ۱۵٪ بدون نیاز به خرید اشتراک.",
        "status": "ready"
    },
    # Active Operational Ready Tasks
    {
        "title": "[توسعه و پایداری] سامانه سوئیچ هوشمند و مانیتورینگ مصرف سهمیه Resend در دو دامنه ibo-ts.com و ibo-ts.ir",
        "assignee": "backend-engineer",
        "body": "پیاده‌سازی سوئیچ خودکار در ۹۰٪ سهمیه روزانه، آلارم تلگرامی تخلیه سریع و ایزولاسیون مطلق زبان و دامنه.",
        "status": "ready"
    },
    {
        "title": "[بهینه‌سازی سیستم] دیمون گزارش ساعتی تلگرام (Hourly Pulse) با آمارهای تفکیکی و درصدی",
        "assignee": "backend-engineer",
        "body": "ارسال پالس خودکار هر ۱ ساعت به تلگرام ادمین با جزئیات درصدی مصرف ایمیل، سلامت دیتابیس و وضعیت اسکنر.",
        "status": "ready"
    },
    {
        "title": "[جهش به سمت بهتر شدن] پایپ‌لاین آزمون دیباگر ۵ سطحی (5x Hardcore) و شبیه‌سازی تست‌های پرفشار",
        "assignee": "qa-lead",
        "body": "پیاده‌سازی زنجیره تست Level 1 (سینتکس) تا Level 5x (شبیه‌سازی انفجار مصرف سهمیه و ارسال آلارم تلگرام).",
        "status": "ready"
    },
    {
        "title": "[بهینه‌سازی سیستم] ارتقای استراتژی‌های اسکنر و فیلتر سیگنال‌های واگرایی چندتایم‌فریمی",
        "assignee": "scanner-engineer",
        "body": "پایش ۱۳۱,۷۰۰ رویداد ثبت‌شده، کاهش تاخیر محاسبات اندیکاتورها و تحلیل همگرایی-واگرایی مومنتوم.",
        "status": "ready"
    },
    {
        "title": "[توسعه و پایداری] بهینه‌سازی ژورنالینگ WAL دیتابیس والت، امنیت کلیدها و چک‌پوینت دوره‌ای",
        "assignee": "database-engineer",
        "body": "پایش مستمر حجم vault.db، بهینه‌سازی تراکنش‌های امن و نگهداری کلیدهای رمزنگاری با استاندارد AES-256.",
        "status": "ready"
    },
    {
        "title": "[ارتقای زیرساخت] پایش دائمی سلامت حافظه، پورت‌های سرویس و واچ‌داگ‌های سرور",
        "assignee": "devops-sre",
        "body": "نظارت بر مصرف رم پروسس‌های نود و پایتون، واچ‌داگ کیپ‌الایو و خودترمیمی خودکار در صورت نشت حافظه.",
        "status": "ready"
    },
    {
        "title": "[ارتقای زیرساخت] بازرسی خودکار AST ایزولاسیون دامنه‌ها و ساختار دوزبانه قالب‌های ایمیل",
        "assignee": "domain-isolation-auditor",
        "body": "اسکن دائمی کدها جهت تضمین عدم تداخل کلیدهای RESEND_API_KEY_IR و RESEND_API_KEY_COM و فونت‌های RTL/LTR.",
        "status": "ready"
    },
    {
        "title": "[امنیت و حاکمیت] ممیزی محرمانگی کلیدها، عدم نشت سکرت‌ها و اعمال اصل حداقل دسترسی",
        "assignee": "security-auditor",
        "body": "پایش صفر-نشت برای کلیه فایل‌های گیت، توکن‌های بات تلگرام، متغیرهای محیطی و عدم افشای سکرت‌ها.",
        "status": "ready"
    },
    {
        "title": "[حرکت مثبت] هماهنگی انتشار و اتوماسیون بیلد ریلیز کلاینت‌های وب و وب‌ویو",
        "assignee": "edge-release-manager",
        "body": "اتوماسیون بیلد ریلیز کلاینت‌ها، هماهنگی کلودفلر و اطمینان از صحت کش‌باستینگ فایل‌های استاتیک.",
        "status": "ready"
    },
    {
        "title": "[توسعه و پایداری] بایگانی امن دوره‌ای و پکیجینگ رمزنگاری‌شده تاریخچه و دیتابیس",
        "assignee": "archive-officer",
        "body": "تولید پکیج‌های فشرده ZIP از تاریخچه سیگنال‌ها و دیتابیس با محاسبه هش SHA-256 و تاییدیه دوطرفه والت.",
        "status": "ready"
    },
    {
        "title": "[بهینه‌سازی سیستم] یکپارچگی استایل Light Theme ری‌اکت و کش‌باستینگ نسخه دارایی‌ها",
        "assignee": "frontend-engineer",
        "body": "اعمال کامل طراحی روشن مدرن مطابق با index.html، تطابق استایل ایمیل‌ها و مدیریت تگ‌های نسخه استاتیک.",
        "status": "ready"
    },
    {
        "title": "[توسعه و پایداری] ممیزی تجربی عملکرد سیستم توسط شورای نظارت عالی با کوئوروم رأی‌گیری",
        "assignee": "chief-inspector",
        "body": "ارزیابی تجربی بنچمارک‌ها، رای‌گیری ۴ نفره شورا و امضای گزارش ممیزی بدون استناد به ادعاهای اثبات‌نشده.",
        "status": "ready"
    },
    {
        "title": "[حرکت مثبت] مدیریت یکپارچه جریان کار متخصصان و پایش خودکار پیشرفت تیم",
        "assignee": "orchestrator",
        "body": "هماهنگی گردش تسک‌ها بین متخصصان (کارمندها/پایلوت‌ها)، ارزیابی پیشنهادات و گزارش‌دهی به مالک پروژه.",
        "status": "ready"
    }
]

def main():
    # First get existing tasks to avoid duplicates
    res = subprocess.run([HERMES_BIN, "kanban", "--board", "ibo-ts", "list"], capture_output=True, text=True, encoding="utf-8")
    existing_text = res.stdout or ""
    
    for t in TASKS:
        # Check if already created by title prefix
        title_prefix = t["title"][:30]
        if title_prefix in existing_text:
            print(f"Task already exists: {t['title'][:40]}...")
            continue
        
        cmd = [
            HERMES_BIN, "kanban", "--board", "ibo-ts", "create",
            "--assignee", t["assignee"],
            "--body", t["body"],
            t["title"]
        ]
        create_res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        out = (create_res.stdout or "").strip()
        print(f"Created: {t['title'][:35]} -> {out}")
        
        if t["status"] == "done" and "Created " in out:
            tid = out.split()[1]
            complete_res = subprocess.run([HERMES_BIN, "kanban", "--board", "ibo-ts", "complete", tid], capture_output=True, text=True, encoding="utf-8")
            print(f"Completed {tid}: {(complete_res.stdout or '').strip()}")

if __name__ == "__main__":
    main()
