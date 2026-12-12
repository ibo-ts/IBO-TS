import React from 'react';
import { useI18n } from '../../i18n';
import { PricingService } from '../../services/pricing';
import { ShieldAlert, FileText, CheckCircle2, Lock, Scale, AlertTriangle, Headphones } from '../common/TailwindIcons';

interface TermsViewProps {
  onNavigateTab: (tab: string) => void;
  onBackToDashboard?: () => void;
}

export const TermsView: React.FC<TermsViewProps> = ({ onNavigateTab }) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';
  const isBazaarApk = PricingService.isMyketApp() && PricingService.getMarket() === 'bazaar';
  const isMyketApk = PricingService.isMyketApp() && PricingService.getMarket() === 'myket';
  const isDomesticStoreApk = isBazaarApk || isMyketApk;

  return (
    <div className="space-y-6 max-w-4xl mx-auto py-2 font-sans">
      {/* Hero Badge & Title */}
      <div className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-brand-200/80 bg-gradient-to-r from-brand-50 via-brand-50 to-purple-50 px-4 py-1 text-xs font-black text-brand-700 shadow-sm animate-gradient-flow">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
          <span>{isEn ? 'Transparent Terms & Algorithmic Trading Rules' : 'قوانین شفاف و شرایط استفاده از خدمات معاملاتی الگوریتمی IBO-TS'}</span>
          <span className="h-2 w-2 rounded-full bg-brand-500" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          {isEn ? 'Terms & Conditions' : 'قوانین و شرایط استفاده'}
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 font-medium">
          {isEn
            ? 'Last revised: October 2026 — By registering or using the service, you agree to these terms.'
            : 'آخرین بازنگری: مهر 1405 (اکتبر 2026) — با ثبت‌نام یا استفاده از سرویس، این شرایط را می‌پذیرید.'}
        </p>
      </div>

      {/* Section: Scope of Services */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-50 text-brand-600 border border-brand-100">
            <FileText className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Scope of Services' : 'شمول خدمات'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'IBO-TS is a financial technology software provider offering automated algorithmic trading bot execution across connected exchanges: Web and Android dashboards, live position monitoring, Telegram alerts, encrypted API vault connections, and risk parameters. IBO-TS is NOT an exchange or custodian; your funds are never deposited with us and trades are executed directly in your exchange account.'
            : 'IBO-TS یک سرویس فناوری‌محور برای اجرای خودکار معاملات و ارائه ربات‌های تریدر با استراتژی‌های انحصاری در صرافی‌های متصل است: داشبورد وب/اپ اندروید، مانیتورینگ زنده موقعیت‌ها، ربات تلگرام، اتصال ایمن صرافی و ابزارهای مدیریت ریسک. IBO-TS صرافی نیست؛ وجوه شما به‌هیچ‌وجه نزد ما نگهداری نمی‌شود و معامله همیشه مستقیماً در حساب صرافی خودتان انجام می‌گیرد.'}
        </p>
      </div>

      {/* Section: Account Responsibilities */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-50 text-brand-600 border border-brand-100">
            <CheckCircle2 className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'User Account Responsibilities' : 'حساب کاربری'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'You are solely responsible for securing your login credentials, active sessions, and exchange API keys. Submitting fraudulent info or attempting to bypass restrictions will result in immediate suspension.'
            : 'مسئولیت حفظ ایمنی حساب (رمز، نشست‌ها و کلید API صرافی) با شماست. ثبت اطلاعات نادرست، استفاده بدون مجوز از حساب دیگران یا دورزدن محدودیت‌های سیستمی، مبنای تعلیق حساب است. حداقل سن استفاده، همان حد مقرر در قوانین محل سکونت شماست.'}
        </p>
      </div>

      {/* Section: Payments & Subscriptions */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 border border-emerald-100">
            <Lock className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Payments, Subscriptions & Renewals' : 'پرداخت، اشتراک و تمدید'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isBazaarApk
            ? (isEn
                ? 'Official Toman rates are synced directly from the backend server and Cafe Bazaar billing. Subscriptions are activated immediately upon confirmed Cafe Bazaar in-app payment and remain active throughout the term. There are no surprise automatic recurring charges.'
                : 'قیمت‌های تومانی همیشه در صفحه تعرفه مستقیماً از سرور و کافه‌بازار خوانده می‌شود. اشتراک بلافاصله پس از تأیید پرداخت از طریق درگاه رسمی پرداخت درون‌برنامه‌ای کافه‌بازار فعال می‌شود و تا پایان دوره اعتبار دارد. تمدید خودکار انجام نمی‌شود.')
            : isMyketApk
              ? (isEn
                  ? 'Official Toman rates are synced directly from the backend server and Myket billing. Subscriptions are activated immediately upon confirmed Myket in-app payment and remain active throughout the term. There are no surprise automatic recurring charges.'
                  : 'قیمت‌های تومانی همیشه در صفحه تعرفه مستقیماً از سرور و مایکت خوانده می‌شود. اشتراک بلافاصله پس از تأیید پرداخت از طریق درگاه رسمی پرداخت درون‌برنامه‌ای مایکت فعال می‌شود و تا پایان دوره اعتبار دارد. تمدید خودکار انجام نمی‌شود.')
              : (isEn
                  ? 'Official rates are synced directly from the backend server. Subscriptions are activated upon confirmed payment (USDT or approved store billing) and remain active throughout the term. There are no surprise automatic recurring charges.'
                  : 'قیمت‌ها همیشه در صفحه تعرفه مستقیماً از سرور خوانده می‌شود. اشتراک با تأیید پرداخت از طریق درگاه‌های مجاز (درگاه رسمی استور در اندروید و تتر در وب) فعال می‌شود و تا پایان دوره اعتبار دارد. تمدید خودکار انجام نمی‌شود.')}
        </p>
      </div>

      {/* Section: Risk Disclaimer */}
      <div className="rounded-2xl border border-amber-200 bg-amber-50/40 p-5 sm:p-6 shadow-sm">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-100 text-amber-700 border border-amber-200">
            <AlertTriangle className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-amber-900">
            {isEn ? 'Risk Disclaimer (Important)' : 'بیانیه ریسک (مهم)'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-amber-950/80 leading-relaxed">
          {isDomesticStoreApk
            ? (isEn
                ? 'Trading in digital assets and financial derivatives involves substantial market risk and volatility. IBO-TS is strictly an analytical and algorithmic software tool—not individualized financial or investment advice. There is no guarantee of profit or risk-free trading, past performance does not guarantee future results, and all trading decisions and losses remain solely the user’s responsibility.'
                : 'معامله در بازارهای مالی و دارایی‌های دیجیتال (اسپات و فیوچرز) همواره با ریسک نوسان بازار و احتمال زیان همراه است. سامانه IBO-TS صرفاً یک ابزار نرم‌افزاری تحلیلی و الگوریتمی است و به هیچ عنوان مشاوره مالی یا سرمایه‌گذاری محسوب نمی‌شود. هیچ‌گونه تضمین سود یا معامله بدون ریسک وجود ندارد، عملکرد گذشته تضمینی برای آینده نیست و مسئولیت تمامی تصمیمات معاملاتی و ریسک بازار بر عهده کاربر است.')
            : (isEn
                ? 'Trading in digital assets and financial derivatives involves inherent market volatility. IBO-TS algorithmic tools are designed to facilitate disciplined quantitative execution and do not constitute individualized financial advice. Past performance is not a guarantee of future outcomes.'
                : 'معامله در بازارهای مالی و دارایی‌های دیجیتال، چه در بازار نقدی (اسپات) و چه در قراردادهای مشتقه (فیوچرز) با اهرم معاملاتی، همراه با ریسک نوسان بازار است. خروجی‌های تحلیلی سامانه IBO-TS ابزارهای محاسباتی و الگوریتمی جهت دستیابی به تصمیم‌های منضبط معاملاتی هستند و جنبه مشاوره مالی اختصاصی ندارند.')}
        </p>
      </div>

      {/* Section: Prohibitions */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-red-50 text-red-600 border border-red-100">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Prohibitions' : 'ممنوعیت‌ها'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'Unauthorized account sharing, exploiting bugs, and attempting to bypass payment gateways are strictly prohibited.'
            : 'تلاش برای دسترسی غیرمجاز، فروش یا اجاره دسترسی، سوءاستفاده از تخفیف‌ها، ثبت داده جعلی و دورزدن درگاه پرداخت ممنوع است و منجر به تعلیق یا قطع دائم سرویس می‌شود.'}
        </p>
      </div>

      {/* Section: Service Continuity */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-50 text-purple-600 border border-purple-100">
            <Scale className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Service Continuity' : 'وقفه در سرویس'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'Platform stability is maintained 24/7 with active watchdog monitors. In the rare event of cloud infrastructure disruption, lost subscription time is credited fairly.'
            : 'پایداری سرویس با مانیتورینگ دائمی و سیستم Always-On حفظ می‌شود؛ با این حال اختلال‌های شبکه ممکن است رخ دهد. در موارد مکرر یا طولانی، اعتبار دوره ازدست‌رفته به‌صورت منصفانه بررسی می‌شود.'}
        </p>
      </div>

      {/* Section: Account Termination */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-100 text-slate-700 border border-slate-200">
            <CheckCircle2 className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Account Termination & Data Removal' : 'قطع همکاری و حذف حساب'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'You may request permanent deletion of your account and credentials through support at any time.'
            : 'شما هر زمان می‌توانید از پشتیبانی، حذف کامل حساب و داده‌های مرتبط را درخواست کنید. ما نیز حق تعلیق حساب‌های مغایر با این قوانین را داریم.'}
        </p>
      </div>

      {/* Quick Action Navigation Buttons */}
      <div className="flex flex-wrap items-center justify-center gap-3 pt-4 pb-6">
        <button
          onClick={() => onNavigateTab('privacy')}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-xs sm:text-sm font-bold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
        >
          <Lock className="h-4 w-4 text-slate-500" />
          <span>{isEn ? 'Privacy Policy' : 'سیاست حریم خصوصی'}</span>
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
