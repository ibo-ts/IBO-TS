import React from 'react';
import { useI18n } from '../../i18n';
import { PricingService } from '../../services/pricing';
import { ShieldCheck, Trophy, Sparkles, Building, Gem, TrendingUp, Cpu } from '../common/TailwindIcons';

interface AboutViewProps {
  onNavigateTab: (tab: string) => void;
  onBackToDashboard?: () => void;
}

export const AboutView: React.FC<AboutViewProps> = ({ onNavigateTab }) => {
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
          <span>{isEn ? 'Proprietary Quantitative Algorithmic Trading Platform' : 'درباره سامانه انحصاری معاملات الگوریتمی IBO-TS'}</span>
          <span className="h-2 w-2 rounded-full bg-brand-500" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          {isEn ? 'About ' : 'درباره '}
          <span className="animated-gradient-text">IBO-TS</span>
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 font-medium">
          {isEn
            ? 'Quantitative automated execution & proprietary market strategies — Updated: October 2026'
            : 'سامانه معاملات خودکار الگوریتمی و استراتژی‌های انحصاری بازارهای مالی — آخرین به‌روزرسانی: آبان 1405 (اکتبر 2026)'}
        </p>
      </div>

      {/* Card: What is IBO-TS */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-50 text-brand-600 border border-brand-100">
            <Sparkles className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'What is IBO-TS?' : 'IBO-TS چیست؟'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isDomesticStoreApk
            ? (isEn
                ? 'IBO-TS is an analytical and algorithmic trading software tool that connects securely via non-withdrawal APIs to 18 global and Iranian exchanges. IBO-TS is not an exchange, never holds user custody, provides no financial advice or profit guarantees, and executes trades only in the user’s personal exchange account.'
                : 'IBO-TS یک ابزار نرم‌افزاری تحلیلی و معاملات الگوریتمی است که از طریق اتصال امن API بدون مجوز برداشت به 18 صرافی بین‌المللی و ایرانی متصل می‌شود. IBO-TS صرافی نیست، دارایی کاربران را نگهداری نمی‌کند، مشاوره مالی یا تضمین سود ارائه نمی‌دهد و معاملات صرفاً در حساب صرافی خود کاربر اجرا می‌شوند.')
            : (isEn
                ? 'IBO-TS is a financial technology software provider offering proprietary auto-trading bots that connect securely via non-withdrawal APIs to 18 global and Iranian exchanges. IBO-TS is not an exchange and never holds user custody; all trades execute directly on the user’s personal exchange account.'
                : 'IBO-TS یک پلتفرم فناوری مالی و ارائه‌دهنده ربات‌های معامله‌گر خودکار با استراتژی‌های انحصاری است و اجرای خودکار معاملات را از طریق اتصال امن API به 18 صرافی بین‌المللی و ایرانی فراهم می‌کند. IBO-TS صرافی نیست و هیچ‌گاه دارایی کاربران را نگهداری نمی‌کند؛ معاملات همیشه در حساب صرافی خود کاربر اجرا می‌شوند.')}
        </p>
      </div>

      {/* Card: Transparent Stats */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-50 text-brand-600 border border-brand-100">
            <Trophy className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Transparent Performance Track Record' : 'آمار شفاف عملکرد'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'All trading metrics are audited live from connected order books. Detailed performance, win rates, and 8 analytical curves are viewable on the Performance page.'
            : 'کلیه شاخص‌های معاملاتی از دفتر سفارشات ثبت‌شده استخراج می‌شوند. کارنامه جامع، نرخ برد و 8 نمودار تحلیلی در صفحه کارنامه عملکرد قابل مشاهده است.'}
        </p>
      </div>

      {/* Card: Security & Custody */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 border border-emerald-100">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Security & Zero-Custody Asset Protection' : 'امنیت و مالکیت دارایی'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isEn
            ? 'API credentials are encrypted with AES-256 and restricted to trade execution only. Withdrawal permissions are strictly rejected. Users can revoke API keys at any instant directly from their exchange console.'
            : 'کلیدهای API با رمزنگاری AES-256 ذخیره می‌شوند و فقط مجوز معامله دارند؛ دسترسی برداشت وجه هرگز درخواست نمی‌شود. کاربران می‌توانند در هر لحظه کلید را در صرافی خود باطل کنند.'}
        </p>
      </div>

      {/* Card: Platforms & Access */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-50 text-purple-600 border border-purple-100">
            <Building className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">
            {isEn ? 'Supported Platforms' : 'پلتفرم‌ها و دسترسی'}
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          {isBazaarApk
            ? (isEn
                ? 'Web dashboard, Cafe Bazaar Android app, and Telegram bot. Support: support@ibo-ts.com and @IBOTradingSignalsBot.'
                : 'داشبورد وب، اپلیکیشن اندروید کافه بازار، ربات تلگرام و مینی‌اپ. پشتیبانی: support@ibo-ts.com و @IBOTradingSignalsBot.')
            : isMyketApk
              ? (isEn
                  ? 'Web dashboard, Myket Android app, and Telegram bot. Support: support@ibo-ts.com and @IBOTradingSignalsBot.'
                  : 'داشبورد وب، اپلیکیشن اندروید مایکت، ربات تلگرام و مینی‌اپ. پشتیبانی: support@ibo-ts.com و @IBOTradingSignalsBot.')
              : (isEn
                  ? 'Web dashboard, Android APK, Cafe Bazaar, Myket, and Telegram bot. Support: support@ibo-ts.com and @IBOTradingSignalsBot.'
                  : 'داشبورد وب، اپلیکیشن اندروید (کافه بازار، مایکت و APK مستقیم)، ربات تلگرام و مینی‌اپ. پشتیبانی: support@ibo-ts.com و @IBOTradingSignalsBot.')}
        </p>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center justify-center gap-3 pt-4">
        <button
          onClick={() => onNavigateTab('pricing')}
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 via-brand-600 to-purple-600 animate-gradient-flow text-white px-5 py-2.5 text-xs font-black shadow-md hover:shadow-lg transition-all"
        >
          <Gem className="h-4 w-4" />
          <span>{isEn ? 'View Pricing' : 'مشاهده پلن‌ها'}</span>
        </button>
        <button
          onClick={() => onNavigateTab('performance')}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-2.5 text-xs font-black text-slate-700 shadow-sm hover:bg-slate-50 transition-all"
        >
          <TrendingUp className="h-4 w-4 text-brand-600" />
          <span>{isEn ? 'Performance Record' : 'کارنامه عملکرد'}</span>
        </button>
        <button
          onClick={() => onNavigateTab('features')}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-2.5 text-xs font-black text-slate-700 shadow-sm hover:bg-slate-50 transition-all"
        >
          <Cpu className="h-4 w-4 text-brand-600" />
          <span>{isEn ? 'Platform Features' : 'امکانات سامانه'}</span>
        </button>
      </div>
    </div>
  );
};
