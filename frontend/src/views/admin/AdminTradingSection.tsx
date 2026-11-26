import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import { AdminMasterService, TradingOpsResponse } from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  Activity,
  AlertTriangle,
  Bot,
  CheckCircle2,
  Gem,
  History,
  KeyRound,
  RefreshCw,
  ShieldAlert,
  XCircle,
} from '../../components/common/TailwindIcons';

export const AdminTradingSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<TradingOpsResponse | null>(null);
  const [switchingKill, setSwitchingKill] = useState(false);
  const [togglingBotUser, setTogglingBotUser] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getTradingOps();
      setData(res);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load trading operations', 'error');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleToggleKillSwitch = async () => {
    if (!data) return;
    setSwitchingKill(true);
    try {
      const nextState = !data.engine.kill_switch;
      const res = await AdminMasterService.toggleKillSwitch(nextState, data.engine.autotrade_enabled);
      dispatchToast(res.message, nextState ? 'warning' : 'success');
      await load();
    } catch (err: any) {
      dispatchToast(err.message || 'Kill switch failed', 'error');
    } finally {
      setSwitchingKill(false);
    }
  };

  const handleToggleUserBot = async (userId: string, settingId: number) => {
    setTogglingBotUser(settingId);
    try {
      const res = await AdminMasterService.executeUserAction(userId, {
        action: 'toggle_bot',
        target_id: settingId,
      });
      dispatchToast(res.message, 'success');
      await load();
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to toggle user bot', 'error');
    } finally {
      setTogglingBotUser(null);
    }
  };

  const eng = data?.engine;

  return (
    <div className="space-y-6">
      {/* Auto-Trader Engine Control Banner */}
      <div className="bg-gradient-to-br from-slate-900 via-slate-800 to-indigo-950 rounded-3xl p-6 sm:p-8 text-white shadow-xl border border-slate-700">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <span
                className={`px-3 py-1 rounded-full text-xs font-black flex items-center gap-1.5 ${
                  eng?.kill_switch
                    ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                    : eng?.autotrade_enabled
                    ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                    : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                }`}
              >
                <Activity className="h-3.5 w-3.5" />
                {eng?.kill_switch
                  ? 'EMERGENCY KILL SWITCH ACTIVE'
                  : eng?.autotrade_enabled
                  ? 'Auto-Trader Worker Online'
                  : 'Auto-Trader Disabled'}
              </span>
            </div>
            <h2 className="text-2xl font-black">
              {isEn ? 'Auto-Trading Engine, Scanner & Vault Monitor' : 'مرکز کنترل ربات‌های ترید، اسکنر و خزانه کلیدها'}
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl">
              {isEn
                ? 'Monitor global automated execution workers, identify misconfigured user bots lacking valid API keys or subscriptions, and audit vault operations.'
                : 'پایش لحظه‌ای پردازنده اتوترید، شناسایی ربات‌های ناقص فاقد API صرافی یا اشتراک معتبر، کلید توقف اضطراری سراسری و مشاهده ممیزی امنیتی خزانه.'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={load}
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white/10 hover:bg-white/20 text-xs font-bold border border-white/10 cursor-pointer"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              <span>{isEn ? 'Refresh' : 'بروزرسانی'}</span>
            </button>

            {eng && (
              <button
                onClick={handleToggleKillSwitch}
                disabled={switchingKill}
                className={`flex items-center gap-2 px-5 py-2.5 rounded-2xl text-xs font-black transition-all cursor-pointer shadow-lg ${
                  eng.kill_switch
                    ? 'bg-emerald-500 hover:bg-emerald-400 text-slate-950'
                    : 'bg-rose-600 hover:bg-rose-500 text-white'
                }`}
              >
                <ShieldAlert className="h-4 w-4" />
                <span>
                  {switchingKill
                    ? '...'
                    : eng.kill_switch
                    ? isEn
                      ? 'Disable Kill Switch (Resume)'
                      : 'غیرفعال‌سازی Kill Switch (ازسرگیری ترید)'
                    : isEn
                    ? 'ACTIVATE KILL SWITCH'
                    : 'توقف اضطراری کل ربات‌ها (Kill Switch)'}
                </span>
              </button>
            )}
          </div>
        </div>

        {eng && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 pt-6 border-t border-white/10 text-xs">
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">سیگنال‌های اسکن‌شده</div>
              <div className="text-xl font-black mt-1">{eng.scanner_detected_signals.toLocaleString()}</div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">سیگنال‌های اجراشده توسط ربات</div>
              <div className="text-xl font-black text-emerald-400 mt-1">{eng.executed_signals_tracked.toLocaleString()}</div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">بازه اسکن صف (Poll)</div>
              <div className="text-xl font-black mt-1">{eng.poll_seconds}s</div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">حد ضرر روزانه سراسری</div>
              <div className="text-xl font-black text-amber-400 mt-1">{eng.max_daily_loss_pct}%</div>
            </div>
          </div>
        )}
      </div>

      {/* Configured User Bots Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Bot className="h-5 w-5 text-indigo-600" />
            <h3 className="text-sm font-black text-slate-900">
              {isEn ? 'Configured User Trading Bots' : 'وضعیت ربات‌های اتوترید کاربران'} ({data?.bots.length || 0})
            </h3>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-start">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
              <tr>
                <th className="py-3 px-4 text-start">کاربر</th>
                <th className="py-3 px-4 text-start">صرافی / بازار</th>
                <th className="py-3 px-4 text-start">درصد سرمایه</th>
                <th className="py-3 px-4 text-start">پیش‌نیازهای فنی</th>
                <th className="py-3 px-4 text-end">کنترل</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-400">در حال بارگذاری...</td>
                </tr>
              ) : (data?.bots || []).length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-400 font-bold">هیچ تنظیم رباتی ثبت نشده است.</td>
                </tr>
              ) : (
                data!.bots.map((b) => (
                  <tr key={b.id} className="hover:bg-slate-50">
                    <td className="py-3 px-4">
                      <div className="font-black text-slate-900">{b.user_name || '—'}</div>
                      <div className="font-mono text-[11px] text-slate-500">{b.user_email}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-black uppercase text-slate-800">{b.exchange_id}</span>
                      <span className="mr-1.5 px-2 py-0.5 rounded bg-slate-100 text-slate-600 font-mono text-[10px]">
                        {b.market_type}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono font-bold text-slate-700">
                      {b.capital_allocation_pct}%
                    </td>
                    <td className="py-3 px-4 space-y-1">
                      <div className="flex flex-wrap gap-1">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold inline-flex items-center gap-1 ${
                          b.has_active_credential ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
                        }`}>
                          {b.has_active_credential ? <><KeyRound className="h-3 w-3" /> API متصل</> : <><XCircle className="h-3 w-3" /> بدون API</>}
                        </span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold inline-flex items-center gap-1 ${
                          b.has_bot_addon_sub ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
                        }`}>
                          {b.has_bot_addon_sub ? <><Gem className="h-3 w-3" /> اشتراک ربات</> : <><XCircle className="h-3 w-3" /> بدون اشتراک ربات</>}
                        </span>
                      </div>
                      {b.bot_enabled && !b.ready_to_trade && (
                        <div className="text-[10px] font-black text-amber-700 inline-flex items-center gap-1"><AlertTriangle className="h-3 w-3" /> ربات روشن اما معامله باز نمی‌شود!</div>
                      )}
                      {b.ready_to_trade && (
                        <div className="text-[10px] font-black text-emerald-700 flex items-center gap-1">
                          <CheckCircle2 className="h-3 w-3" /> آماده معامله خودکار
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-4 text-end">
                      <button
                        disabled={togglingBotUser === b.id}
                        onClick={() => handleToggleUserBot(b.user_id, b.id)}
                        className={`px-3 py-1.5 rounded-xl font-black cursor-pointer ${
                          b.bot_enabled
                            ? 'bg-emerald-600 text-white hover:bg-emerald-700'
                            : 'bg-slate-200 text-slate-700 hover:bg-slate-300'
                        }`}
                      >
                        {b.bot_enabled ? 'روشن (خاموش کن)' : 'خاموش (روشن کن)'}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Vault Security Audit Logs */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm p-6 space-y-4">
        <div className="flex items-center gap-2">
          <History className="h-5 w-5 text-indigo-600" />
          <h3 className="text-sm font-black text-slate-900">
            {isEn ? 'Recent Vault & Admin Security Audit Stream' : 'جریان ممیزی امنیتی خزانه و تغییرات مدیریتی'}
          </h3>
        </div>
        <div className="space-y-2 max-h-80 overflow-y-auto text-xs">
          {(data?.vault_audit_logs || []).map((log) => (
            <div key={log.id} className="p-3 rounded-2xl border border-slate-200 bg-slate-50/70 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="space-y-0.5">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded bg-indigo-100 text-indigo-800 font-mono font-black text-[10px]">
                    {log.action}
                  </span>
                  <span className="font-mono font-bold text-slate-800">{log.user_email}</span>
                  {log.exchange_id && (
                    <span className="px-2 py-0.5 rounded bg-slate-200 text-slate-700 font-mono text-[10px]">
                      {log.exchange_id}
                    </span>
                  )}
                </div>
                <div className="text-[11px] text-slate-600">{log.details}</div>
              </div>
              <div className="text-[10px] font-mono text-slate-400 shrink-0">
                {log.timestamp ? new Date(log.timestamp).toLocaleString('fa-IR') : ''}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
