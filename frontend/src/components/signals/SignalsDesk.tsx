import React, { useState, useEffect } from 'react';
import { SignalsService, SignalData } from '../../services/signals';
import { MiniCandlePreview, TradeScreenshotModal } from '../performance/TradeScreenshotModal';
import {
  Lock,
  TrendingUp,
  TrendingDown,
  ArrowUpRight,
  ArrowRight,
  Gem,
  User
} from '../common/TailwindIcons';
import { useI18n } from '../../i18n';

interface SignalsDeskProps {
  isLoggedIn?: boolean;
  isSubscribed?: boolean;
  onOpenAuth: () => void;
  onNavigateTab?: (tab: string) => void;
}

export const SignalsDesk: React.FC<SignalsDeskProps> = ({
  isLoggedIn = false,
  isSubscribed = false,
  onOpenAuth,
  onNavigateTab,
}) => {
  const { locale, t } = useI18n();
  const [filter, setFilter] = useState<'ALL' | 'BUY' | 'SELL'>('ALL');
  const [liveSignals, setLiveSignals] = useState<SignalData[]>([]);
  const [historySignals, setHistorySignals] = useState<SignalData[]>([]);
  const [selectedHistoryTrade, setSelectedHistoryTrade] = useState<SignalData | null>(null);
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
        <div className="relative flex h-8 w-8 items-center justify-center rounded-2xl bg-gradient-to-tr from-slate-100 to-brand-50 border border-slate-200 overflow-hidden flex-shrink-0 shadow-sm">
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
        <span className="font-black text-slate-900 font-mono tracking-tight text-xs sm:text-sm" dir="ltr">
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
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-black text-emerald-700 border border-emerald-200 shadow-sm">
                <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                <span>{locale === 'fa' ? 'موتور معاملات الگوریتمی خودکار فعال' : 'Autonomous Trading Engine Active'}</span>
              </span>
            </div>
            <h2 className="text-xl font-black text-slate-900 mt-2 tracking-tight">
              {locale === 'fa' ? 'میز مانیتورینگ زنده پوزیشن‌های ربات خودکار' : 'Live Bot Positions & Algorithmic Desk'}
            </h2>
            <p className="text-xs font-semibold text-slate-500 mt-0.5">
              {locale === 'fa'
                ? 'پوزیشن‌های باز معامله‌گر خودکار با استراتژی انحصاری به همراه حد سود و ضرر پویا.'
                : 'Real-time positions executed with proprietary quantitative strategies and dynamic risk control.'}
            </p>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            {/* Filter Buttons */}
            <div className="inline-flex rounded-2xl border border-brand-200/90 bg-white p-1 shadow-sm">
              <button
                onClick={() => setFilter('ALL')}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-black transition-all ${
                  filter === 'ALL'
                    ? 'bg-gradient-to-r from-brand-600 to-brand-600 text-white shadow-md shadow-brand-500/20'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {locale === 'fa' ? 'همه پوزیشن‌ها' : 'All'}
              </button>
              <button
                onClick={() => setFilter('BUY')}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-black transition-all ${
                  filter === 'BUY'
                    ? 'bg-emerald-600 text-white shadow-md shadow-emerald-500/20'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {locale === 'fa' ? 'خرید' : 'Buy'}
              </button>
              <button
                onClick={() => setFilter('SELL')}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-black transition-all ${
                  filter === 'SELL'
                    ? 'bg-rose-600 text-white shadow-md shadow-rose-500/20'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {locale === 'fa' ? 'فروش' : 'Sell'}
              </button>
            </div>

            {onNavigateTab && (
              <button
                onClick={() => onNavigateTab('dashboard')}
                className="inline-flex items-center gap-1.5 rounded-xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-4 py-2 text-xs font-black shadow-md border border-yellow-500/30 transition-all hover:scale-[1.02] active:scale-[0.98]"
              >
                <span>{locale === 'fa' ? 'بازگشت به داشبورد' : 'Back to Dashboard'}</span>
                <ArrowRight className={`h-3.5 w-3.5 ${locale === 'fa' ? '' : 'rotate-180'}`} />
              </button>
            )}
          </div>
        </div>

        {/* Live Bot Positions Table Card */}
        <div className="relative rounded-3xl border border-brand-200/90 bg-white shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-start text-xs">
              <thead className="bg-slate-50/80 text-slate-700 font-black border-b border-slate-200">
                <tr>
                  <th className="py-3.5 px-4">{locale === 'fa' ? 'نماد معاملاتی' : 'Symbol'}</th>
                  <th className="py-3.5 px-4 text-center">{locale === 'fa' ? 'جهت' : 'Side'}</th>
                  <th className="py-3.5 px-4">{locale === 'fa' ? 'قیمت ورود' : 'Entry Price'}</th>
                  <th className="py-3.5 px-4 text-rose-600">{locale === 'fa' ? 'حد ضرر' : 'Stop Loss'}</th>
                  <th className="py-3.5 px-4 text-emerald-600">{locale === 'fa' ? 'تارگت اول' : 'Target 1'}</th>
                  <th className="py-3.5 px-4 text-emerald-600">{locale === 'fa' ? 'تارگت دوم' : 'Target 2'}</th>
                  <th className="py-3.5 px-4 text-center">{locale === 'fa' ? 'اهرم ایمن' : 'Leverage'}</th>
                  <th className="py-3.5 px-4 text-center">{locale === 'fa' ? 'گرید و بازده' : 'Grid & EV'}</th>
                  <th className="py-3.5 px-4">{locale === 'fa' ? 'زمان ثبت' : 'Time'}</th>
                  <th className="py-3.5 px-4 text-center">{locale === 'fa' ? 'وضعیت' : 'Status'}</th>
                  <th className="py-3.5 px-4">{locale === 'fa' ? 'استراتژی و تحلیل الگوریتم' : 'Strategy Summary'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-sans">
                {loading ? (
                  <tr>
                    <td colSpan={11} className="py-12 text-center text-slate-400 font-bold">
                      {locale === 'fa'
                        ? 'در حال دریافت آخرین موقعیت‌های زنده از موتور پردازش الگوریتمی...'
                        : 'Fetching live executions from quantitative engine...'}
                    </td>
                  </tr>
                ) : filteredSignals.length === 0 ? (
                  <tr>
                    <td colSpan={11} className="py-12 text-center text-slate-400 font-bold">
                      {locale === 'fa'
                        ? 'در حال حاضر هیچ موقعیت باز معاملاتی از ربات ثبت نشده است.'
                        : 'No active open positions at this moment.'}
                    </td>
                  </tr>
                ) : (
                  filteredSignals.map((sig) => (
                    <tr key={sig.id} className="hover:bg-brand-50/30 transition-colors">
                      <td className="py-3.5 px-4">
                        {symLogo(sig.symbol)}
                      </td>
                      <td className="py-3.5 px-4 text-center">
                        <span
                          className={`inline-flex items-center gap-1 rounded-xl px-2.5 py-1 font-black text-[11px] ${
                            sig.direction === 'BUY'
                              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                              : 'bg-rose-50 text-rose-700 border border-rose-200'
                          }`}
                        >
                          {sig.direction === 'BUY' ? (
                            <TrendingUp className="h-3 w-3" />
                          ) : (
                            <TrendingDown className="h-3 w-3" />
                          )}
                          <span>
                            {locale === 'fa'
                              ? (sig.direction === 'BUY' ? 'خرید' : 'فروش')
                              : sig.direction}
                          </span>
                        </span>
                      </td>
                      <td className="py-3.5 px-4 font-black text-slate-800 font-mono" dir="ltr">
                        ${sig.entry_price.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-3.5 px-4 font-black text-rose-600 font-mono" dir="ltr">
                        ${sig.stop_loss.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-3.5 px-4 font-black text-emerald-600 font-mono" dir="ltr">
                        ${sig.tp1.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-3.5 px-4 font-black text-emerald-600 font-mono" dir="ltr">
                        {sig.tp2 ? `$${sig.tp2.toLocaleString('en-US', { minimumFractionDigits: 2 })}` : '—'}
                      </td>
                      <td className="py-3.5 px-4 text-center font-black text-slate-700 font-mono" dir="ltr">
                        {sig.safe_leverage}
                      </td>
                      <td className="py-3.5 px-4 text-center font-black text-brand-700 font-mono" dir="ltr">
                        {sig.grid_ev}
                      </td>
                      <td className="py-3.5 px-4 text-slate-500 font-mono text-[11px] font-bold" dir="ltr">
                        {sig.timestamp}
                      </td>
                      <td className="py-3.5 px-4 text-center">
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[10px] font-black bg-emerald-50 text-emerald-700 border border-emerald-200">
                          {sig.status}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 text-slate-600 text-xs font-semibold max-w-xs truncate">
                        {sig.analysis_summary}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* Strict Subscription Paywall Overlay */}
          {(!isSubscribed || isLockedByApi) && (
            <div className="absolute inset-0 z-20 flex flex-col items-center justify-center p-6 text-center bg-white/90 backdrop-blur-md space-y-4">
              <div className="flex h-16 w-16 items-center justify-center rounded-3xl bg-gradient-to-tr from-brand-600 to-brand-600 text-white shadow-xl shadow-brand-500/25 animate-pulse">
                <Lock className="h-8 w-8" />
              </div>
              <div className="max-w-md space-y-2">
                <h3 className="text-lg sm:text-xl font-black text-slate-900 tracking-tight">
                  {locale === 'fa'
                    ? 'پوزیشن‌های زنده و نقاط ورود مختص مشترکین فعال ربات است'
                    : 'Live Positions & Entry Triggers are Reserved for Active Subscribers'}
                </h3>
                <p className="text-xs sm:text-sm font-semibold text-slate-600 leading-relaxed">
                  {locale === 'fa'
                    ? 'برای مشاهده تمامی موقعیت‌های باز معاملاتی به همراه اهرم، تارگت‌ها، حد ضرر و اجرای خودکار ربات روی حساب صرافی، لطفاً وارد شوید یا اشتراک خود را فعال کنید.'
                    : 'To view real-time open positions with live target prices, stop-loss protection, and auto-execution on your exchange account, please sign in or activate a plan.'}
                </p>
              </div>
              <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
                {isLoggedIn ? (
                  <button
                    onClick={() => onNavigateTab ? onNavigateTab('profile') : undefined}
                    className="inline-flex items-center gap-1.5 rounded-2xl border border-brand-200 bg-white px-5 py-2.5 text-xs font-black text-brand-700 shadow-sm hover:bg-brand-50 transition-all cursor-pointer"
                  >
                    <User className="h-4 w-4" />
                    <span>{t('nav.profile')}</span>
                  </button>
                ) : (
                  <button
                    onClick={onOpenAuth}
                    className="rounded-2xl border border-brand-200 bg-white px-5 py-2.5 text-xs font-black text-brand-700 shadow-sm hover:bg-brand-50 transition-all cursor-pointer"
                  >
                    {locale === 'fa' ? 'ورود به حساب کاربری' : 'Sign In'}
                  </button>
                )}
                <button
                  onClick={() => onNavigateTab ? onNavigateTab('pricing') : undefined}
                  className="rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 px-5 py-2.5 text-xs font-black text-white shadow-md shadow-emerald-500/20 transition-all hover:scale-105"
                >
                  <span className="flex items-center gap-1.5">
                    <Gem className="h-4 w-4" />
                    <span>{locale === 'fa' ? 'مشاهده پلن‌ها و فعال‌سازی ربات' : 'View Plans & Activate'}</span>
                  </span>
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
            <h3 className="text-lg font-black text-slate-900 tracking-tight">
              {locale === 'fa' ? 'تاریخچه موقعیت‌های بسته‌شده ربات' : 'Closed Bot Positions History'}
            </h3>
            <p className="text-xs font-semibold text-slate-500">
              {locale === 'fa'
                ? 'شفافیت کامل در ثبت نتایج؛ تمامی معاملات با زمان و سود قطعی آرشیو شده‌اند.'
                : 'Audited closed positions records with verified timestamps and verified PnL.'}
            </p>
          </div>
          <button
            onClick={() => onNavigateTab ? onNavigateTab('performance') : undefined}
            className="inline-flex items-center gap-1.5 text-xs font-black text-brand-700 hover:text-brand-800"
          >
            <span>{locale === 'fa' ? 'کارنامه کامل و منحنی سود' : 'Full Audited Performance'}</span>
            <ArrowUpRight className="h-3.5 w-3.5" />
          </button>
        </div>

        <div className="rounded-3xl border border-brand-200/90 bg-white shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-start text-xs">
              <thead className="bg-slate-50/80 text-slate-700 font-black border-b border-slate-200">
                <tr>
                  <th className="py-3.5 px-4">{locale === 'fa' ? 'نماد معاملاتی' : 'Symbol'}</th>
                  <th className="py-3.5 px-4 text-center">{locale === 'fa' ? 'روند' : 'Trend'}</th>
                  <th className="py-3.5 px-4 text-center">{locale === 'fa' ? 'نمودار 1 دقیقه' : '1m Snapshot'}</th>
                  <th className="py-3.5 px-4 text-center">{locale === 'fa' ? 'نتیجه نهایی' : 'Final Result'}</th>
                  <th className="py-3.5 px-4 text-center">{locale === 'fa' ? 'سود / زیان' : 'PnL'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-sans">
                {historySignals.slice(0, 100).map((sig) => {
                  const isWin = sig.status === 'TP' || (sig.pnl && !sig.pnl.startsWith('-') && sig.pnl !== '0.00%');
                  return (
                  <tr key={sig.id} className="hover:bg-brand-50/30 transition-colors">
                    <td className="py-3.5 px-4">
                      {symLogo(sig.symbol)}
                    </td>
                    <td className="py-3.5 px-4 text-center">
                      <span
                        className={`inline-flex items-center gap-1 rounded-xl px-2.5 py-1 font-black text-[11px] ${
                          sig.direction === 'BUY'
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : 'bg-rose-50 text-rose-700 border border-rose-200'
                        }`}
                      >
                        {sig.direction === 'BUY' ? (
                          <TrendingUp className="h-3 w-3" />
                        ) : (
                          <TrendingDown className="h-3 w-3" />
                        )}
                        <span>
                          {locale === 'fa'
                            ? (sig.direction === 'BUY' ? 'روند صعودی' : 'روند نزولی')
                            : (sig.direction === 'BUY' ? 'Trend Up' : 'Trend Down')}
                        </span>
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-center">
                      <MiniCandlePreview trade={sig} onClick={() => setSelectedHistoryTrade(sig)} />
                    </td>
                    <td className="py-3.5 px-4 text-center">
                      <span
                        className={`inline-flex items-center px-2.5 py-1 rounded-lg text-[11px] font-black ${
                          isWin
                            ? 'bg-emerald-100 text-emerald-700 border border-emerald-300'
                            : 'bg-rose-100 text-rose-700 border border-rose-300'
                        }`}
                      >
                        {isWin ? 'TP' : 'SL'}
                      </span>
                    </td>
                    <td className={`py-3.5 px-4 text-center font-black font-mono ${isWin ? 'text-emerald-600' : 'text-rose-600'}`} dir="ltr">
                      {sig.pnl || (isWin ? 'TP' : 'SL')}
                    </td>
                  </tr>
                );})}
              </tbody>
            </table>
          </div>
        </div>
      </section>
      <TradeScreenshotModal trade={selectedHistoryTrade} onClose={() => setSelectedHistoryTrade(null)} />
    </div>
  );
};
