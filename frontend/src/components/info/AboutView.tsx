import React from 'react';
import { ShieldCheck, Trophy, Sparkles, Building, Gem, TrendingUp, Cpu } from '../common/TailwindIcons';

interface AboutViewProps {
  onNavigateTab: (tab: string) => void;
}

export const AboutView: React.FC<AboutViewProps> = ({ onNavigateTab }) => {
  return (
    <div className="space-y-6 max-w-4xl mx-auto py-2">
      {/* Hero Badge & Title */}
      <div className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-sky-200/80 bg-gradient-to-r from-sky-50 via-indigo-50 to-purple-50 px-4 py-1 text-xs font-black text-brand-700 shadow-sm animate-gradient-flow">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
          <span>درباره سامانه انحصاری معاملات الگوریتمی IBO-TS</span>
          <span className="h-2 w-2 rounded-full bg-indigo-500" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          درباره <span className="animated-gradient-text">IBO-TS</span>
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 font-medium">
          سامانه معاملات خودکار الگوریتمی و استراتژی‌های انحصاری بازارهای مالی — آخرین به‌روزرسانی: آبان 1405 (اکتبر 2026)
        </p>
      </div>

      {/* Card 1: What is IBO-TS */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-600 border border-sky-100">
            <Sparkles className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">IBO-TS چیست؟</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          IBO-TS یک پلتفرم فناوری مالی و ارائه‌دهنده ربات‌های معامله‌گر خودکار با استراتژی‌های انحصاری است و اجرای خودکار معاملات را از طریق اتصال امن API به 18 صرافی بین‌المللی و ایرانی فراهم می‌کند. IBO-TS صرافی نیست و هیچ‌گاه دارایی کاربران را نگهداری نمی‌کند؛ معاملات همیشه در حساب صرافی خود کاربر اجرا می‌شوند.
        </p>
      </div>

      {/* Card 2: Transparent Stats */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600 border border-indigo-100">
            <Trophy className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">آمار شفاف عملکرد</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          بر اساس معاملات بسته‌شده ثبت‌شده در سامانه تا اکتبر 2026: <strong className="text-slate-900 font-mono font-bold">10 معامله</strong>، <strong className="text-emerald-600 font-mono font-bold">نرخ برد 70%</strong> (7 Target، 3 حد ضرر)، <strong className="text-emerald-600 font-mono font-bold">PnL تجمعی 31.6%</strong>، <strong className="text-brand-600 font-mono font-bold">فاکتور سود 2.49</strong>، میانگین سود هر معامله <span className="font-mono font-bold">3.16%</span> و Best Trade <span className="font-mono font-bold">16.31%</span>. آمار کامل و به‌روز در{' '}
          <button
            onClick={() => onNavigateTab('performance')}
            className="text-brand-600 font-black hover:underline"
          >
            کارنامه عملکرد
          </button>{' '}
          منتشر می‌شود. عملکرد گذشته تضمینی برای آینده نیست.
        </p>
      </div>

      {/* Card 3: Security & Custody */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 border border-emerald-100">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">امنیت و مالکیت دارایی</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          کلیدهای API با رمزنگاری AES-256 ذخیره می‌شوند و فقط مجوز معامله دارند؛ دسترسی برداشت وجه هرگز درخواست نمی‌شود. کاربران می‌توانند در هر لحظه کلید را در صرافی خود باطل کنند. جزئیات در{' '}
          <button
            onClick={() => onNavigateTab('privacy')}
            className="text-brand-600 font-black hover:underline"
          >
            حریم خصوصی
          </button>{' '}
          و{' '}
          <button
            onClick={() => onNavigateTab('terms')}
            className="text-brand-600 font-black hover:underline"
          >
            قوانین
          </button>{' '}
          آمده است.
        </p>
      </div>

      {/* Card 4: Platforms & Access */}
      <div className="rounded-2xl border border-slate-200/90 bg-white p-5 sm:p-6 shadow-sm hover:shadow-md transition-shadow">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-50 text-purple-600 border border-purple-100">
            <Building className="h-5 w-5" />
          </div>
          <h2 className="text-base font-black text-slate-900">پلتفرم‌ها و دسترسی</h2>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
          داشبورد وب، اپلیکیشن اندروید (کافه بازار، مایکت و APK مستقیم)، ربات تلگرام و مینی‌اپ. پشتیبانی:{' '}
          <a href="mailto:support@ibo-ts.com" className="text-brand-600 font-mono font-bold hover:underline">
            support@ibo-ts.com
          </a>{' '}
          و{' '}
          <a
            href="https://t.me/IBOTradingSignalsBot"
            target="_blank"
            rel="noopener noreferrer"
            className="text-brand-600 font-mono font-bold hover:underline"
          >
            @IBOTradingSignalsBot
          </a>
          . صفحه رسمی در کافه بازار و مایکت.
        </p>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center justify-center gap-3 pt-4">
        <button
          onClick={() => onNavigateTab('pricing')}
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow text-white px-5 py-2.5 text-xs font-black shadow-md hover:shadow-lg transition-all"
        >
          <Gem className="h-4 w-4" />
          <span>مشاهده پلن‌ها</span>
        </button>
        <button
          onClick={() => onNavigateTab('performance')}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-2.5 text-xs font-black text-slate-700 shadow-sm hover:bg-slate-50 transition-all"
        >
          <TrendingUp className="h-4 w-4 text-brand-600" />
          <span>کارنامه عملکرد</span>
        </button>
        <button
          onClick={() => onNavigateTab('features')}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-2.5 text-xs font-black text-slate-700 shadow-sm hover:bg-slate-50 transition-all"
        >
          <Cpu className="h-4 w-4 text-indigo-600" />
          <span>امکانات سامانه</span>
        </button>
      </div>
    </div>
  );
};
