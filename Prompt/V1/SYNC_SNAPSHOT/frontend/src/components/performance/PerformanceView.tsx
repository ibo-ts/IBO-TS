import React, { useState } from 'react';
import { PerformanceService, DailyPerformanceItem } from '../../services/performance';
import {
  TrendingUp,
  BarChart2,
  PieChart,
  Activity,
  ArrowRight
} from 'lucide-react';

interface PerformanceViewProps {
  onBackToDashboard: () => void;
}

export const PerformanceView: React.FC<PerformanceViewProps> = ({ onBackToDashboard }) => {
  const [timeframe, setTimeframe] = useState<'1h' | '4h' | '1d' | 'all'>('all');
  const [dailyData] = useState<DailyPerformanceItem[]>(PerformanceService.getDailyHistory());

  return (
    <div className="space-y-6 font-sans">
      {/* Header & Back */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            کارنامه واقعی و آنالیز ۸ گانه کوانتومی
          </h1>
          <p className="text-xs text-slate-500">
            نرخ برد، سود و زیان قطعی، نمودارهای تخصصی و گزارش شفاف معاملات بر مبنای ۱۸ صرافی.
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

      {/* Timeframe Filter Buttons */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          onClick={() => setTimeframe('1h')}
          className={`rounded-xl px-4 py-2 text-xs font-bold transition-all ${
            timeframe === '1h'
              ? 'bg-amber-500 text-white shadow-sm'
              : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
          }`}
        >
          تایم‌فریم ۱ ساعته (1h)
        </button>
        <button
          onClick={() => setTimeframe('4h')}
          className={`rounded-xl px-4 py-2 text-xs font-bold transition-all ${
            timeframe === '4h'
              ? 'bg-sky-600 text-white shadow-sm'
              : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
          }`}
        >
          تایم‌فریم ۴ ساعته (4h)
        </button>
        <button
          onClick={() => setTimeframe('1d')}
          className={`rounded-xl px-4 py-2 text-xs font-bold transition-all ${
            timeframe === '1d'
              ? 'bg-indigo-600 text-white shadow-sm'
              : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
          }`}
        >
          تایم‌فریم روزانه (1d)
        </button>
        <button
          onClick={() => setTimeframe('all')}
          className={`rounded-xl px-4 py-2 text-xs font-bold transition-all ${
            timeframe === 'all'
              ? 'bg-slate-900 text-white shadow-sm'
              : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
          }`}
        >
          کل تاریخچه معاملات (ALL)
        </button>
      </div>

      {/* 4 Primary Analytical Visual Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Chart 1: Equity Curve */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-emerald-600" />
              <h3 className="text-sm font-bold text-slate-900">منحنی رشد سرمایه (Equity Curve)</h3>
            </div>
            <span className="text-[11px] font-bold font-mono text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded">
              +142.8% Total
            </span>
          </div>
          <div className="h-48 w-full bg-slate-50 rounded-xl flex items-center justify-center p-3">
            <svg className="w-full h-full" viewBox="0 0 400 120" preserveAspectRatio="none">
              <path
                d="M0,100 Q60,95 100,75 T200,50 T300,25 T400,5"
                fill="none"
                stroke="#10b981"
                strokeWidth="2.5"
              />
            </svg>
          </div>
        </div>

        {/* Chart 2: Win/Loss Ratio */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <PieChart className="h-4 w-4 text-brand-600" />
              <h3 className="text-sm font-bold text-slate-900">نسبت معاملات سودده به زیان‌ده</h3>
            </div>
            <span className="text-[11px] font-bold font-mono text-brand-600 bg-brand-50 px-2 py-0.5 rounded">
              83.5% Win Rate
            </span>
          </div>
          <div className="h-48 w-full bg-slate-50 rounded-xl flex items-center justify-center gap-6 p-4">
            <div className="text-center">
              <div className="text-2xl font-black text-emerald-600 font-mono">43,791</div>
              <div className="text-xs text-slate-500 font-semibold mt-1">ترید موفق (Win)</div>
            </div>
            <div className="h-12 w-[1px] bg-slate-200" />
            <div className="text-center">
              <div className="text-2xl font-black text-red-500 font-mono">8,654</div>
              <div className="text-xs text-slate-500 font-semibold mt-1">ترید ناموفق (Loss)</div>
            </div>
          </div>
        </div>

        {/* Chart 3: Profit Factor */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <BarChart2 className="h-4 w-4 text-indigo-600" />
              <h3 className="text-sm font-bold text-slate-900">فاکتور سودآوری (Profit Factor)</h3>
            </div>
            <span className="text-[11px] font-bold font-mono text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded">
              PF: 3.24
            </span>
          </div>
          <div className="h-48 w-full bg-slate-50 rounded-xl flex items-center justify-center p-4 text-center">
            <div className="space-y-1">
              <div className="text-3xl font-black text-slate-900 font-mono">3.24x</div>
              <p className="text-xs text-slate-500 max-w-xs">
                به ازای هر ۱ دلار ضرر متحمل شده در بازار، ۳.۲۴ دلار سود خالص کسب شده است.
              </p>
            </div>
          </div>
        </div>

        {/* Chart 4: Maximum Drawdown */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-amber-500" />
              <h3 className="text-sm font-bold text-slate-900">حداکثر افت سرمایه (Max Drawdown)</h3>
            </div>
            <span className="text-[11px] font-bold font-mono text-amber-600 bg-amber-50 px-2 py-0.5 rounded">
              -6.8% Max DD
            </span>
          </div>
          <div className="h-48 w-full bg-slate-50 rounded-xl flex items-center justify-center p-4 text-center">
            <div className="space-y-1">
              <div className="text-3xl font-black text-amber-600 font-mono">-6.8%</div>
              <p className="text-xs text-slate-500 max-w-xs">
                کنترل بهینه ریسک با الگوریتم‌های مدیریت پوزیشن در شرایط نوسانات شدید.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Daily Performance Breakdown Table */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div>
            <h3 className="text-base font-bold text-slate-900">گزارش عملکرد روزانه معاملات</h3>
            <p className="text-xs text-slate-500">
              جدول شفاف آمار تریدها، وین‌ریت و سود خالص تفکیک‌شده بر اساس روز.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-right text-xs">
            <thead className="bg-slate-50 text-slate-600 font-bold border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">تاریخ معامله</th>
                <th className="py-3 px-4 text-center">تعداد کل تریدها</th>
                <th className="py-3 px-4 text-center text-emerald-600">ترید موفق (Win)</th>
                <th className="py-3 px-4 text-center text-red-500">ترید ناموفق (Loss)</th>
                <th className="py-3 px-4 text-center">نرخ برد (Win Rate)</th>
                <th className="py-3 px-4 text-center">فاکتور سود (PF)</th>
                <th className="py-3 px-4 text-center">بازدهی خالص (Net PnL)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-sans">
              {dailyData.map((item) => (
                <tr key={item.date} className="hover:bg-slate-50/70 transition-colors">
                  <td className="py-3 px-4 font-mono font-bold text-slate-800" dir="ltr">
                    {item.date}
                  </td>
                  <td className="py-3 px-4 text-center font-mono font-semibold text-slate-700" dir="ltr">
                    {item.totalTrades}
                  </td>
                  <td className="py-3 px-4 text-center font-mono font-bold text-emerald-600" dir="ltr">
                    {item.winCount}
                  </td>
                  <td className="py-3 px-4 text-center font-mono font-bold text-red-500" dir="ltr">
                    {item.lossCount}
                  </td>
                  <td className="py-3 px-4 text-center font-mono font-bold text-slate-900" dir="ltr">
                    {item.winRate}
                  </td>
                  <td className="py-3 px-4 text-center font-mono font-bold text-indigo-600" dir="ltr">
                    {item.profitFactor}
                  </td>
                  <td className="py-3 px-4 text-center font-mono font-black text-emerald-600" dir="ltr">
                    {item.netPnl}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
