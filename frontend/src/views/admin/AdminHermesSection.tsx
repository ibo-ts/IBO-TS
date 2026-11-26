import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import { AdminMasterService } from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  Bot,
  Calendar,
  ExternalLink,
  RefreshCw,
  Send,
  ShieldAlert,
  Sparkles,
  TrendingUp,
} from '../../components/common/TailwindIcons';

export const AdminHermesSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [loading, setLoading] = useState(true);
  const [pulsing, setPulsing] = useState(false);
  const [snapshot, setSnapshot] = useState<Record<string, any> | null>(null);
  const [history, setHistory] = useState<Array<Record<string, any>>>([]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getHermesIntelligence();
      setSnapshot(res.current_snapshot);
      setHistory(res.history || []);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load Hermes intelligence', 'error');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleRunPulseNow = async () => {
    setPulsing(true);
    try {
      const res = await AdminMasterService.triggerHermesPulseNow();
      dispatchToast(res.message, res.telegram_sent ? 'success' : 'warning');
      await load();
    } catch (err: any) {
      dispatchToast(err.message || 'Pulse trigger failed', 'error');
    } finally {
      setPulsing(false);
    }
  };

  const seoScores = snapshot?.seo_audit?.scores || {};
  const bugScan = snapshot?.bug_scan || {};
  const commits: string[] = snapshot?.git_progress?.recent_commits || [];

  return (
    <div className="space-y-6">
      {/* Header & Instant Trigger */}
      <div className="rounded-3xl border border-indigo-200 bg-gradient-to-br from-indigo-900 via-slate-900 to-slate-950 p-6 sm:p-8 text-white shadow-xl space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/20 border border-indigo-400/30 text-indigo-300 text-xs font-bold">
              <Bot className="h-3.5 w-3.5" />
              <span>Hermes Dynamic Engineering & AI Strategist</span>
            </div>
            <h3 className="text-2xl font-black">
              {isEn ? 'Hermes AI Operations & Hourly Intelligence' : 'گزارش‌گر هوشمند ساعتی هرمس، باگ‌یاب و ایده‌پرداز React / SEO'}
            </h3>
            <p className="text-xs text-slate-300 max-w-2xl leading-relaxed">
              {isEn
                ? 'Every hour, Hermes runs real log/DB bug scans, deterministic SEO/GEO/AEO audits, Git delta tracking, and non-repetitive Groq Llama-3.3 ideation.'
                : 'هر ۱ ساعت به صورت خودکار لاگ‌های سرور و دیتابیس را برای یافتن باگ اسکن کرده، امتیاز واقعی SEO/GEO/AEO و تغییرات Git را بررسی می‌کند و با هوش مصنوعی ایده‌های غیرتکراری React و برنامه ساعت آینده را به تلگرام می‌فرستد.'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              disabled={pulsing}
              onClick={handleRunPulseNow}
              className="inline-flex items-center gap-2 rounded-2xl bg-emerald-500 hover:bg-emerald-400 px-5 py-3 text-xs font-black text-slate-950 shadow-lg transition-all cursor-pointer disabled:opacity-50"
            >
              <Send className={`h-4 w-4 ${pulsing ? 'animate-pulse' : ''}`} />
              <span>{pulsing ? 'در حال اسکن و ارسال...' : 'اجرای اسکن زنده و ارسال گزارش تلگرام'}</span>
            </button>

            <button
              onClick={load}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-2xl bg-white/10 hover:bg-white/20 px-4 py-3 text-xs font-bold text-white border border-white/10 cursor-pointer"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              <span>بروزرسانی</span>
            </button>

            <a
              href="/admin/hermes/"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-2xl bg-indigo-600 hover:bg-indigo-500 px-4 py-3 text-xs font-black text-white transition-all"
            >
              <span>داشبورد ۹۱۱۹</span>
              <ExternalLink className="h-4 w-4" />
            </a>
          </div>
        </div>

        {/* Real-time Snapshot Strip */}
        {snapshot && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-4 border-t border-white/10 text-xs">
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">امتیاز SEO / GEO / AEO</div>
              <div className="text-lg font-black text-emerald-400 mt-1">
                {seoScores.seo ?? 0}% / {seoScores.geo ?? 0}% / {seoScores.aeo ?? 0}%
              </div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">خطاهای لاگ اخیر</div>
              <div className={`text-lg font-black mt-1 ${(bugScan.log_errors_recent || 0) > 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
                {bugScan.log_errors_recent ?? 0} مورد
              </div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">تغییرات اخیر Git</div>
              <div className="text-lg font-black text-indigo-300 mt-1">{commits.length} کامیت</div>
            </div>
            <div className="bg-white/5 rounded-2xl p-3.5 border border-white/5">
              <div className="text-slate-400 font-bold">چرخه‌های ثبت‌شده</div>
              <div className="text-lg font-black text-amber-300 mt-1">{history.length} گزارش</div>
            </div>
          </div>
        )}
      </div>

      {/* Hourly History Feed */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4 text-xs">
        <div className="flex items-center gap-2 font-black text-sm text-slate-900">
          <Sparkles className="h-5 w-5 text-indigo-600" />
          <span>تاریخچه گزارش‌های هوشمند ساعتی (بدون تکرار)</span>
        </div>

        {history.length === 0 ? (
          <div className="p-8 text-center text-slate-400 font-bold bg-slate-50 rounded-2xl border border-slate-100">
            هنوز چرخه جدیدی ثبت نشده است؛ دکمه سبز «اجرای اسکن زنده و ارسال گزارش تلگرام» را بزنید تا اولین گزارش واقعی تولید شود.
          </div>
        ) : (
          <div className="space-y-3">
            {history.map((h, i) => {
              const ai = h.ai_insights || {};
              const sc = h.seo_audit?.scores || {};
              return (
                <div key={i} className="p-4 rounded-2xl border border-slate-200 bg-slate-50/70 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-black text-slate-900">
                      چرخه #{h.cycle_number} •{' '}
                      <span className="font-mono text-indigo-600">{ai.source || 'local'}</span>
                    </span>
                    <span className="font-mono text-[11px] text-slate-500">
                      SEO: {sc.seo ?? 0}% | GEO: {sc.geo ?? 0}% | AEO: {sc.aeo ?? 0}% •{' '}
                      {h.timestamp ? new Date(h.timestamp).toLocaleString('fa-IR') : ''}
                    </span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 pt-1">
                    <div className="p-2.5 rounded-xl bg-white border border-slate-200">
                      <span className="font-black text-rose-700 inline-flex items-center gap-1 mb-0.5"><ShieldAlert className="w-3.5 h-3.5" /> وضعیت باگ‌ها:</span>
                      <span className="text-slate-700 block">{ai.bug_assessment || '—'}</span>
                    </div>
                    <div className="p-2.5 rounded-xl bg-white border border-slate-200">
                      <span className="font-black text-emerald-700 inline-flex items-center gap-1 mb-0.5"><TrendingUp className="w-3.5 h-3.5" /> اقدام SEO/GEO/AEO:</span>
                      <span className="text-slate-700 block">{ai.seo_action || '—'}</span>
                    </div>
                    <div className="p-2.5 rounded-xl bg-white border border-slate-200">
                      <span className="font-black text-indigo-700 inline-flex items-center gap-1 mb-0.5"><Sparkles className="w-3.5 h-3.5" /> ایده React UI/UX:</span>
                      <span className="text-slate-700 block">{ai.react_ui_idea || '—'}</span>
                    </div>
                    <div className="p-2.5 rounded-xl bg-white border border-slate-200">
                      <span className="font-black text-amber-700 inline-flex items-center gap-1 mb-0.5"><Calendar className="w-3.5 h-3.5" /> برنامه ساعت آینده:</span>
                      <span className="text-slate-700 block">{ai.next_hour_plan || '—'}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Embedded Hermes Port 9119 Dashboard */}
      <div className="rounded-3xl border border-slate-200 bg-slate-950 overflow-hidden shadow-lg h-[540px]">
        <iframe
          src="/admin/hermes/"
          title="Hermes Web Dashboard"
          className="w-full h-full border-0"
          sandbox="allow-same-origin allow-scripts allow-forms allow-popups"
        />
      </div>
    </div>
  );
};
