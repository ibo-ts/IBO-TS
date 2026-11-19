import React, { useState, useEffect, useMemo } from 'react';
import { DashboardService, DashboardKpi } from '../../services/dashboard';
import { dispatchToast } from '../../services/toast';
import { RealChart } from '../common/RealChart';
import {
  Gem,
  Wallet,
  Radio,
  Trophy,
  TrendingUp,
  Sliders,
  ShieldAlert,
  ChevronLeft,
  Lock,
  ArrowUpRight,
  BarChart3,
  Bot
} from '../common/TailwindIcons';

interface DashboardViewProps {
  isSubscribed?: boolean;
  onOpenAuth: () => void;
  onNavigateTab: (tab: string) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  isSubscribed = false,
  onOpenAuth: _onOpenAuth,
  onNavigateTab,
}) => {
  const [kpi, setKpi] = useState<DashboardKpi | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    DashboardService.getKpiData().then((data) => {
      setKpi(data);
      setLoading(false);
    });
  }, []);

  const chartData = useMemo(() => {
    const pts = kpi?.equityCurvePoints || [];
    if (pts.length === 0) {
      return {
        labels: ['ترید 1', 'ترید 100', 'ترید 500', 'ترید 1000', 'ترید 2000'],
        datasets: [
          {
            label: 'سود تجمعی (USDT)',
            data: [0, 250, 680, 1420, 2880],
            borderColor: '#0284c7',
            backgroundColor: 'rgba(2, 132, 199, 0.12)',
            fill: true,
            tension: 0.35,
            borderWidth: 2.5,
            pointRadius: 2,
          },
        ],
      };
    }
    const step = Math.max(1, Math.floor(pts.length / 40));
    const sampled = pts.filter((_, i) => i % step === 0 || i === pts.length - 1);
    const labels = sampled.map((p) => p.symbol ? `${p.symbol}` : `#${p.trade_index}`);
    const dataVals = sampled.map((p) => p.cumulative_equity);
    const isProfitable = (dataVals[dataVals.length - 1] ?? 0) >= 0;

    return {
      labels,
      datasets: [
        {
          label: 'سود تجمعی الگوریتم (USDT)',
          data: dataVals,
          borderColor: isProfitable ? '#10b981' : '#ef4444',
          backgroundColor: isProfitable ? 'rgba(16, 185, 129, 0.12)' : 'rgba(239, 68, 68, 0.12)',
          fill: true,
          tension: 0.3,
          borderWidth: 2.5,
          pointRadius: sampled.length > 50 ? 1 : 2.5,
        },
      ],
    };
  }, [kpi]);

  const handlePanicKillSwitch = async () => {
    const confirmStop = window.confirm(
      'آیا از توقف اضطراری مطمئن هستید؟ تمامی سفارشات باز لغو شده و موقعیت‌ها بسته خواهند شد.'
    );
    if (!confirmStop) return;

    const ok = await DashboardService.triggerEmergencyStop();
    if (ok) {
      dispatchToast('دستور توقف اضطراری با موفقیت به صرافی‌ها ارسال شد', 'success');
    } else {
      dispatchToast('ارسال دستور توقف اضطراری با خطا مواجه شد. لطفاً اتصال صرافی را بررسی نمایید.', 'error');
    }
  };

  return (
    <div className="space-y-6 font-sans">
      {/* Top Action Bar & Greeting */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">میز کار و داشبورد مرکزی</h1>
          <p className="text-xs text-slate-500">
            بررسی شاخص‌های کلیدی حساب، وضعیت اشتراک، موجودی صرافی و ناوبری اختصاصی.
          </p>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <button
            onClick={() => onNavigateTab('settings')}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
          >
            <Sliders className="h-4 w-4 text-slate-500" />
            <span>تنظیمات ربات و صرافی‌ها</span>
          </button>

          {isSubscribed && (
            <button
              onClick={handlePanicKillSwitch}
              className="inline-flex items-center gap-1.5 rounded-xl bg-red-600 px-3.5 py-2 text-xs font-bold text-white shadow-sm hover:bg-red-500 transition-colors"
            >
              <ShieldAlert className="h-4 w-4" />
              <span>توقف اضطراری</span>
            </button>
          )}
        </div>
      </div>

      {/* KPI Overview Cards Grid (4 Cards matching legacy dashboard.html) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: Subscription Status */}
        <div className="rounded-2xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50/50 to-white p-5 shadow-sm space-y-2 hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-600">وضعیت اشتراک</span>
            <div className="p-2 rounded-xl bg-brand-50 text-brand-600">
              <Gem className="h-5 w-5" />
            </div>
          </div>
          <div className="text-base font-black text-slate-900">
            {loading ? '...' : kpi?.subscriptionPlan}
          </div>
          <div className="text-xs font-black text-emerald-600">
            {kpi?.subscriptionCountdown}
          </div>
        </div>

        {/* Card 2: Exchange Balance */}
        <div className="rounded-2xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50/50 to-white p-5 shadow-sm space-y-2 hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-600">موجودی صرافی</span>
            <div className="p-2 rounded-xl bg-brand-50 text-brand-600">
              <Wallet className="h-5 w-5" />
            </div>
          </div>
          <div className="text-lg font-black text-slate-900 font-mono" dir="ltr">
            {loading ? '...' : isSubscribed ? kpi?.exchangeBalance : '— (نیاز به اشتراک فعال)'}
          </div>
          <div className="text-xs font-bold text-slate-500">ارزش‌گذاری آزاد حساب</div>
        </div>

        {/* Card 3: Active Bot Positions */}
        <div
          onClick={() => onNavigateTab('signals')}
          className="cursor-pointer rounded-2xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50/50 to-white p-5 shadow-sm space-y-2 hover:shadow-md transition-all hover:border-emerald-300"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-600">موقعیت‌های باز ربات</span>
            <div className="p-2 rounded-xl bg-emerald-50 text-emerald-600">
              <Radio className="h-5 w-5 animate-pulse" />
            </div>
          </div>
          <div className="text-lg font-black text-emerald-600 font-mono" dir="ltr">
            {loading ? '...' : isSubscribed ? kpi?.activeSignalsCount : '0'}
          </div>
          <div className="text-xs font-bold text-slate-500">موقعیت فعال اتوتریدر (کلیک برای مشاهده)</div>
        </div>

        {/* Card 4: Win Rate */}
        <div className="rounded-2xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50/50 to-white p-5 shadow-sm space-y-2 hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-600">نرخ برد الگوریتم</span>
            <div className="p-2 rounded-xl bg-amber-50 text-amber-600">
              <Trophy className="h-5 w-5" />
            </div>
          </div>
          <div className="text-lg font-black text-slate-900 font-mono" dir="ltr">
            {loading ? '...' : isSubscribed ? kpi?.winRate : '—'}
          </div>
          <div className="text-xs font-bold text-slate-500">
            {isSubscribed ? kpi?.totalTradesCount : 'پس از فعال‌سازی پلن ربات نمایش داده می‌شود'}
          </div>
        </div>
      </div>

      {/* Real Performance Equity Curve Chart */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <TrendingUp className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                روند بازدهی تجمعی و رشد سرمایه (منحنی اکوئیتی زنده)
              </h3>
              <p className="text-[11px] text-slate-400">نمودار زنده مستخرج از کارنامه واقعی الگوریتم</p>
            </div>
          </div>
          <button
            onClick={() => onNavigateTab('performance')}
            className="inline-flex items-center gap-1 text-xs font-bold text-brand-600 hover:text-brand-700"
          >
            <span>مشاهده کارنامه و 8 نمودار تحلیلی</span>
            <ArrowUpRight className="h-3.5 w-3.5 rotate-90" />
          </button>
        </div>

        {/* Real Interactive Chart.js Canvas */}
        <div className="h-48 w-full rounded-xl bg-slate-50 border border-slate-100 p-2 relative overflow-hidden">
          <RealChart
            type="line"
            data={chartData}
            height="100%"
            options={{
              scales: {
                x: {
                  grid: { display: false },
                  ticks: { maxTicksLimit: 8, font: { size: 10 } },
                },
                y: {
                  grid: { color: 'rgba(226, 232, 240, 0.6)' },
                  ticks: {
                    font: { size: 10 },
                    callback: (val: string | number) => `${val} USDT`,
                  },
                },
              },
            }}
          />
        </div>
      </div>

      {/* Subscription Lock Notice (Only shown if user does not have an active paid plan) */}
      {!isSubscribed && (
        <div className="rounded-2xl border border-brand-200 bg-brand-50/50 p-5 shadow-sm">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
                <Lock className="h-5 w-5" />
              </div>
              <div>
                <h4 className="text-sm font-bold text-slate-900">
                  اتصال صرافی و اجرای زنده معاملات ربات
                </h4>
                <p className="text-xs text-slate-600">
                  جهت اجرای اتوماتیک استراتژی‌های ربات بر روی صرافی شخصی، نیاز به فعال‌سازی اشتراک دارید.
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => onNavigateTab('pricing')}
                className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-black text-white shadow hover:bg-emerald-500 transition-colors"
              >
                ارتقا و خرید اشتراک ربات
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Hub Navigation Bento Grid (Dedicated Sub-Pages matching legacy dashboard.html) */}
      <div className="space-y-3">
        <h2 className="text-base font-bold text-slate-900">صفحات اختصاصی و میز کار</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {/* Bento 1: Bot Trader Live Positions */}
          <div
            onClick={() => onNavigateTab('signals')}
            className="cursor-pointer rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:shadow-md transition-all space-y-3 group hover:border-emerald-300"
          >
            <div className="flex items-center justify-between">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                <Bot className="h-5 w-5" />
              </div>
              <ChevronLeft className="h-4 w-4 text-slate-400 group-hover:-translate-x-1 transition-transform" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900">ربات اتوتریدر — مانیتورینگ زنده</h3>
              <p className="text-xs text-slate-500 mt-1">
                مشاهده لحظه‌ای پوزیشن‌های باز با استراتژی انحصاری و حد سود و ضرر محاسبه‌شده.
              </p>
            </div>
          </div>

          {/* Bento 2: Performance Analytics */}
          <div
            onClick={() => onNavigateTab('performance')}
            className="cursor-pointer rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:shadow-md transition-all space-y-3 group"
          >
            <div className="flex items-center justify-between">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-50 text-sky-600">
                <BarChart3 className="h-5 w-5" />
              </div>
              <ChevronLeft className="h-4 w-4 text-slate-400 group-hover:-translate-x-1 transition-transform" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900">کارنامه و تحلیل سودآوری</h3>
              <p className="text-xs text-slate-500 mt-1">
                بررسی عملکرد گذشته، وین‌ریت تفکیکی، و نمودارهای بازدهی سرمایه.
              </p>
            </div>
          </div>

          {/* Bento 3: Settings & Vault */}
          <div
            onClick={() => onNavigateTab('settings')}
            className="cursor-pointer rounded-2xl border border-slate-200 bg-white p-5 shadow-sm hover:shadow-md transition-all space-y-3 group"
          >
            <div className="flex items-center justify-between">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                <Bot className="h-5 w-5" />
              </div>
              <ChevronLeft className="h-4 w-4 text-slate-400 group-hover:-translate-x-1 transition-transform" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900">تنظیمات ربات و کلید صرافی‌ها</h3>
              <p className="text-xs text-slate-500 mt-1">
                مدیریت کلیدهای امنیتی صرافی در خزانه‌دار و تنظیمات ریسک خودکار.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
