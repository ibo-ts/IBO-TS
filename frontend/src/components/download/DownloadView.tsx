import React from 'react';
import { useI18n } from '../../i18n';
import { PricingService } from '../../services/pricing';
import {
  Download,
  Smartphone,
  Globe,
  ShieldCheck,
  CheckCircle2,
  ExternalLink,
  HelpCircle
} from '../common/TailwindIcons';

interface DownloadViewProps {
  onBackToDashboard: () => void;
}

export const DownloadView: React.FC<DownloadViewProps> = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';
  const isApk = PricingService.isAndroidApk();
  const market = PricingService.getMarket();
  const isBazaarApk = PricingService.isMyketApp() && market === 'bazaar';
  const isMyketApk = PricingService.isMyketApp() && market === 'myket';
  const showBazaarChannel = !isApk || market === 'bazaar';
  const showMyketChannel = !isApk || market === 'myket';
  const appVersion = (typeof window !== 'undefined' && window.IboApp?.getAppVersion?.()) || '2.6.0';

  return (
    <div className="space-y-8 font-sans">
      {/* Header */}
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-xl font-black text-slate-900 tracking-tight">
          {isEn ? 'Get the IBO-TS Application' : 'دریافت اپلیکیشن IBO-TS'}
        </h1>
        <p className="text-xs text-slate-500">
          {isBazaarApk
            ? (isEn
                ? 'Verified Cafe Bazaar Android edition or Progressive Web App (PWA).'
                : 'نسخه رسمی اندروید کافه‌بازار یا نسخه تحت وب (PWA).')
            : isMyketApk
              ? (isEn
                  ? 'Verified Myket Android edition or Progressive Web App (PWA).'
                  : 'نسخه رسمی اندروید مایکت یا نسخه تحت وب (PWA).')
              : (isEn
                  ? 'Download the native Android APK, install from app stores, or install the Progressive Web App (PWA).'
                  : 'دانلود نسخه بومی اندروید (APK)، استورهای معتبر مایکت و بازار، یا نصب نسخه تحت وب (PWA).')}
        </p>
      </div>

      {/* Hero Badge */}
      <div className="text-center space-y-2 max-w-xl mx-auto">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700 border border-emerald-200">
          <ShieldCheck className="h-4 w-4" />
          <span>{isEn ? `Official Verified Version v${appVersion}` : `نسخه رسمی و تایید شده v${appVersion}`}</span>
        </div>
        <h2 className="text-2xl font-black text-slate-900 tracking-tight">
          {isEn ? 'Smart Trading in Your Pocket' : 'ترید هوشمند در جیب شما'}
        </h2>
        <p className="text-xs text-slate-500 leading-relaxed">
          {isEn
            ? 'Experience automated algorithmic trading, real-time push alerts, and ultra-fast connections across 18 exchanges on your mobile device.'
            : 'معاملات خودکار الگوریتمی، هشدارهای صوتی حد سود و ضرر، و قابلیت اتصال فوق‌سریع به 18 صرافی را بر روی گوشی موبایل خود تجربه کنید.'}
        </p>
      </div>

      {/* Download Channels Stack */}
      <div className="max-w-md mx-auto space-y-3">
        {/* Channel 1: Direct APK Download (hidden in APK) */}
        {!isApk && (
          <a
            id="directApkBtn"
            href="/downloads/ibo-ts-trader.apk"
            download
            className="flex items-center justify-between p-4 rounded-2xl bg-gradient-to-l from-brand-600 to-brand-700 text-white shadow-md hover:shadow-lg transition-all transform hover:-translate-y-0.5"
          >
            <div className="flex items-center gap-3.5">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-800 text-amber-300">
                <Download className="h-6 w-6" />
              </div>
              <div>
                <div className="text-sm font-bold">{isEn ? 'Direct Android APK Download' : 'دانلود مستقیم فایل اندروید (APK)'}</div>
                <div className="text-[11px] text-white/80 font-mono">v{appVersion} (IBO-TS Official Server)</div>
              </div>
            </div>
            <ExternalLink className="h-4 w-4 text-white/70" />
          </a>
        )}

        {/* Channel 2: Cafe Bazaar (hidden in competing store APKs) */}
        {showBazaarChannel && (
          <a
            href="https://cafebazaar.ir/app/com.ibots.trading"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center justify-between p-4 rounded-2xl bg-gradient-to-l from-emerald-600 to-emerald-700 text-white shadow-md hover:shadow-lg transition-all transform hover:-translate-y-0.5"
          >
            <div className="flex items-center gap-3.5">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-800 text-emerald-200">
                <Smartphone className="h-6 w-6" />
              </div>
              <div>
                <div className="text-sm font-bold">{isEn ? 'Download from Cafe Bazaar' : 'دریافت از کافه‌بازار'}</div>
                <div className="text-[11px] text-white/80">{isEn ? 'Automatic installation & verified package' : 'نصب رسمی و پرداخت امن کافه‌بازار'}</div>
              </div>
            </div>
            <ExternalLink className="h-4 w-4 text-white/70" />
          </a>
        )}

        {/* Channel 3: Myket (hidden in competing store APKs) */}
        {showMyketChannel && (
          <a
            href="https://myket.ir/app/com.ibots.trading"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center justify-between p-4 rounded-2xl bg-gradient-to-l from-indigo-600 to-indigo-700 text-white shadow-md hover:shadow-lg transition-all transform hover:-translate-y-0.5"
          >
            <div className="flex items-center gap-3.5">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-800 text-indigo-200">
                <Smartphone className="h-6 w-6" />
              </div>
              <div>
                <div className="text-sm font-bold">{isEn ? 'Download from Myket Store' : 'دریافت از مایکت'}</div>
                <div className="text-[11px] text-white/80">{isEn ? 'Fast updates & store installation' : 'نصب آسان و به‌روزرسانی لحظه‌ای'}</div>
              </div>
            </div>
            <ExternalLink className="h-4 w-4 text-white/70" />
          </a>
        )}

        {/* Channel 4: PWA Web App */}
        <div className="flex items-center justify-between p-4 rounded-2xl border border-slate-200 bg-white text-slate-800 shadow-sm">
          <div className="flex items-center gap-3.5">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-slate-100 text-slate-600">
              <Globe className="h-6 w-6" />
            </div>
            <div>
              <div className="text-sm font-bold">{isEn ? 'Web App (PWA)' : 'نسخه تحت وب (PWA)'}</div>
              <div className="text-[11px] text-slate-400">{isEn ? 'No app store required — Add to Home Screen' : 'بدون نیاز به نصب فایل — افزودن به صفحه اصلی'}</div>
            </div>
          </div>
          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
        </div>
      </div>

      {/* FAQ Section */}
      <div className="max-w-2xl mx-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <HelpCircle className="h-4 w-4 text-brand-600" />
          <h3 className="text-sm font-bold text-slate-900">{isEn ? 'Download & Setup FAQ' : 'سوالات متداول دانلود و نصب'}</h3>
        </div>

        <div className="space-y-3 text-xs leading-relaxed">
          <div className="space-y-1">
            <h4 className="font-bold text-slate-800">{isEn ? 'Is downloading and using the app free?' : 'آیا دانلود و استفاده از اپلیکیشن رایگان است؟'}</h4>
            <p className="text-slate-500">
              {isEn
                ? 'Yes, downloading, installing, and reviewing charts and the dashboard is completely free. Connecting to the auto-trader bot and executing trades requires an active subscription.'
                : 'بله، دانلود، نصب و بررسی نمودارها و قابلیت‌های داشبورد کاملاً رایگان است؛ اتصال به ربات اتوتریدر و اجرای خودکار استراتژی‌ها نیازمند اشتراک فعال می‌باشد.'}
            </p>
          </div>

          {!isBazaarApk && !isMyketApk && (
            <div className="space-y-1">
              <h4 className="font-bold text-slate-800">{isEn ? 'What is required for direct APK installation?' : 'برای نصب مستقیم APK چه کاری باید انجام دهم؟'}</h4>
              <p className="text-slate-500">
                {isEn
                  ? 'Simply permit "Install unknown apps" once in your Android browser settings. All packages are cryptographically signed with the official IBO-TS key.'
                  : 'کافی است پس از دانلود، یک بار اجازه «نصب برنامه‌های ناشناس» را در تنظیمات مرورگر خود تایید کنید. تمامی فایل‌ها دارای امضای امنیتی دیجیتال اختصاصی IBO-TS هستند.'}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
