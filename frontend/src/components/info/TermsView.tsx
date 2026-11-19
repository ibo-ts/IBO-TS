import React from 'react';
import { ShieldAlert, FileText, CheckCircle2, Lock, Scale, AlertTriangle, Headphones } from '../common/TailwindIcons';

interface TermsViewProps {
  onNavigateTab: (tab: string) => void;
  onBackToDashboard?: () => void;
}

export const TermsView: React.FC<TermsViewProps> = ({ onNavigateTab }) => {
  return (
    <div className="space-y-6 max-w-4xl mx-auto py-2">
      {/* Hero Badge & Title */}
      <div className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-sky-200/80 bg-gradient-to-r from-sky-50 via-indigo-50 to-purple-50 px-4 py-1 text-xs font-black text-brand-700 shadow-sm animate-gradient-flow">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
          <span>قوانین شفاف و شرایط استفاده از خدمات معاملاتی الگوریتمی IBO-TS</span>
          <span className="h-2 w-2 rounded-full bg-indigo-500" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          قوانین و شرایط استفاده
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 font-medium">
          آخرین بازنگری: مهر 1405 (اکتبر 2026) — با ثبت‌نام یا استفاده از سرویس، این شرایط را می‌پذیرید.
        </p>
      </div>

      {/* Section 1: Scope of Services */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-600 border border-sky-100">
            <FileText className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">1) شمول خدمات</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          IBO-TS یک سرویس فناوری‌محور برای اجرای خودکار معاملات و ارائه ربات‌های تریدر با استراتژی‌های انحصاری در صرافی‌های متصل است: داشبورد وب/اپ اندروید، مانیتورینگ زنده موقعیت‌ها، ربات تلگرام، اتصال ایمن صرافی و ابزارهای مدیریت ریسک. IBO-TS صرافی نیست؛ وجوه شما به‌هیچ‌وجه نزد ما نگهداری نمی‌شود و معامله همیشه مستقیماً در حساب صرافی خودتان انجام می‌گیرد.
        </p>
      </div>

      {/* Section 2: Account */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 border border-indigo-100">
            <CheckCircle2 className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">2) حساب کاربری</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          مسئولیت حفظ ایمنی حساب (رمز، نشست‌ها و کلید API صرافی) با شماست. ثبت اطلاعات نادرست، استفاده بدون مجوز از حساب دیگران یا دورزدن محدودیت‌های سیستمی، مبنای تعلیق حساب است. حداقل سن استفاده، همان حد مقرر در قوانین محل سکونت شماست.
        </p>
      </div>

      {/* Section 3: Payments & Subscriptions */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 border border-emerald-100">
            <Lock className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">3) پرداخت، اشتراک و تمدید</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          قیمت‌ها همیشه در صفحه{' '}
          <button
            onClick={() => onNavigateTab('pricing')}
            className="text-brand-600 font-black hover:underline"
          >
            تعرفه
          </button>{' '}
          مستقیماً از سرور خوانده می‌شود. اشتراک با تأیید پرداخت از طریق درگاه‌های مجاز (مایکت در اندروید، تتر و درگاه در وب) فعال می‌شود و تا پایان دوره اعتبار دارد. تمدید خودکار انجام نمی‌شود؛ پس از پایان دوره اجرای خودکار ربات متوقف می‌شود اما داده‌های شما حذف نمی‌شود.
        </p>
      </div>

      {/* Section 4: Risk Disclaimer */}
      <div className="rounded-2xl border border-amber-200 bg-amber-50/40 p-5 sm:p-6 shadow-sm">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-100 text-amber-700 border border-amber-200">
            <AlertTriangle className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-amber-900">4) بیانیه ریسک (مهم)</h2>
        </div>
        <p className="text-xs sm:text-sm text-amber-950/80 leading-relaxed">
          معامله در بازارهای مالی و دارایی‌های دیجیتال، چه در بازار نقدی (اسپات) و چه در قراردادهای مشتقه (فیوچرز) با اهرم معاملاتی، همراه با ریسک نوسان بازار است. خروجی‌های تحلیلی سامانه IBO-TS ابزارهای محاسباتی و الگوریتمی جهت دستیابی به تصمیم‌های منضبط معاملاتی هستند و جنبه مشاوره مالی اختصاصی ندارند. عملکرد ثبت‌شده در گذشته هیچ‌گونه تضمینی برای سودآوری آتی ایجاد نمی‌کند. کنترل اندازه پوزیشن و مدیریت ریسک نهایی همواره بر عهده کاربر است.
        </p>
      </div>

      {/* Section 5: Prohibitions */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-red-50 text-red-600 border border-red-100">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">5) ممنوعیت‌ها</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          تلاش برای دسترسی غیرمجاز، فروش یا اجاره دسترسی، سوءاستفاده از تخفیف‌ها، ثبت داده جعلی و دورزدن درگاه پرداخت ممنوع است و منجر به تعلیق یا قطع دائم سرویس می‌شود.
        </p>
      </div>

      {/* Section 6: Service Interruption */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-50 text-purple-600 border border-purple-100">
            <Scale className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">6) وقفه در سرویس</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          پایداری سرویس با مانیتورینگ دائمی و سیستم Always-On حفظ می‌شود؛ با این حال اختلال‌های شبکه (از جمله خطاهای ابر‌سرویس‌ها) ممکن است رخ دهد. در موارد مکرر یا طولانی، اعتبار دوره ازدست‌رفته به‌صورت منصفانه بررسی می‌شود.
        </p>
      </div>

      {/* Section 7: Account Termination */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-100 text-slate-700 border border-slate-200">
            <CheckCircle2 className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">7) قطع همکاری و حذف حساب</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          شما هر زمان می‌توانید از پشتیبانی، حذف کامل حساب و داده‌های مرتبط را درخواست کنید. ما نیز حق تعلیق حساب‌های مغایر با این قوانین را داریم.
        </p>
      </div>

      {/* Quick Action Navigation Buttons */}
      <div className="flex flex-wrap items-center justify-center gap-3 pt-4 pb-6">
        <button
          onClick={() => onNavigateTab('privacy')}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-xs sm:text-sm font-bold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
        >
          <Lock className="h-4 w-4 text-slate-500" />
          <span>سیاست حریم خصوصی</span>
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
