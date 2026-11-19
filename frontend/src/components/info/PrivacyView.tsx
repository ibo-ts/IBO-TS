import React from 'react';
import { useI18n } from '../../i18n';
import { ShieldCheck, Key, Database, UserCheck, MessageSquare, Headphones, FileText, ArrowRight } from '../common/TailwindIcons';

interface PrivacyViewProps {
  onNavigateTab: (tab: string) => void;
  onBackToDashboard?: () => void;
}

export const PrivacyView: React.FC<PrivacyViewProps> = ({ onNavigateTab, onBackToDashboard }) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  return (
    <div className="space-y-6 max-w-4xl mx-auto py-2 font-sans">
      {/* Top Header & Back Button */}
      {onBackToDashboard && (
        <div className="flex items-center justify-between border-b border-slate-200 pb-4">
          <div className="text-xs font-bold text-slate-500">
            {isEn ? 'IBO-TS Privacy & Data Protection' : 'حفظ حریم خصوصی و امنیت اطلاعات IBO-TS'}
          </div>
          <button
            onClick={onBackToDashboard}
            className="inline-flex items-center gap-1.5 rounded-xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-4 py-2 text-xs font-black shadow-md border border-yellow-500/30 transition-all hover:scale-[1.02] active:scale-[0.98]"
          >
            <span>{isEn ? 'Back to Dashboard' : 'بازگشت به داشبورد'}</span>
            <ArrowRight className={`h-4 w-4 ${isEn ? '' : 'rotate-180'}`} />
          </button>
        </div>
      )}

      {/* Hero Badge & Title */}
      <div className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-sky-200/80 bg-gradient-to-r from-sky-50 via-indigo-50 to-purple-50 px-4 py-1 text-xs font-black text-brand-700 shadow-sm animate-gradient-flow">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
          <span>{isEn ? 'Privacy Principles, Data Security & Key Encryption' : 'اصول حریم خصوصی، امنیت داده‌ها و رمزنگاری کلیدهای معاملاتی'}</span>
          <span className="h-2 w-2 rounded-full bg-indigo-500" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          {isEn ? 'Privacy Policy & Data Security' : 'سیاست حفظ حریم خصوصی و امنیت داده‌ها'}
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 font-medium">
          {isEn
            ? 'Last revised: October 2026 — Your data privacy is our paramount priority.'
            : 'آخرین بازنگری: مهر 1405 (اکتبر 2026) — داده‌ی شما، مقدم بر همه‌چیز'}
        </p>
      </div>

      {/* Section: Data Collection */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-600 border border-sky-100">
            <Database className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'What Data We Collect' : 'چه داده‌هایی جمع می‌شود؟'}
          </h2>
        </div>
        <ul className="space-y-2.5 text-xs sm:text-sm text-slate-600 leading-relaxed list-disc list-inside">
          <li>
            <strong className="text-slate-900">{isEn ? 'Account Details: ' : 'حساب کاربری: '}</strong>
            {isEn ? 'Email address, display name, and registration timestamp.' : 'ایمیل، نام نمایشی و تاریخ ثبت‌نام.'}
          </li>
          <li>
            <strong className="text-slate-900">{isEn ? 'Exchange Credentials: ' : 'اتصال صرافی: '}</strong>
            {isEn
              ? 'Only trade-enabled API keys without withdrawal permissions. We never request or permit keys with withdrawal capability.'
              : 'فقط API Key و Secret برای موتور اتو-ترید — و هیچ‌وقت «مجوز برداشت» نمی‌خواهیم؛ اگر صرافی اجازه ساخت کلید با برداشت را بدهد، ما فقط نسخه بدونِ برداشت را می‌پذیریم.'}
          </li>
          <li>
            <strong className="text-slate-900">{isEn ? 'Trade Journals: ' : 'سوابق معاملاتی: '}</strong>
            {isEn ? 'Executed order timestamps, pair symbols, and PnL metrics for portfolio tracking.' : 'ثبت سفارش‌های اتوترید برای کارنامه PnL و مانیتورینگ عملکرد.'}
          </li>
          <li>
            <strong className="text-slate-900">{isEn ? 'Security Logs: ' : 'لاگ‌های فنی: '}</strong>
            {isEn ? 'Strictly IP security logs for abuse mitigation; zero advertising or third-party tracking.' : 'آدرس IP و خطاهای امنیتی؛ فقط برای مقابله با سوءاستفاده، نه رهگیری تبلیغاتی.'}
          </li>
        </ul>
      </div>

      {/* Section: Data Protection */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 border border-emerald-100">
            <Key className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'How Your Data Is Protected' : 'چطور محافظت می‌شوند؟'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'Exchange API keys are encrypted at rest with military-grade AES-256 within an isolated database vault. Decryption only occurs transiently in memory when sending a specific order. All network transport is strictly enforced over TLS 1.3.'
            : 'کلیدهای Exchange API هم‌زمان با ثبت در خزانه‌دار امن (Vault) با استاندارد نظامی AES-256 رمزنگاری می‌شوند و فقط برای همان کاربر و فقط هنگام اجرای دستورِ خودش، به‌صورت لحظه‌ای رمزگشایی می‌شوند؛ ارتباطات سرتاسر بر بستر HTTPS رمزنگاری شده است.'}
        </p>
      </div>

      {/* Section: Purpose */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 border border-indigo-100">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Purpose of Data Processing' : 'چرا از داده استفاده می‌کنیم؟'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'Data is processed solely to execute automated trades, maintain risk parameters, and provide customer support. We never sell, lease, or monetize user data.'
            : 'فقط برای ارائه سرویس (اجرای اتوترید و مدیریت معاملات)، پشتیبانی و امنیت حساب. به‌هیچ‌وجه داده‌ی کاربران را نمی‌فروشیم و اجاره نمی‌دهیم.'}
        </p>
      </div>

      {/* Section: User Rights */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-50 text-purple-600 border border-purple-100">
            <UserCheck className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Your Rights' : 'حقوق شما'}
          </h2>
        </div>
        <ul className="space-y-2.5 text-xs sm:text-sm text-slate-600 leading-relaxed list-disc list-inside">
          <li>
            <strong className="text-slate-900">{isEn ? 'View & Edit Profile: ' : 'مشاهده و ویرایش داده حساب: '}</strong>
            {isEn ? 'Directly manage your account info in the settings dashboard.' : 'از همان بخش پروفایل در داشبورد، بدون نیاز به تماس با پشتیبانی.'}
          </li>
          <li>
            <strong className="text-slate-900">{isEn ? 'Instant Key Revocation: ' : 'حذف هر کلید صرافی: '}</strong>
            {isEn ? 'Purge any stored exchange API key immediately from the Vault.' : 'فوراً و از خود خزانه‌دار (Vault) کلید پاک می‌شود.'}
          </li>
          <li>
            <strong className="text-slate-900">{isEn ? 'Account Deletion: ' : 'درخواست حذف کامل حساب: '}</strong>
            {isEn ? 'Request permanent deletion of all stored data at any time.' : 'با ارسال درخواست به پشتیبانی؛ حذف داده‌ها انجام می‌شود.'}
          </li>
        </ul>
      </div>

      {/* Section: Communications */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-600 border border-sky-100">
            <MessageSquare className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Official Communication Channels' : 'ارتباطات و کانال تلگرام'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'Official inquiries are answered strictly via the dashboard support desk and verified Telegram channels. Never share your secret keys or passwords with anyone.'
            : 'پرسش‌ها و گزارش‌ها فقط با آدرس‌های رسمی (ربات تلگرام @IBOTradingSignalsBot و فرم پشتیبانی داشبورد) پیگیری می‌شوند؛ هرگز Secret Key یا رمز عبور خود را برای کسی ارسال نکنید.'}
        </p>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center justify-center gap-3 pt-4 pb-6">
        <button
          onClick={() => onNavigateTab('terms')}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-xs sm:text-sm font-bold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
        >
          <FileText className="h-4 w-4 text-slate-500" />
          <span>{isEn ? 'Terms & Conditions' : 'قوانین و شرایط استفاده'}</span>
        </button>
        <button
          onClick={() => onNavigateTab('support')}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-xs sm:text-sm font-bold text-white hover:bg-brand-500 transition-colors shadow-sm"
        >
          <Headphones className="h-4 w-4" />
          <span>{isEn ? 'Contact Support' : 'تماس با پشتیبانی'}</span>
        </button>
      </div>
    </div>
  );
};
