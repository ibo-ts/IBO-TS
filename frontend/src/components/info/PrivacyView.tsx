import React from 'react';
import { ShieldCheck, Key, Database, UserCheck, MessageSquare, Headphones, FileText } from '../common/TailwindIcons';

interface PrivacyViewProps {
  onNavigateTab: (tab: string) => void;
  onBackToDashboard?: () => void;
}

export const PrivacyView: React.FC<PrivacyViewProps> = ({ onNavigateTab }) => {
  return (
    <div className="space-y-6 max-w-4xl mx-auto py-2">
      {/* Hero Badge & Title */}
      <div className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-sky-200/80 bg-gradient-to-r from-sky-50 via-indigo-50 to-purple-50 px-4 py-1 text-xs font-black text-brand-700 shadow-sm animate-gradient-flow">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
          <span>اصول حریم خصوصی، امنیت داده‌ها و رمزنگاری کلیدهای معاملاتی</span>
          <span className="h-2 w-2 rounded-full bg-indigo-500" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          سیاست حفظ حریم خصوصی و امنیت داده‌ها
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 font-medium">
          آخرین بازنگری: مهر 1405 (اکتبر 2026) — داده‌ی شما، مقدم بر همه‌چیز
        </p>
      </div>

      {/* Section 1: Data Collection */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-600 border border-sky-100">
            <Database className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">1) چه داده‌هایی جمع می‌شود؟</h2>
        </div>
        <ul className="space-y-2.5 text-xs sm:text-sm text-slate-600 leading-relaxed list-disc list-inside">
          <li>
            <strong className="text-slate-900">حساب کاربری:</strong> ایمیل و/یا شناسه تلگرام/گوگل، نام نمایشی، تاریخ ثبت‌نام.
          </li>
          <li>
            <strong className="text-slate-900">اتصال صرافی:</strong> فقط API Key و Secret برای موتور اتو-ترید (همان چیزی که خودتان در Vault ثبت می‌کنید) — و هیچ‌وقت «مجوز برداشت» نمی‌خواهیم؛ اگر صرافی اجازه ساخت کلید با برداشت را بدهد، ما فقط نسخه بدونِ برداشت را می‌پذیریم.
          </li>
          <li>
            <strong className="text-slate-900">سوابق معاملاتی:</strong> ثبت سفارش‌های اتوترید برای کارنامه PnL و مانیتورینگ عملکرد.
          </li>
          <li>
            <strong className="text-slate-900">لاگ‌های فنی:</strong> آدرس IP و خطاهای امنیتی؛ فقط برای مقابله با سوءاستفاده، نه رهگیری تبلیغاتی.
          </li>
        </ul>
      </div>

      {/* Section 2: Data Protection */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 border border-emerald-100">
            <Key className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">2) چطور محافظت می‌شوند؟</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          کلیدهای Exchange API هم‌زمان با ثبت در خزانه‌دار امن (Vault) با استاندارد نظامی AES-256 رمزنگاری می‌شوند و فقط برای همان کاربر و فقط هنگام اجرای دستورِ خودش، به‌صورت لحظه‌ای رمزگشایی می‌شوند؛ ارتباطات سرتاسر بر بستر HTTPS رمزنگاری شده است و اطلاعات از هیچ کانال شخص ثالثی خارج نمی‌شوند.
        </p>
      </div>

      {/* Section 3: Purpose */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 border border-indigo-100">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">3) چرا از داده استفاده می‌کنیم؟</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          فقط برای ارائه سرویس (اجرای اتوترید و مدیریت معاملات)، پشتیبانی و امنیت حساب. به‌هیچ‌وجه داده‌ی کاربران را نمی‌فروشیم و اجاره نمی‌دهیم؛ داده‌ها در هیچ شبکه تبلیغاتی استفاده نمی‌شوند و وضعیت اشتراک شما نیز صرفاً برای مدیریت دسترسی ربات است.
        </p>
      </div>

      {/* Section 4: User Rights */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-50 text-purple-600 border border-purple-100">
            <UserCheck className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">4) حقوق شما</h2>
        </div>
        <ul className="space-y-2.5 text-xs sm:text-sm text-slate-600 leading-relaxed list-disc list-inside">
          <li>
            <strong className="text-slate-900">مشاهده و ویرایش داده حساب:</strong> از همان بخش پروفایل در داشبورد، بدون نیاز به تماس با پشتیبانی.
          </li>
          <li>
            <strong className="text-slate-900">حذف هر کلید صرافی:</strong> فوراً و از خود خزانه‌دار (Vault) کلید پاک می‌شود.
          </li>
          <li>
            <strong className="text-slate-900">درخواست حذف کامل حساب:</strong> با ارسال درخواست به پشتیبانی؛ حذف داده‌ها حداکثر تا 30 روز انجام می‌شود.
          </li>
        </ul>
      </div>

      {/* Section 5: Telegram & Communications */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-600 border border-sky-100">
            <MessageSquare className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">5) ارتباطات و کانال تلگرام</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          پرسش‌ها و گزارش‌ها فقط با آدرس‌های رسمی (ربات تلگرام @IBOTradingSignalsBot و فرم پشتیبانی داشبورد) پیگیری می‌شوند؛ اطلاعات حساس حساب را در هیچ گروه شخص ثالثی ارسال نمی‌کنیم؛ همچنین هرگز Secret Key یا رمز عبور خود را در تلگرام برای کسی ارسال نکنید.
        </p>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center justify-center gap-3 pt-4 pb-6">
        <button
          onClick={() => onNavigateTab('terms')}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-xs sm:text-sm font-bold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
        >
          <FileText className="h-4 w-4 text-slate-500" />
          <span>قوانین و شرایط استفاده</span>
        </button>
        <button
          onClick={() => onNavigateTab('support')}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-xs sm:text-sm font-bold text-white hover:bg-brand-500 transition-colors shadow-sm"
        >
          <Headphones className="h-4 w-4" />
          <span>تماس با پشتیبانی</span>
        </button>
      </div>
    </div>
  );
};
