# اجرای رایگان بک‌اند IBO-TS (بدون Railway)

## اول، واقعیت پلن‌های رایگان (بررسی‌شده از مستندات رسمی، دسامبر ۲۰۲۶)

| پلتفرم | می‌تونه بک‌اند ما رو رایگان اجرا کنه؟ | چرا |
|---|---|---|
| **Cloudflare Workers/Pages (رایگان)** | ❌ | فقط ۱۰ms زمان CPU برای هر درخواست، بدون پروسه‌ی همیشه‌روشن؛ FastAPI + اسکنر + ربات تلگرام جا نمی‌شه. |
| **Cloudflare Containers** | ❌ رایگان نیست | فقط روی پلن Workers Paid (حدود ۵ دلار در ماه). |
| **Vercel (Hobby)** | ⚠️ فقط نیمی از کار | FastAPI رو (تا ۳۰۰ ثانیه) اجرا می‌کنه، ولی **حلقه‌ی پس‌زمینه** نداره: اسکنر، ربات تلگرام، ایجنت‌ها و auto-trader روش کار نمی‌کنن. سیگنال‌ها فعلاً تو حافظه‌ی همون پروسه‌ی اسکنرن، پس صفحه‌ی سیگنال/عملکرد خالی می‌مونه. |
| **یه کامپیوتر/سرور همیشه‌روشن + تونل Cloudflare** | ✅ | همه‌چیز (API + اسکنر + تلگرام + ایجنت‌ها) تو یه پروسه؛ تونل Cloudflare رایگانه و پورتی باز نمی‌شه. |

**نتیجه:** ارزان‌ترین مسیر واقعی = یه ماشین همیشه‌روشن (هر لینوکسی) + همین بسته. Cloudflare فقط جلوش می‌شینه (رایگان).
نقش Vercel رو اگه خواستید بعداً می‌شه اضافه کرد (کد آماده‌ست، پایین ببینید)، ولی بدون ذخیره‌ی سیگنال‌ها تو دیتابیس خالی نشون می‌ده.

> ⚠️ **ریسک مهم:** «ماشین رایگان همیشه‌روشن» معمولاً Oracle Cloud Always Free هست (۴ هسته‌ی ARM و ۲۴GB رم، برای همیشه رایگان).
> ولی ثبت‌نام Oracle کارت بانکی بین‌المللی می‌خواد و ممکنه از ایران قابل ثبت‌نام نباشه. اگه نشد، همین بسته روی **هر کامپیوتر/مینی‌پی‌سی/VPS لینوکسی همیشه‌روشن** که دارید یا ارزان می‌گیرید هم دقیقاً همین‌طور اجرا می‌شه.

## نصب (حدود ۲۰ دقیقه)

روی ماشین لینوکسی (Ubuntu) وصل بشید (SSH) و این‌ها رو به ترتیب بزنید:

```bash
# 1) داکر
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER && newgrp docker

# 2) کد پروژه (ریپو خصوصیه؛ به‌جای TOKEN یه توکن GitHub خودتون بذارید)
git clone https://TOKEN@github.com/ibo-ts/IBO-TS.git
cd IBO-TS/deploy/free-host

# 3) فایل تنظیمات
cp .env.example .env
nano .env     # POSTGRES_PASSWORD یه رمز قوی؛ TUNNEL_TOKEN؛ و زیرش کل محتوای backend.env خودتون
```

بعد:

```bash
docker compose up -d --build
docker compose ps            # هر سه سرویس باید Up باشن
docker compose logs -f backend   # دیدن لاگ زنده (خروج: Ctrl+C)
```

## وصل کردن دامنه (Cloudflare، رایگان)

1. dash.cloudflare.com ← **Zero Trust** ← **Networks** ← **Tunnels** ← تونلی که `TUNNEL_TOKEN` ازش اومده ← **Public Hostname** ← Add:
   - Hostname: `api.ibo-ts.com`
   - Service: `HTTP` و آدرس `backend:8080`
2. قبلش تو **DNS** رکورد قدیمی `api` (که به Railway اشاره می‌کرد، نوع CNAME) رو **پاک کنید**؛ Cloudflare خودش رکورد درست رو می‌سازه.
3. اگه سرویس `cloudflared` قدیمی هنوز روی Railway روشنه، **خاموشش کنید**، وگرنه بخشی از ترافیک به یه اتصال مرده می‌ره.
4. تست: `https://api.ibo-ts.com/api/v1/health` باید جواب ۲۰۰ بده. سایت‌ها (`ibo-ts.com` و `.ir`) از قبل `/api` رو به همین آدرس پروکسی می‌کنن؛ لازم نیست چیزی تو کد عوض بشه.

## نکات حیاتی

- **دیتابیس خالیه.** اگه از دیتابیس قدیمی فایل `pg_dump` دارید:
  `gunzip -c dump.sql.gz | docker compose exec -T db psql -U ibots ibots` (قبل از بازگشت کاربرها).
- **بکاپ روزانه:** `crontab -e` و اضافه کردن: `0 3 * * * /home/ubuntu/IBO-TS/deploy/free-host/backup.sh`
- فایل `.env` شامل رمزهای واقعیه: **هیچ‌وقت commit نکنید** (تو `.gitignore` هست).
- آپدیت کد: `git pull && docker compose up -d --build`.
- وب‌هوک تلگرام بدون تغییر کار می‌کنه (`ibo-ts.com/api/v1/telegram/webhook` ← پروکسی ← بک‌اند).

## اگه بخواید Vercel هم (فقط API، بدون حلقه‌ها)

کد آماده‌ست: `backend/index.py`، `backend/vercel.json`، و نقش `IBOTS_ROLE=api` (روی Vercel خودکار فعال می‌شه).
در Vercel: Root Directory = `backend`، متغیرها رو بذارید، و `DATABASE_URL` باید به یه Postgres **بیرونی** (مثلاً Neon رایگان) اشاره کنه.
مایگریشن یک‌بار با `python tools/migrate.py` (روی cold start اجرا نمی‌شه).
**هشدار:** فقط یک جا باید حلقه‌های پس‌زمینه (`IBOTS_ROLE=all`) اجرا بشن، وگرنه سیگنال و پیام تلگرام دوبار می‌ره.
