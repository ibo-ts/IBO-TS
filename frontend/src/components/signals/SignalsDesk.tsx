import React, { useState, useEffect } from 'react';
import { SignalsService, SignalData } from '../../services/signals';
import { Lock, TrendingUp, TrendingDown, ArrowUpRight, ArrowRight } from 'lucide-react';

interface SignalsDeskProps {
  isSubscribed?: boolean;
  onOpenAuth: () => void;
  onNavigateTab?: (tab: string) => void;
}

export const SignalsDesk: React.FC<SignalsDeskProps> = ({ isSubscribed = false, onOpenAuth, onNavigateTab }) => {
  const [filter, setFilter] = useState<'ALL' | 'BUY' | 'SELL'>('ALL');
  const [liveSignals, setLiveSignals] = useState<SignalData[]>([]);
  const [historySignals, setHistorySignals] = useState<SignalData[]>([]);
  const [isLockedByApi, setIsLockedByApi] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      SignalsService.getLiveSignals(),
      SignalsService.getHistorySignals(),
    ]).then(([liveRes, hist]) => {
      setLiveSignals(liveRes.signals);
      setIsLockedByApi(liveRes.is_locked);
      setHistorySignals(hist);
      setLoading(false);
    });
  }, []);

  function symLogo(symbol: string) {
    const cleanSym = symbol.replace(/USDT$/i, '').toLowerCase();
    const initials = cleanSym.substring(0, 3).toUpperCase();
    return (
      <div className="flex items-center gap-2">
        <div className="relative flex h-7 w-7 items-center justify-center rounded-full bg-slate-100 border border-slate-200 overflow-hidden flex-shrink-0">
          <img
            src={`/assets/symbols/${cleanSym}.png`}
            alt={symbol}
            className="h-full w-full object-cover"
            onError={(e) => {
              e.currentTarget.style.display = 'none';
              if (e.currentTarget.nextElementSibling) {
                (e.currentTarget.nextElementSibling as HTMLElement).style.display = 'flex';
              }
            }}
          />
          <span className="hidden items-center justify-center text-[9px] font-black text-brand-700">
            {initials}
          </span>
        </div>
        <span className="font-bold text-slate-900 font-mono tracking-tight" dir="ltr">
          {symbol}
        </span>
      </div>
    );
  }

  const filteredSignals = liveSignals.filter((sig) => {
    if (filter === 'ALL') return true;
    return sig.direction === filter;
  });

  return (
    <div className="space-y-8 font-sans">
      {/* ================= LIVE BOT POSITIONS SECTION ================= */}
      <section className="space-y-4">
        {/* Toolbar & Filters */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700 border border-emerald-200 shadow-sm">
                <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                موتور معاملات الگوریتمی خودکار فعال
              </span>
            </div>
            <h2 className="text-lg font-bold text-slate-900 mt-2">میز مانیتورینگ زنده معاملات ربات خودکار</h2>
            <p className="text-xs text-slate-500">
              پوزیشن‌های باز معامله‌گر خودکار با استراتژی انحصاری به همراه حد سود و ضرر پویا.
            </p>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            {/* Filter Buttons */}
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
              <button
                onClick={() => setFilter('ALL')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition-all ${
                  filter === 'ALL'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                همه پوزیشن‌ها
              </button>
              <button
                onClick={() => setFilter('BUY')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition-all ${
                  filter === 'BUY'
                    ? 'bg-emerald-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                خرید (BUY)
              </button>
              <button
                onClick={() => setFilter('SELL')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition-all ${
                  filter === 'SELL'
                    ? 'bg-red-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                فروش (SELL)
              </button>
            </div>

            {onNavigateTab && (
              <button
                onClick={() => onNavigateTab('dashboard')}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
              >
                <span>بازگشت به داشبورد</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* Live Bot Positions Table Card */}
        <div className="relative rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-right text-xs">
              <thead className="bg-slate-50 text-slate-600 font-bold border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">نماد معاملاتی</th>
                  <th className="py-3 px-4 text-center">جهت</th>
                  <th className="py-3 px-4">قیمت ورود</th>
                  <th className="py-3 px-4 text-red-600">حد ضرر (SL)</th>
                  <th className="py-3 px-4 text-emerald-600">Target 1</th>
                  <th className="py-3 px-4 text-emerald-600">Target 2</th>
                  <th className="py-3 px-4 text-center">اهرم ایمن</th>
                  <th className="py-3 px-4 text-center">گرید و EV%</th>
                  <th className="py-3 px-4">زمان ثبت</th>
                  <th className="py-3 px-4 text-center">وضعیت</th>
                  <th className="py-3 px-4">استراتژی و تحلیل الگوریتم</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-sans">
                {loading ? (
                  <tr>
                    <td colSpan={11} className="py-8 text-center text-slate-400">
                      در حال دریافت آخرین موقعیت‌های زنده از موتور پردازش الگوریتمی...
                    </td>
                  </tr>
                ) : filteredSignals.length === 0 ? (
                  <tr>
                    <td colSpan={11} className="py-8 text-center text-slate-400">
                      در حال حاضر هیچ موقعیت باز معاملاتی از ربات ثبت نشده است.
                    </td>
                  </tr>
                ) : (
                  filteredSignals.map((sig) => (
                    <tr key={sig.id} className="hover:bg-slate-50/70 transition-colors">
                      <td className="py-3 px-4">
                        {symLogo(sig.symbol)}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span
                          className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-bold text-[11px] ${
                            sig.direction === 'BUY'
                              ? 'bg-emerald-50 text-emerald-700'
                              : 'bg-red-50 text-red-700'
                          }`}
                        >
                          {sig.direction === 'BUY' ? (
                            <TrendingUp className="h-3 w-3" />
                          ) : (
                            <TrendingDown className="h-3 w-3" />
                          )}
                          {sig.direction}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-semibold text-slate-800 font-mono" dir="ltr">
                        ${sig.entry_price.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-3 px-4 font-semibold text-red-600 font-mono" dir="ltr">
                        ${sig.stop_loss.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-3 px-4 font-semibold text-emerald-600 font-mono" dir="ltr">
                        ${sig.tp1.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-3 px-4 font-semibold text-emerald-600 font-mono" dir="ltr">
                        {sig.tp2 ? `$${sig.tp2.toLocaleString('en-US', { minimumFractionDigits: 2 })}` : '—'}
                      </td>
                      <td className="py-3 px-4 text-center font-bold text-slate-700 font-mono" dir="ltr">
                        {sig.safe_leverage}
                      </td>
                      <td className="py-3 px-4 text-center font-bold text-brand-700 font-mono" dir="ltr">
                        {sig.grid_ev}
                      </td>
                      <td className="py-3 px-4 text-slate-500 font-mono text-[11px]" dir="ltr">
                        {sig.timestamp}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-black bg-emerald-50 text-emerald-700 border border-emerald-200">
                          {sig.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-slate-600 text-[11px] max-w-xs truncate">
                        {sig.analysis_summary}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* Guest Lock Overlay (Shown when user has no active subscription) */}
          {(!isSubscribed || isLockedByApi) && (
            <div className="absolute inset-0 z-20 flex flex-col items-center justify-center p-6 text-center bg-white/80 backdrop-blur-md">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 mb-3 shadow-sm border border-brand-100">
                <Lock className="h-6 w-6" />
              </div>
              <h3 className="text-base font-bold text-slate-900 mb-1">
                پوزیشن‌های زنده و نقاط ورود مختص مشترکین فعال ربات است
              </h3>
              <p className="max-w-md text-xs text-slate-500 leading-relaxed mb-4">
                برای مشاهده تمامی موقعیت‌های معاملاتی باز به همراه تارگت‌ها، حد ضرر و اجرای خودکار ربات روی حساب صرافی، وارد حساب کاربری خود شوید یا اشتراک را فعال کنید.
              </p>
              <div className="flex flex-wrap items-center justify-center gap-3">
                <button
                  onClick={onOpenAuth}
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white shadow-sm hover:bg-emerald-500 transition-colors"
                >
                  ورود به حساب کاربری
                </button>
                <button
                  onClick={() => onNavigateTab ? onNavigateTab('pricing') : undefined}
                  className="rounded-xl bg-brand-600 px-4 py-2 text-xs font-bold text-white shadow-sm hover:bg-brand-500 transition-colors"
                >
                  مشاهده پلن‌ها و فعال‌سازی ربات
                </button>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* ================= CLOSED BOT POSITIONS HISTORY ================= */}
      <section className="space-y-4 pt-4 pb-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-200 pb-3">
          <div>
            <h3 className="text-base font-bold text-slate-900">تاریخچه و کارنامه موقعیت‌های بسته‌شده ربات</h3>
            <p className="text-xs text-slate-500">
              شفافیت کامل در ثبت نتایج؛ هیچ معامله‌ای حذف یا ویرایش نمی‌شود.
            </p>
          </div>
          <button
            onClick={() => onNavigateTab ? onNavigateTab('performance') : undefined}
            className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-600 hover:text-brand-700"
          >
            <span>کارنامه کامل و منحنی سود</span>
            <ArrowUpRight className="h-3.5 w-3.5 rotate-90" />
          </button>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-right text-xs">
              <thead className="bg-slate-50 text-slate-600 font-bold border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">نماد معاملاتی</th>
                  <th className="py-3 px-4 text-center">نوع معامله</th>
                  <th className="py-3 px-4">قیمت ورود</th>
                  <th className="py-3 px-4">قیمت خروج</th>
                  <th className="py-3 px-4">نتیجه نهایی</th>
                  <th className="py-3 px-4 text-center">سود / زیان</th>
                  <th className="py-3 px-4">زمان خروج</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-sans">
                {historySignals.map((sig) => (
                  <tr key={sig.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-3 px-4">
                      {symLogo(sig.symbol)}
                    </td>
                    <td className="py-3 px-4 text-center">
                      <span
                        className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-bold text-[11px] ${
                          sig.direction === 'BUY'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-red-50 text-red-700'
                        }`}
                      >
                        {sig.direction}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-semibold text-slate-800 font-mono" dir="ltr">
                      ${sig.entry_price.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="py-3 px-4 font-semibold text-slate-800 font-mono" dir="ltr">
                      ${sig.exit_price?.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="py-3 px-4 text-slate-700 font-medium">
                      {sig.analysis_summary}
                    </td>
                    <td className="py-3 px-4 text-center font-bold text-emerald-600 font-mono" dir="ltr">
                      {sig.pnl}
                    </td>
                    <td className="py-3 px-4 text-slate-500 font-mono text-[11px]" dir="ltr">
                      {sig.exit_time}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
};
