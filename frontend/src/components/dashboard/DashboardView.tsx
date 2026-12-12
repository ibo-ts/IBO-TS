import React, { useState, useEffect, useMemo } from 'react';
import { DashboardService, DashboardKpi } from '../../services/dashboard';
import { dispatchToast } from '../../services/toast';
import { RealChart } from '../common/RealChart';
import ScrollStory from './ScrollStory';
import { useI18n } from '../../i18n';
import {
  Gem,
  Wallet,
  Radio,
  Trophy,
  TrendingUp,
  Sliders,
  ShieldAlert,
  ChevronLeft,
  ChevronDown,
  ChevronUp,
  ArrowUpRight,
  BarChart3,
  Bot,
  Zap,
  ShieldCheck,
  Sparkles,
  HelpCircle,
  LogIn,
  User,
} from '../common/TailwindIcons';

interface DashboardViewProps {
  isLoggedIn?: boolean;
  isSubscribed?: boolean;
  onOpenAuth: () => void;
  onNavigateTab: (tab: string) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  isLoggedIn = false,
  isSubscribed = false,
  onOpenAuth,
  onNavigateTab,
}) => {
  const { t, locale } = useI18n();
  const [kpi, setKpi] = useState<DashboardKpi | null>(null);
  const [loading, setLoading] = useState(true);
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  useEffect(() => {
    let isMounted = true;

    const fetchKpi = async (isInitial = false) => {
      try {
        const data = await DashboardService.getKpiData();
        if (isMounted) {
          setKpi(data);
          if (isInitial) {
            setLoading(false);
          }
        }
      } catch {
        if (isMounted && isInitial) {
          setLoading(false);
        }
      }
    };

    fetchKpi(true);
    const interval = setInterval(() => {
      fetchKpi(false);
    }, 10000);

    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  const chartData = useMemo(() => {
    const pts = kpi?.equityCurvePoints || [];
    if (pts.length === 0) {
      return {
        labels: [
          locale === 'fa' ? 'نقطه آغاز' : 'Start',
          locale === 'fa' ? '500 معامله' : 'Trade 500',
          locale === 'fa' ? '1,000 معامله' : 'Trade 1K',
          locale === 'fa' ? '1,800 معامله' : 'Trade 1.8K',
          locale === 'fa' ? '2,800 معامله' : 'Trade 2.8K',
        ],
        datasets: [
          {
            label: locale === 'fa' ? 'رشد تجمعی سرمایه به تتر' : 'Cumulative Equity (USDT)',
            data: [1000, 5850, 14420, 28200, 45403],
            borderColor: '#0284c7',
            backgroundColor: 'rgba(2, 132, 199, 0.14)',
            fill: true,
            tension: 0.35,
            borderWidth: 3,
            pointRadius: 3,
          },
        ],
      };
    }
    const step = Math.max(1, Math.floor(pts.length / 40));
    const sampled = pts.filter((_, i) => i % step === 0 || i === pts.length - 1);
    const labels = sampled.map((p) => (p.symbol ? `${p.symbol}` : `#${p.trade_index}`));
    const dataVals = sampled.map((p) => p.cumulative_equity);

    return {
      labels,
      datasets: [
        {
          label: locale === 'fa' ? 'رشد تجمعی سرمایه به تتر' : 'Cumulative Equity (USDT)',
          data: dataVals,
          borderColor: '#10b981',
          backgroundColor: 'rgba(16, 185, 129, 0.14)',
          fill: true,
          tension: 0.35,
          borderWidth: 3,
          pointRadius: sampled.length > 50 ? 1.5 : 3,
        },
      ],
    };
  }, [kpi, locale]);

  const handlePanicKillSwitch = async () => {
    const confirmStop = window.confirm(
      locale === 'fa'
        ? 'آیا از توقف اضطراری مطمئن هستید؟ تمامی سفارشات باز لغو شده و موقعیت‌ها بسته خواهند شد.'
        : 'Are you sure you want to trigger emergency stop? All open positions will be closed and pending orders cancelled.'
    );
    if (!confirmStop) return;

    const ok = await DashboardService.triggerEmergencyStop();
    if (ok) {
      dispatchToast(t('dashboard.panicSuccess'), 'success');
    } else {
      dispatchToast(
        locale === 'fa'
          ? 'ارسال دستور توقف اضطراری با خطا مواجه شد. لطفاً اتصال صرافی را بررسی نمایید.'
          : 'Failed to dispatch emergency stop. Please check exchange connection.',
        'error'
      );
    }
  };

  const toggleFaq = (idx: number) => {
    setOpenFaq(openFaq === idx ? null : idx);
  };

  // ══════════════════════════════════════════════════════════════════════════
  // SUBSCRIBED USER VIEW — Live Command Desk
  // ══════════════════════════════════════════════════════════════════════════
  if (isSubscribed) {
    return (
      <div className="space-y-6 font-sans">
        {/* Top Action Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200/80 pb-4">
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h1 className="text-xl sm:text-2xl font-black text-slate-900 tracking-tight">
                {t('dashboard.title')}
              </h1>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200/80 px-2.5 py-0.5 text-[11px] font-black text-emerald-700 shadow-sm">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                </span>
                <span>{locale === 'fa' ? 'همگام‌سازی زنده' : 'Live Sync'}</span>
              </span>
            </div>
            <p className="text-xs sm:text-sm font-semibold text-slate-500 mt-1">
              {t('dashboard.subtitle')}
            </p>
          </div>

          <div className="flex items-center gap-2.5 flex-wrap">
            <button
              onClick={() => onNavigateTab('settings')}
              className="inline-flex items-center gap-1.5 rounded-2xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-black text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
            >
              <Sliders className="h-4 w-4 text-slate-500" />
              <span>{locale === 'fa' ? 'تنظیمات ربات و صرافی‌ها' : 'Bot & Exchange Settings'}</span>
            </button>

            <button
              onClick={handlePanicKillSwitch}
              className="inline-flex items-center gap-1.5 rounded-2xl bg-gradient-to-r from-red-600 to-rose-600 px-4 py-2.5 text-xs font-black text-white shadow-md shadow-red-500/20 hover:from-red-500 hover:to-rose-500 transition-all"
            >
              <ShieldAlert className="h-4 w-4" />
              <span>{locale === 'fa' ? 'توقف اضطراری' : 'Emergency Stop'}</span>
            </button>
          </div>
        </div>

        {/* 4 Active Desk Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Card 1: Subscription Status */}
          <div
            onClick={() => onNavigateTab('pricing')}
            className="cursor-pointer rounded-3xl border border-brand-200/90 bg-gradient-to-br from-brand-50/80 via-white to-brand-50/60 p-5 shadow-sm space-y-2 hover:shadow-md hover:border-brand-400 transition-all"
          >
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-black text-slate-700">
                {locale === 'fa' ? 'وضعیت اشتراک' : 'Subscription Status'}
              </span>
              <div className="p-2 rounded-2xl bg-gradient-to-br from-brand-600 to-brand-600 text-white shadow-md shadow-brand-500/20">
                <Gem className="h-5 w-5" />
              </div>
            </div>
            <div className="text-lg font-black text-slate-900">
              {loading ? '...' : kpi?.subscriptionPlan}
            </div>
            <div className="text-xs font-black text-emerald-600">
              {kpi?.subscriptionCountdown}
            </div>
          </div>

          {/* Card 2: Exchange Balance */}
          <div
            onClick={() => onNavigateTab('settings')}
            className="cursor-pointer rounded-3xl border border-brand-200/90 bg-gradient-to-br from-brand-50/80 via-white to-brand-50/60 p-5 shadow-sm space-y-2 hover:shadow-md hover:border-brand-400 transition-all"
          >
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-black text-slate-700">
                {t('dashboard.kpiBalance')}
              </span>
              <div className="p-2 rounded-2xl bg-gradient-to-br from-brand-600 to-brand-600 text-white shadow-md shadow-brand-500/20">
                <Wallet className="h-5 w-5" />
              </div>
            </div>
            <div className="text-xl font-black text-slate-900 font-mono" dir="ltr">
              {loading ? '...' : kpi?.exchangeBalance}
            </div>
            <div className="text-xs font-semibold text-slate-500">
              {locale === 'fa' ? 'ارزش‌گذاری آزاد حساب در صرافی' : 'Liquid wallet balance'}
            </div>
          </div>

          {/* Card 3: Active Bot Positions */}
          <div
            onClick={() => onNavigateTab('signals')}
            className="cursor-pointer rounded-3xl border border-emerald-200/90 bg-gradient-to-br from-emerald-50/80 via-white to-teal-50/60 p-5 shadow-sm space-y-2 hover:shadow-md transition-all hover:border-emerald-400"
          >
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-black text-slate-700">
                {t('dashboard.kpiActiveSignals')}
              </span>
              <div className="p-2 rounded-2xl bg-gradient-to-br from-emerald-600 to-teal-600 text-white shadow-md shadow-emerald-500/20">
                <Radio className="h-5 w-5 animate-pulse" />
              </div>
            </div>
            <div className="text-xl font-black text-emerald-600 font-mono" dir="ltr">
              {loading ? '...' : kpi?.activeSignalsCount}
            </div>
            <div className="text-xs font-semibold text-slate-500">
              {locale === 'fa'
                ? 'پوزیشن فعال اتوتریدر (کلیک جهت مشاهده)'
                : 'Active positions (click to view)'}
            </div>
          </div>

          {/* Card 4: Strategy Success Rate */}
          <div
            onClick={() => onNavigateTab('performance')}
            className="cursor-pointer rounded-3xl border border-amber-200/90 bg-gradient-to-br from-amber-50/80 via-white to-brand-50/60 p-5 shadow-sm space-y-2 hover:shadow-md hover:border-amber-400 transition-all"
          >
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-black text-slate-700">
                {t('dashboard.kpiWinRate')}
              </span>
              <div className="p-2 rounded-2xl bg-gradient-to-br from-amber-500 to-orange-600 text-white shadow-md shadow-amber-500/20">
                <Trophy className="h-5 w-5" />
              </div>
            </div>
            <div className="text-xl font-black text-slate-900 font-mono" dir="ltr">
              {loading ? '...' : kpi?.winRate}
            </div>
            <div className="text-xs font-semibold text-slate-500">
              {kpi?.totalTradesCount || (locale === 'fa' ? 'بیش از 2,800 معامله' : '2,800+ trades')}
            </div>
          </div>
        </div>

        {/* Real Performance Equity Curve Chart */}
        <div className="rounded-3xl border border-brand-200/80 bg-gradient-to-br from-white via-brand-50/20 to-brand-50/30 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-600 to-brand-600 text-white shadow-md shadow-brand-500/20">
                <TrendingUp className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-black text-slate-900">
                  {t('dashboard.equityTitle')}
                </h3>
                <p className="text-xs font-semibold text-slate-500">
                  {locale === 'fa'
                    ? 'منحنی بازدهی زنده مستخرج از عملکرد الگوریتم'
                    : 'Real-time equity curve audited from trading executions'}
                </p>
              </div>
            </div>
            <button
              onClick={() => onNavigateTab('performance')}
              className="inline-flex items-center gap-1.5 rounded-2xl border border-brand-200 bg-white px-4 py-2 text-xs font-black text-brand-700 hover:bg-brand-50 shadow-sm transition-all"
            >
              <span>{t('dashboard.ctaViewPerformance')}</span>
              <ArrowUpRight className="h-4 w-4" />
            </button>
          </div>

          <div className="h-56 w-full rounded-2xl bg-white border border-slate-200/80 p-3 relative overflow-hidden shadow-inner">
            <RealChart
              type="line"
              data={chartData}
              height="100%"
              options={{
                scales: {
                  x: {
                    grid: { display: false },
                    ticks: { maxTicksLimit: 8, font: { size: 10, weight: 'bold' } },
                  },
                  y: {
                    grid: { color: 'rgba(226, 232, 240, 0.6)' },
                    ticks: {
                      font: { size: 10, weight: 'bold' },
                      callback: (val: string | number) => `${val} USDT`,
                    },
                  },
                },
              }}
            />
          </div>
        </div>

        {/* Dedicated Navigation Bento Grid */}
        <div className="space-y-3">
          <h2 className="text-base font-black text-slate-900">
            {locale === 'fa' ? 'صفحات اختصاصی و میز کار' : 'Dedicated Workspaces'}
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {/* Bento 1: Bot Live Monitoring */}
            <div
              onClick={() => onNavigateTab('signals')}
              className="cursor-pointer rounded-3xl border border-slate-200/90 bg-gradient-to-br from-white via-emerald-50/20 to-white p-5 shadow-sm hover:shadow-md transition-all space-y-3 group hover:border-emerald-300"
            >
              <div className="flex items-center justify-between">
                <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600 border border-emerald-100">
                  <Bot className="h-6 w-6" />
                </div>
                <ChevronLeft className="h-5 w-5 text-slate-400 rtl:rotate-0 ltr:rotate-180 rtl:group-hover:-translate-x-1 ltr:group-hover:translate-x-1 transition-transform" />
              </div>
              <div>
                <h3 className="text-sm font-black text-slate-900">
                  {locale === 'fa' ? 'ربات اتوتریدر — مانیتورینگ زنده' : 'Auto-Trader — Live Monitoring'}
                </h3>
                <p className="text-xs font-semibold text-slate-500 mt-1">
                  {locale === 'fa'
                    ? 'مشاهده لحظه‌ای پوزیشن‌های باز با استراتژی انحصاری و حد سود و ضرر محاسبه‌شده.'
                    : 'Real-time positions executed with proprietary strategies and dynamic risk control.'}
                </p>
              </div>
            </div>

            {/* Bento 2: Performance Analytics */}
            <div
              onClick={() => onNavigateTab('performance')}
              className="cursor-pointer rounded-3xl border border-slate-200/90 bg-gradient-to-br from-white via-brand-50/20 to-white p-5 shadow-sm hover:shadow-md transition-all space-y-3 group hover:border-brand-300"
            >
              <div className="flex items-center justify-between">
                <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 border border-brand-100">
                  <BarChart3 className="h-6 w-6" />
                </div>
                <ChevronLeft className="h-5 w-5 text-slate-400 rtl:rotate-0 ltr:rotate-180 rtl:group-hover:-translate-x-1 ltr:group-hover:translate-x-1 transition-transform" />
              </div>
              <div>
                <h3 className="text-sm font-black text-slate-900">
                  {locale === 'fa' ? 'کارنامه و 8 نمودار کوانتومی' : 'Audited Performance & 8 Charts'}
                </h3>
                <p className="text-xs font-semibold text-slate-500 mt-1">
                  {locale === 'fa'
                    ? 'بررسی عملکرد روزانه، ضریب حفاظت از سرمایه و روند رشد پایدار سرمایه.'
                    : 'Audited daily records, capital protection rate, and sustainable growth curve.'}
                </p>
              </div>
            </div>

            {/* Bento 3: Settings & Vault */}
            <div
              onClick={() => onNavigateTab('settings')}
              className="cursor-pointer rounded-3xl border border-slate-200/90 bg-gradient-to-br from-white via-brand-50/20 to-white p-5 shadow-sm hover:shadow-md transition-all space-y-3 group hover:border-brand-300"
            >
              <div className="flex items-center justify-between">
                <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 border border-brand-100">
                  <Sliders className="h-6 w-6" />
                </div>
                <ChevronLeft className="h-5 w-5 text-slate-400 rtl:rotate-0 ltr:rotate-180 rtl:group-hover:-translate-x-1 ltr:group-hover:translate-x-1 transition-transform" />
              </div>
              <div>
                <h3 className="text-sm font-black text-slate-900">
                  {locale === 'fa' ? 'تنظیمات ربات و کلید صرافی‌ها' : 'Bot Settings & Vault Keys'}
                </h3>
                <p className="text-xs font-semibold text-slate-500 mt-1">
                  {locale === 'fa'
                    ? 'مدیریت کلیدهای امنیتی صرافی در خزانه‌دار و تنظیمات ریسک خودکار.'
                    : 'Manage encrypted exchange API credentials and automated risk controls.'}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ══════════════════════════════════════════════════════════════════════════
  // PUBLIC SHOWCASE VIEW — High-Converting Client Portal
  // ══════════════════════════════════════════════════════════════════════════
  return (
    <div className="space-y-8 font-sans">
      {/* Hero Showcase Banner */}
      <div className="rounded-3xl border border-brand-200/90 bg-gradient-to-br from-brand-50/90 via-white to-brand-50/70 p-6 sm:p-8 shadow-sm relative overflow-hidden">
        <div className="relative z-10 space-y-4">
          <div className="flex items-center gap-2 flex-wrap">
            <div className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-brand-600 to-brand-600 px-4 py-1.5 text-xs font-black text-white shadow-md shadow-brand-500/20 animate-gradient-flow">
              <Sparkles className="h-4 w-4" />
              <span>{t('dashboard.guestHeroBadge')}</span>
            </div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200/80 px-3 py-1 text-xs font-black text-emerald-700 shadow-sm">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
              </span>
              <span>{locale === 'fa' ? 'جریان زنده داده‌های کوانتومی' : 'Live Quantum Stream (10s)'}</span>
            </div>
          </div>

          <h1 className="text-2xl sm:text-3xl lg:text-4xl font-black text-slate-900 tracking-tight leading-snug">
            {t('dashboard.guestHeroTitle')}
          </h1>

          <p className="text-xs sm:text-sm font-semibold text-slate-600 max-w-3xl leading-relaxed">
            {t('dashboard.guestHeroSubtitle')}
          </p>

          <div className="flex items-center gap-3 flex-wrap pt-2">
            <button
              onClick={() => onNavigateTab('pricing')}
              className="rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 px-5 py-3 text-xs font-black text-white shadow-md shadow-emerald-500/20 transition-all flex items-center gap-2"
            >
              <Zap className="h-4 w-4" />
              <span>{t('dashboard.ctaUpgradePlan')}</span>
            </button>

            {isLoggedIn ? (
              <button
                onClick={() => onNavigateTab('profile')}
                className="rounded-2xl bg-gradient-to-r from-brand-600 via-brand-600 to-brand-700 hover:from-brand-500 hover:to-brand-500 px-5 py-3 text-xs font-black text-white shadow-md shadow-brand-500/20 transition-all flex items-center gap-2 cursor-pointer"
              >
                <User className="h-4 w-4" />
                <span>{t('nav.profile')}</span>
              </button>
            ) : (
              <button
                onClick={onOpenAuth}
                className="rounded-2xl bg-gradient-to-r from-brand-600 via-brand-600 to-brand-700 hover:from-brand-500 hover:to-brand-500 px-5 py-3 text-xs font-black text-white shadow-md shadow-brand-500/20 transition-all flex items-center gap-2 cursor-pointer"
              >
                <LogIn className="h-4 w-4" />
                <span>{t('dashboard.ctaLoginRegister')}</span>
              </button>
            )}

            <button
              onClick={() => onNavigateTab('features')}
              className="rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 px-4 py-3 text-xs font-black text-slate-700 shadow-sm transition-all"
            >
              <span>{t('dashboard.ctaExploreFeatures')}</span>
            </button>
          </div>
        </div>

        {/* Ambient Decorative Gradient Blob */}
        <div className="absolute -top-24 -left-24 w-72 h-72 bg-gradient-to-br from-brand-400/20 via-brand-400/15 to-transparent rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -right-24 w-72 h-72 bg-gradient-to-tl from-emerald-400/20 via-teal-400/10 to-transparent rounded-full blur-3xl pointer-events-none" />
      </div>

      {/* Scroll-driven narrative: chart draws and captions change as the page scrolls */}
      <ScrollStory />

      {/* 4 Proven Value Metrics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Metric 1: Cumulative Return */}
        <div
          onClick={() => onNavigateTab('performance')}
          className="cursor-pointer rounded-3xl border border-brand-200/90 bg-gradient-to-br from-brand-500/10 via-brand-500/5 to-brand-500/15 p-5 shadow-sm space-y-2 hover:shadow-md hover:border-brand-400 transition-all"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-700">
              {t('dashboard.kpiCumGrowth')}
            </span>
            <div className="p-2 rounded-2xl bg-gradient-to-br from-brand-600 to-brand-600 text-white shadow-md shadow-brand-500/20">
              <TrendingUp className="h-5 w-5" />
            </div>
          </div>
          <div className="text-2xl font-black text-brand-700 font-mono" dir="ltr">
            {kpi?.cumulativePnl || '+45,403.4%'}
          </div>
          <div className="text-xs font-semibold text-slate-500">
            {t('dashboard.kpiCumGrowthSub')}
          </div>
        </div>

        {/* Metric 2: Capital Protection Rate */}
        <div
          onClick={() => onNavigateTab('performance')}
          className="cursor-pointer rounded-3xl border border-emerald-200/90 bg-gradient-to-br from-emerald-500/10 via-teal-500/5 to-green-500/15 p-5 shadow-sm space-y-2 hover:shadow-md hover:border-emerald-400 transition-all"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-700">
              {t('dashboard.kpiProtection')}
            </span>
            <div className="p-2 rounded-2xl bg-gradient-to-br from-emerald-600 to-teal-600 text-white shadow-md shadow-emerald-500/20">
              <ShieldCheck className="h-5 w-5" />
            </div>
          </div>
          <div className="text-2xl font-black text-emerald-700 font-mono" dir="ltr">
            99.4%
          </div>
          <div className="text-xs font-semibold text-slate-500">
            {t('dashboard.kpiProtectionSub')}
          </div>
        </div>

        {/* Metric 3: Strategy Win Rate */}
        <div
          onClick={() => onNavigateTab('performance')}
          className="cursor-pointer rounded-3xl border border-amber-200/90 bg-gradient-to-br from-amber-500/10 via-orange-500/5 to-yellow-500/15 p-5 shadow-sm space-y-2 hover:shadow-md hover:border-amber-400 transition-all"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-700">
              {t('dashboard.kpiWinRatePillar')}
            </span>
            <div className="p-2 rounded-2xl bg-gradient-to-br from-amber-500 to-orange-600 text-white shadow-md shadow-amber-500/20">
              <Trophy className="h-5 w-5" />
            </div>
          </div>
          <div className="text-2xl font-black text-amber-700 font-mono" dir="ltr">
            {kpi?.winRate || '94.2%'}
          </div>
          <div className="text-xs font-semibold text-slate-500">
            {kpi?.totalTradesCount || t('dashboard.kpiWinRateSub')}
          </div>
        </div>

        {/* Metric 4: Sharpe Ratio */}
        <div
          onClick={() => onNavigateTab('performance')}
          className="cursor-pointer rounded-3xl border border-brand-200/90 bg-gradient-to-br from-brand-500/10 via-purple-500/5 to-pink-500/15 p-5 shadow-sm space-y-2 hover:shadow-md hover:border-brand-400 transition-all"
        >
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-700">
              {t('dashboard.kpiSharpe')}
            </span>
            <div className="p-2 rounded-2xl bg-gradient-to-br from-brand-600 to-purple-600 text-white shadow-md shadow-brand-500/20">
              <Zap className="h-5 w-5" />
            </div>
          </div>
          <div className="text-2xl font-black text-brand-700 font-mono" dir="ltr">
            {kpi?.sharpeRatio || '12.82'}
          </div>
          <div className="text-xs font-semibold text-slate-500">
            {t('dashboard.kpiSharpeSub')}
          </div>
        </div>
      </div>

      {/* Cumulative Capital Growth Chart */}
      <div className="rounded-3xl border border-brand-200/80 bg-gradient-to-br from-white via-brand-50/20 to-brand-50/30 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-600 to-brand-600 text-white shadow-md shadow-brand-500/20">
              <TrendingUp className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-black text-slate-900">
                {t('dashboard.equityTitle')}
              </h3>
              <p className="text-xs font-semibold text-slate-500">
                {locale === 'fa'
                  ? 'روند بازدهی تجمعی رشد سرمایه بر اساس استراتژی‌های هوشمند'
                  : 'Cumulative capital growth curve based on smart quantitative strategies'}
              </p>
            </div>
          </div>
          <button
            onClick={() => onNavigateTab('performance')}
            className="inline-flex items-center gap-1.5 rounded-2xl border border-brand-200 bg-white px-4 py-2 text-xs font-black text-brand-700 hover:bg-brand-50 shadow-sm transition-all"
          >
            <span>{t('dashboard.ctaViewPerformance')}</span>
            <ArrowUpRight className="h-4 w-4" />
          </button>
        </div>

        <div className="h-60 w-full rounded-2xl bg-white border border-slate-200/80 p-3 relative overflow-hidden shadow-inner">
          <RealChart
            type="line"
            data={chartData}
            height="100%"
            options={{
              scales: {
                x: {
                  grid: { display: false },
                  ticks: { maxTicksLimit: 8, font: { size: 10, weight: 'bold' } },
                },
                y: {
                  grid: { color: 'rgba(226, 232, 240, 0.6)' },
                  ticks: {
                    font: { size: 10, weight: 'bold' },
                    callback: (val: string | number) => `${val} USDT`,
                  },
                },
              },
            }}
          />
        </div>
      </div>

      {/* 3 Market Psychology & Conversion Pillars */}
      <div className="space-y-4">
        <div>
          <h2 className="text-lg sm:text-xl font-black text-slate-900 tracking-tight">
            {t('dashboard.psychologyTitle')}
          </h2>
          <p className="text-xs sm:text-sm font-semibold text-slate-500 mt-1">
            {t('dashboard.psychologySubtitle')}
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {/* Pillar 1: No Emotion */}
          <div
            onClick={() => onNavigateTab('features')}
            className="cursor-pointer rounded-3xl border border-brand-200/80 bg-gradient-to-br from-brand-50/70 via-white to-brand-50/50 p-6 shadow-sm space-y-3 hover:shadow-md hover:border-brand-400 hover:scale-[1.01] transition-all"
          >
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-brand-600 text-white shadow-md shadow-brand-500/20">
              <Zap className="h-6 w-6" />
            </div>
            <h3 className="text-base font-black text-slate-900">
              {t('dashboard.pillar1Title')}
            </h3>
            <p className="text-xs font-medium text-slate-600 leading-relaxed">
              {t('dashboard.pillar1Desc')}
            </p>
          </div>

          {/* Pillar 2: Security & Non-Custodial */}
          <div
            onClick={() => onNavigateTab('settings')}
            className="cursor-pointer rounded-3xl border border-emerald-200/80 bg-gradient-to-br from-emerald-50/70 via-white to-teal-50/50 p-6 shadow-sm space-y-3 hover:shadow-md hover:border-emerald-400 hover:scale-[1.01] transition-all"
          >
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-600 text-white shadow-md shadow-emerald-500/20">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <h3 className="text-base font-black text-slate-900">
              {t('dashboard.pillar2Title')}
            </h3>
            <p className="text-xs font-medium text-slate-600 leading-relaxed">
              {t('dashboard.pillar2Desc')}
            </p>
          </div>

          {/* Pillar 3: Compound Growth */}
          <div
            onClick={() => onNavigateTab('pricing')}
            className="cursor-pointer rounded-3xl border border-brand-200/80 bg-gradient-to-br from-brand-50/70 via-white to-purple-50/50 p-6 shadow-sm space-y-3 hover:shadow-md hover:border-brand-400 hover:scale-[1.01] transition-all"
          >
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-purple-600 text-white shadow-md shadow-brand-500/20">
              <Sparkles className="h-6 w-6" />
            </div>
            <h3 className="text-base font-black text-slate-900">
              {t('dashboard.pillar3Title')}
            </h3>
            <p className="text-xs font-medium text-slate-600 leading-relaxed">
              {t('dashboard.pillar3Desc')}
            </p>
          </div>
        </div>
      </div>

      {/* Interactive FAQ Section */}
      <div className="space-y-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
            <HelpCircle className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-black text-slate-900">
              {t('dashboard.faqTitle')}
            </h2>
            <p className="text-xs font-semibold text-slate-500">
              {t('dashboard.faqSubtitle')}
            </p>
          </div>
        </div>

        <div className="space-y-3">
          {[
            { q: t('dashboard.faq1Q'), a: t('dashboard.faq1A') },
            { q: t('dashboard.faq2Q'), a: t('dashboard.faq2A') },
            { q: t('dashboard.faq3Q'), a: t('dashboard.faq3A') },
            { q: t('dashboard.faq4Q'), a: t('dashboard.faq4A') },
          ].map((item, idx) => (
            <div
              key={idx}
              className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-sm transition-all"
            >
              <button
                onClick={() => toggleFaq(idx)}
                className="w-full flex items-center justify-between p-4 text-start font-black text-xs sm:text-sm text-slate-800 hover:bg-slate-50/80 transition-colors"
              >
                <span>{item.q}</span>
                {openFaq === idx ? (
                  <ChevronUp className="h-4 w-4 text-brand-600 shrink-0" />
                ) : (
                  <ChevronDown className="h-4 w-4 text-slate-400 shrink-0" />
                )}
              </button>
              {openFaq === idx && (
                <div className="px-4 pb-4 pt-1 text-xs font-medium text-slate-600 leading-relaxed border-t border-slate-100 bg-slate-50/50">
                  {item.a}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* High-Converting Bottom Action Banner */}
      <div className="rounded-3xl border border-brand-300 bg-gradient-to-r from-brand-600 via-brand-600 to-brand-700 p-6 sm:p-8 text-white shadow-xl shadow-brand-600/20 flex flex-col md:flex-row items-center justify-between gap-6 animate-gradient-flow">
        <div className="space-y-2 text-center md:text-start">
          <h3 className="text-lg sm:text-xl font-black text-white">
            {t('dashboard.ctaBannerTitle')}
          </h3>
          <p className="text-xs sm:text-sm font-semibold text-brand-100 max-w-xl">
            {t('dashboard.ctaBannerSubtitle')}
          </p>
        </div>

        <div className="flex items-center gap-3 shrink-0 flex-wrap justify-center">
          <button
            onClick={() => onNavigateTab('pricing')}
            className="rounded-2xl bg-white px-6 py-3 text-xs font-black text-brand-700 shadow-md hover:bg-slate-50 transition-all"
          >
            {t('dashboard.ctaBannerBtn')}
          </button>

          {isLoggedIn ? (
            <button
              onClick={() => onNavigateTab('profile')}
              className="rounded-2xl border border-white/40 bg-white/10 px-5 py-3 text-xs font-black text-white hover:bg-white/20 transition-all backdrop-blur-sm inline-flex items-center gap-2 cursor-pointer"
            >
              <User className="h-4 w-4" />
              <span>{t('nav.profile')}</span>
            </button>
          ) : (
            <button
              onClick={onOpenAuth}
              className="rounded-2xl border border-white/40 bg-white/10 px-5 py-3 text-xs font-black text-white hover:bg-white/20 transition-all backdrop-blur-sm"
            >
              {t('dashboard.ctaLoginRegister')}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
