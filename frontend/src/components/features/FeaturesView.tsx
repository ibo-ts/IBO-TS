import React from 'react';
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
  const featureList = [
    {
      icon: Zap,
      title: 'اسکنر هوشمند چند صرافی (18 صرافی)',
      desc: 'رصد آنی جریان سفارشات (Order Flow)، عمق بازار و واگرایی‌های قیمتی در 18 صرافی بین‌المللی و داخلی به صورت همزمان.',
      badge: 'هسته کوانتومی',
      color: 'text-amber-500 bg-amber-50',
    },
    {
      icon: Bot,
      title: 'ربات معامله‌گر تمام خودکار (Auto Trader)',
      desc: 'اجرای سفارشات خرید و فروش در کسر ثانیه، تنظیم خودکار حد ضرر متحرک (Trailing Stop) و خروج پله‌ای در تارگت‌ها.',
      badge: 'اتصال مستقیم API',
      color: 'text-brand-600 bg-brand-50',
    },
    {
      icon: ShieldCheck,
      title: 'خزانه‌دار کلیدها با امنیت نظامی AES-256',
      desc: 'رمزنگاری دو لایه کلیدهای خصوصی API در بک‌اند ایزوله بدون دسترسی انسان؛ معاملات بدون مجوز برداشت وجه.',
      badge: '100% ایمن',
      color: 'text-emerald-600 bg-emerald-50',
    },
    {
      icon: TrendingUp,
      title: 'مدیریت ریسک هوشمند و محاسبه EV%',
      desc: 'تعیین اهرم ایمن متناسب با مارجین حساب، پیشنهاد حجم بهینه ورود بر مبنای ارزش انتظاری (Expected Value).',
      badge: 'کنترل ریسک 1 تا 100%',
      color: 'text-indigo-600 bg-indigo-50',
    },
    {
      icon: Sliders,
      title: 'ترمینال و پنل تنظیمات پیشرفته',
      desc: 'انتخاب جفت‌ارزهای دلخواه، تعیین سقف پوزیشن‌های همزمان، و تست اتصال کلیدها پیش از فعال‌سازی ربات.',
      badge: 'شخصی‌سازی کامل',
      color: 'text-sky-600 bg-sky-50',
    },
    {
      icon: Layers,
      title: 'اعلان‌های آنی روی وب، اپلیکیشن و تلگرام',
      desc: 'دریافت فوری تغییرات پوزیشن‌ها روی ربات اختصاصی تلگرام، نوتیفیکیشن اندروید و وب‌اپلیکیشن بدون کوچک‌ترین تاخیر.',
      badge: 'پوش نوتیفیکیشن 24/7',
      color: 'text-rose-600 bg-rose-50',
    },
  ];

  return (
    <div className="space-y-8 font-sans">
      {/* Header & Back */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            امکانات و قابلیت‌های سامانه IBO-TS
          </h1>
          <p className="text-xs text-slate-500">
            از تشخیص الگوریتمی تا اجرای خودکار و اعلان لحظه‌ای؛ تور کامل پلتفرم معاملاتی.
          </p>
        </div>

        <button
          onClick={onBackToDashboard}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
        >
          <span>بازگشت به داشبورد</span>
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>

      {/* Hero Badge */}
      <div className="text-center space-y-2 max-w-xl mx-auto">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-700 border border-brand-200">
          <Cpu className="h-4 w-4" />
          <span>نسل نوین ترید الگوریتمی</span>
        </div>
        <h2 className="text-2xl font-black text-slate-900 tracking-tight">
          همه ابزارهای یک تریدر حرفه‌ای در یک پلتفرم
        </h2>
        <p className="text-xs text-slate-500 leading-relaxed">
          سامانه IBO-TS فرآیند کشف موقعیت، اعتبارسنجی حد ضرر و تارگت، و ارسال سفارش به صرافی را کاملاً خودکار کرده است.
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
                <span>فعال در کلیه نسخه‌ها (وب، PWA، اندروید)</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Call to Action Banner */}
      <div className="rounded-2xl bg-gradient-to-l from-brand-700 to-brand-900 text-white p-6 shadow-md flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <h3 className="text-base font-bold">آماده اتصال و فعال‌سازی ربات معامله‌گر هستید؟</h3>
          <p className="text-xs text-brand-100">
            همین حالا اشتراک خود را فعال کرده یا تنظیمات صرافی را تکمیل فرمایید.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => onNavigateTab('pricing')}
            className="rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-900 px-4 py-2 text-xs font-black shadow transition-colors"
          >
            مشاهده پلن‌های اشتراک
          </button>
          <button
            onClick={() => onNavigateTab('settings')}
            className="rounded-xl border border-brand-400 bg-brand-800/80 px-4 py-2 text-xs font-bold text-white hover:bg-brand-800 transition-colors"
          >
            تنظیمات صرافی (Vault)
          </button>
        </div>
      </div>
    </div>
  );
};
