import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import {
  AdminMasterService,
  SignalsScannerHubResponse,
  downloadCsv,
} from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  Activity,
  Download,
  Radio,
  RefreshCw,
  Search,
  TrendingUp,
} from '../../components/common/TailwindIcons';

export const AdminSignalsSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<SignalsScannerHubResponse | null>(null);
  const [viewMode, setViewMode] = useState<'trades' | 'signals'>('trades');
  const [q, setQ] = useState('');
  const [direction, setDirection] = useState('all');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getSignalsScannerHub({
        q,
        direction,
        limit: 80,
      });
      setData(res);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load signals & scanner data', 'error');
    } finally {
      setLoading(false);
    }
  }, [q, direction]);

  useEffect(() => {
    load();
  }, [direction]);

  const scanner = data?.engine_status?.scanner || {};
  const stats = data?.stats;
  const rows = viewMode === 'trades' ? (data?.recent_trades || []) : (data?.recent_signals || []);

  const handleExportCsv = () => {
    if (!rows.length) {
      dispatchToast('داده‌ای برای خروجی CSV وجود ندارد.', 'info');
      return;
    }
    downloadCsv(
      `ibo-ts_${viewMode}_${new Date().toISOString().slice(0, 10)}.csv`,
      ['Symbol', 'Direction', 'Entry Price', 'TP', 'SL', 'PnL %', 'Status', 'Timestamp'],
      rows.map((r) => [
        r.symbol,
        r.direction || r.side || r.signal || '',
        r.entry_price || r.entry || '',
        r.tp || r.take_profit || '',
        r.sl || r.stop_loss || '',
        r.pnl_pct ?? r.pnl ?? '',
        r.status || 'DETECTED',
        r.timestamp || r.entry_time || '',
      ])
    );
    dispatchToast('فایل CSV با موفقیت دانلود شد.', 'success');
  };

  return (
    <div className="space-y-6">
      {/* Scanner Runtime Header */}
      <div className="bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 rounded-3xl p-6 sm:p-8 text-white shadow-xl border border-slate-800">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center gap-2 flex-wrap">
              <span
                className={`px-3 py-1 rounded-full text-xs font-black flex items-center gap-1.5 ${
                  scanner.reachable
                    ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                    : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                }`}
              >
                <Radio className="h-3.5 w-3.5" />
                {scanner.reachable ? 'Scanner Engine Reachable (:5500)' : 'Scanner Disk/Fallback Mode'}
              </span>
              {scanner.engine_strictness && (
                <span className="px-2.5 py-1 rounded-full bg-white/10 text-[11px] font-mono">
                  Mode: {scanner.engine_strictness}
                </span>
              )}
            </div>
            <h2 className="text-2xl font-black">
              {isEn ? 'Signals, Scanner & Live Performance Inspector' : 'مرکز پایش اسکنر هوشمند، سیگنال‌ها و کارنامه معاملات'}
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl">
              {isEn
                ? 'Inspect live scanner market cycles, detected signal feeds, audited trade outcomes, win-rate statistics, and export structured CSV datasets.'
                : 'بررسی چرخه‌های زنده اسکنر بازار، فید سیگنال‌های شناسایی‌شده، معاملات ممیزی‌شده (Live Trades) و دریافت خروجی CSV.'}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleExportCsv}
              className="flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-black cursor-pointer"
            >
              <Download className="h-4 w-4" />
              <span>{isEn ? 'Export CSV' : 'خروجی CSV'}</span>
            </button>
            <button
              onClick={load}
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white/10 hover:bg-white/20 text-xs font-bold border border-white/10 cursor-pointer"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              <span>{isEn ? 'Refresh' : 'بروزرسانی'}</span>
            </button>
          </div>
        </div>

        {stats && (
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-6 pt-6 border-t border-white/10 text-xs">
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">سیگنال‌های ثبت‌شده</div>
              <div className="text-xl font-black mt-1">{stats.total_journal_signals.toLocaleString()}</div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">کل معاملات کارنامه</div>
              <div className="text-xl font-black mt-1">{stats.total_live_trades.toLocaleString()}</div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">پوزیشن‌های باز (Open)</div>
              <div className="text-xl font-black text-sky-400 mt-1">{stats.open_trades_count.toLocaleString()}</div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">نرخ برد معاملات</div>
              <div className="text-xl font-black text-emerald-400 mt-1">{stats.raw_win_rate_pct}%</div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">چرخه اسکن / ارز فعلی</div>
              <div className="text-sm font-mono font-black text-amber-300 mt-1 truncate">
                #{scanner.cycle ?? '—'} • {scanner.current_symbol || 'Standby'}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Filters & View Switcher */}
      <div className="bg-white p-4 rounded-3xl border border-slate-200 shadow-sm flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setViewMode('trades')}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-black cursor-pointer ${
              viewMode === 'trades' ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <TrendingUp className="h-4 w-4" />
            <span>کارنامه معاملات زنده ({data?.recent_trades.length || 0})</span>
          </button>
          <button
            onClick={() => setViewMode('signals')}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-black cursor-pointer ${
              viewMode === 'signals' ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <Activity className="h-4 w-4" />
            <span>ژورنال سیگنال‌های خام ({data?.recent_signals.length || 0})</span>
          </button>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            load();
          }}
          className="flex flex-wrap gap-2 text-xs"
        >
          <div className="relative">
            <Search className="absolute right-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="فیلتر نماد (مثلاً BTC, AIOT)..."
              className="pr-9 pl-3 py-2 rounded-xl border border-slate-200 bg-slate-50 font-mono font-bold outline-none"
            />
          </div>
          <select
            value={direction}
            onChange={(e) => setDirection(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 bg-slate-50 font-bold"
          >
            <option value="all">جهت: همه</option>
            <option value="LONG">LONG / BUY</option>
            <option value="SHORT">SHORT / SELL</option>
          </select>
          <button type="submit" className="px-4 py-2 rounded-xl bg-slate-900 text-white font-black cursor-pointer">
            اعمال
          </button>
        </form>
      </div>

      {/* Signals / Trades Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-start">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
              <tr>
                <th className="py-3 px-4 text-start">نماد</th>
                <th className="py-3 px-4 text-start">جهت</th>
                <th className="py-3 px-4 text-start">ورود / TP / SL</th>
                <th className="py-3 px-4 text-start">وضعیت و سود/زیان</th>
                <th className="py-3 px-4 text-end">زمان ثبت</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono">
              {loading ? (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-slate-400 font-sans">در حال دریافت داده‌های اسکنر...</td>
                </tr>
              ) : rows.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-slate-400 font-sans font-bold">موردی یافت نشد.</td>
                </tr>
              ) : (
                rows.map((item, idx) => {
                  const dirStr = String(item.direction || item.side || item.signal || '').toUpperCase();
                  const isLong = dirStr.includes('LONG') || dirStr.includes('BUY');
                  const pnl = parseFloat(String(item.pnl_pct ?? item.pnl ?? 0));
                  const statusStr = String(item.status || 'DETECTED');
                  return (
                    <tr key={idx} className="hover:bg-slate-50">
                      <td className="py-3 px-4 font-black text-slate-900">{item.symbol || '—'}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-black ${
                          isLong ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'
                        }`}>
                          {dirStr || '—'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-[11px] text-slate-700">
                        E: {item.entry_price ?? item.entry ?? '—'} | TP: {item.tp ?? item.take_profit ?? '—'} | SL: {item.sl ?? item.stop_loss ?? '—'}
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-bold">
                          {statusStr}
                        </span>
                        {!Number.isNaN(pnl) && pnl !== 0 && (
                          <span className={`mr-2 font-black ${pnl > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                            {pnl > 0 ? `+${pnl}%` : `${pnl}%`}
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-end text-[10px] text-slate-500">
                        {item.timestamp || item.entry_time || '—'}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
