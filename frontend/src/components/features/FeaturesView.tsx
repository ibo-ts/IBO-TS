import React from 'react';
import { useI18n } from '../../i18n';
import {
  Zap,
  Bot,
  ShieldCheck,
  Cpu,
  Layers,
  ArrowRight,
  TrendingUp,
  Sliders,
  CheckCircle2
} from '../common/TailwindIcons';

interface FeaturesViewProps {
  onBackToDashboard: () => void;
  onNavigateTab: (tab: string) => void;
}

export const FeaturesView: React.FC<FeaturesViewProps> = ({
  onBackToDashboard,
  onNavigateTab,
}) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const featureList = [
    {
      icon: Zap,
      title: isEn ? 'Smart Multi-Exchange Scanner (18 Exchanges)' : 'اسکنر هوشمند چند صرافی (18 صرافی)',
      desc: isEn
        ? 'Real-time monitoring of order flow, order book depth, and price divergences across 18 international and local exchanges simultaneously.'
        : 'رصد آنی جریان سفارشات (Order Flow)، عمق بازار و واگرایی‌های قیمتی در 18 صرافی بین‌المللی و داخلی به صورت همزمان.',
      badge: isEn ? 'Quantum Engine' : 'هسته کوانتومی',
      color: 'text-brand-600 bg-brand-50',
    },
    {
      icon: Bot,
      title: isEn ? 'Fully Automated Auto-Trader Bot' : 'ربات معامله‌گر تمام خودکار (Auto Trader)',
      desc: isEn
        ? 'Sub-second order execution, automated dynamic trailing stop-loss, and multi-tier take-profit exit algorithms.'
        : 'اجرای سفارشات خرید و فروش در کسر ثانیه، تنظیم خودکار حد ضرر متحرک (Trailing Stop) و خروج پله‌ای در تارگت‌ها.',
      badge: isEn ? 'Direct API Connection' : 'اتصال مستقیم API',
      color: 'text-brand-600 bg-brand-50',
    },
    {
      icon: ShieldCheck,
      title: isEn ? 'Military-Grade Key Vault (AES-256)' : 'خزانه‌دار کلیدها با امنیت نظامی AES-256',
      desc: isEn
        ? 'Dual-layer encryption of API keys in an isolated backend with zero human access; strictly non-withdrawal trading permissions.'
        : 'رمزنگاری دو لایه کلیدهای خصوصی API در بک‌اند ایزوله بدون دسترسی انسان؛ معاملات بدون مجوز برداشت وجه.',
      badge: isEn ? '100% Secure' : '100% ایمن',
      color: 'text-emerald-600 bg-emerald-50',
    },
    {
      icon: TrendingUp,
      title: isEn ? 'Intelligent Risk Management & EV% Calculation' : 'مدیریت ریسک هوشمند و محاسبه EV%',
      desc: isEn
        ? 'Dynamic leverage scaled to account margin and optimal position sizing based on expected value (EV) metrics.'
        : 'تعیین اهرم ایمن متناسب با مارجین حساب، پیشنهاد حجم بهینه ورود بر مبنای ارزش انتظاری (Expected Value).',
      badge: isEn ? '1-100% Risk Control' : 'کنترل ریسک 1 تا 100%',
      color: 'text-indigo-600 bg-indigo-50',
    },
    {
      icon: Sliders,
      title: isEn ? 'Advanced Settings & Trading Terminal' : 'ترمینال و پنل تنظیمات پیشرفته',
      desc: isEn
        ? 'Select customized trading pairs, define maximum concurrent positions, and verify API connectivity prior to bot activation.'
        : 'انتخاب جفت‌ارزهای دلخواه، تعیین سقف پوزیشن‌های همزمان، و تست اتصال کلیدها پیش از فعال‌سازی ربات.',
      badge: isEn ? 'Full Customization' : 'شخصی‌سازی کامل',
      color: 'text-sky-600 bg-sky-50',
    },
    {
      icon: Layers,
      title: isEn ? 'Instant Alerts Across Web, App & Telegram' : 'اعلان‌های آنی روی وب، اپلیکیشن و تلگرام',
      desc: isEn
        ? 'Zero-latency push notifications on private Telegram bots, Android push, and Web push for all open, updated, and closed positions.'
        : 'دریافت فوری تغییرات پوزیشن‌ها روی ربات اختصاصی تلگرام، نوتیفیکیشن اندروید و وب‌اپلیکیشن بدون کوچک‌ترین تاخیر.',
      badge: isEn ? '24/7 Push Alerts' : 'پوش نوتیفیکیشن 24/7',
      color: 'text-rose-600 bg-rose-50',
    },
  ];

  return (
    <div className="space-y-8 font-sans">
      {/* Header & Back */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            {isEn ? 'IBO-TS Features & Architecture' : 'امکانات و قابلیت‌های سامانه IBO-TS'}
          </h1>
          <p className="text-xs text-slate-500">
            {isEn
              ? 'From algorithmic detection to automated execution and real-time alerts — full platform tour.'
              : 'از تشخیص الگوریتمی تا اجرای خودکار و اعلان لحظه‌ای؛ تور کامل پلتفرم معاملاتی.'}
          </p>
        </div>

        {/* Canary Yellow Back Button with Bold Black Font */}
        <button
          onClick={onBackToDashboard}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-4 py-2 text-xs font-black shadow-md border border-yellow-500/30 transition-all hover:scale-[1.02] active:scale-[0.98]"
        >
          <span>{isEn ? 'Back to Dashboard' : 'بازگشت به داشبورد'}</span>
          <ArrowRight className={`h-4 w-4 ${isEn ? '' : 'rotate-180'}`} />
        </button>
      </div>

      {/* Hero Badge */}
      <div className="text-center space-y-2 max-w-xl mx-auto">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-700 border border-brand-200">
          <Cpu className="h-4 w-4" />
          <span>{isEn ? 'Next-Generation Algorithmic Trading' : 'نسل نوین ترید الگوریتمی'}</span>
        </div>
        <h2 className="text-2xl font-black text-slate-900 tracking-tight">
          {isEn ? 'All Quantitative Trading Tools in One Platform' : 'همه ابزارهای یک تریدر حرفه‌ای در یک پلتفرم'}
        </h2>
        <p className="text-xs text-slate-500 leading-relaxed">
          {isEn
            ? 'IBO-TS fully automates trade discovery, risk-adjusted TP/SL calibration, and sub-second order dispatch.'
            : 'سامانه IBO-TS فرآیند کشف موقعیت، اعتبارسنجی حد ضرر و تارگت، و ارسال سفارش به صرافی را کاملاً خودکار کرده است.'}
        </p>
      </div>

      {/* Feature Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {featureList.map((f, i) => {
          const Icon = f.icon;
          return (
            <div
              key={i}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:shadow-md transition-all space-y-3 flex flex-col justify-between"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${f.color}`}>
                    <Icon className="h-6 w-6" />
                  </div>
                  <span className="rounded-md bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold text-slate-600">
                    {f.badge}
                  </span>
                </div>
                <h3 className="text-sm font-bold text-slate-900 leading-snug">{f.title}</h3>
                <p className="text-xs text-slate-500 leading-relaxed">{f.desc}</p>
              </div>

              <div className="pt-2 border-t border-slate-50 flex items-center gap-1.5 text-[11px] font-bold text-emerald-600">
                <CheckCircle2 className="h-3.5 w-3.5" />
                <span>{isEn ? 'Active across Web, PWA, Android' : 'فعال در کلیه نسخه‌ها (وب، PWA، اندروید)'}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Call to Action Banner */}
      <div className="rounded-2xl bg-gradient-to-l from-brand-700 to-brand-900 text-white p-6 shadow-md flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <h3 className="text-base font-bold">
            {isEn ? 'Ready to connect and launch your auto-trader?' : 'آماده اتصال و فعال‌سازی ربات معامله‌گر هستید؟'}
          </h3>
          <p className="text-xs text-brand-100">
            {isEn
              ? 'Activate your subscription or configure your exchange keys in the Vault now.'
              : 'همین حالا اشتراک خود را فعال کرده یا تنظیمات صرافی را تکمیل فرمایید.'}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => onNavigateTab('pricing')}
            className="rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white px-4 py-2 text-xs font-bold shadow transition-colors"
          >
            {isEn ? 'View Pricing Plans' : 'مشاهده پلن‌های اشتراک'}
          </button>
          <button
            onClick={() => onNavigateTab('settings')}
            className="rounded-xl border border-brand-400 bg-brand-800/80 px-4 py-2 text-xs font-bold text-white hover:bg-brand-800 transition-colors"
          >
            {isEn ? 'Exchange Vault' : 'تنظیمات صرافی (Vault)'}
          </button>
        </div>
      </div>
    </div>
  );
};
