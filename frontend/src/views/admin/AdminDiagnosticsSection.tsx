import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import { AdminMasterService, DiagnosticsResponse } from '../../services/adminMaster';
import { AdminConfigService, TestConnectionResponse } from '../../services/adminConfig';
import { dispatchToast } from '../../services/toast';
import {
  CheckCircle2,
  Database,
  FileCode,
  RefreshCw,
  XCircle,
  Zap,
} from '../../components/common/TailwindIcons';

const ALL_SERVICES = [
  { id: 'sqlite_db', label: 'SQLite Vault DB' },
  { id: 'cloudflare_tunnel', label: 'Cloudflare Tunnel (.com & .ir)' },
  { id: 'scanner_health', label: 'Scanner Engine (:5500)' },
  { id: 'resend_com', label: 'Resend Mailer (.com)' },
  { id: 'resend_ir', label: 'Resend Mailer (.ir)' },
  { id: 'telegram_bot', label: 'Telegram Bot API' },
  { id: 'groq_ai', label: 'Groq AI (Llama-3.3)' },
  { id: 'google_oauth', label: 'Google OAuth SSO' },
  { id: 'keystore', label: 'Android Release Keystore' },
  { id: 'store_rsa', label: 'Myket Billing RSA Key' },
];

export const AdminDiagnosticsSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [loading, setLoading] = useState(true);
  const [diag, setDiag] = useState<DiagnosticsResponse | null>(null);

  // Full Probe Matrix
  const [probingAll, setProbingAll] = useState(false);
  const [probeResults, setProbeResults] = useState<Record<string, TestConnectionResponse>>({});

  // Log Tailer State
  const [logFile, setLogFile] = useState('backend.log');
  const [logGrep, setLogGrep] = useState('');
  const [logLines, setLogLines] = useState<string[]>([]);
  const [logLoading, setLogLoading] = useState(false);

  const loadDiag = useCallback(async () => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getDiagnostics();
      setDiag(res);
    } catch (err: any) {
      dispatchToast(err.message || 'Diagnostics load failed', 'error');
    } finally {
      setLoading(false);
    }
  }, []);

  const loadLogs = useCallback(async (targetFile = logFile) => {
    setLogLoading(true);
    try {
      const res = await AdminMasterService.tailLogs(targetFile, 150, logGrep || undefined);
      setLogLines(res.lines || []);
      if (res.message && (!res.lines || res.lines.length === 0)) {
        setLogLines([`[INFO] ${res.message}`]);
      }
    } catch (err: any) {
      dispatchToast(err.message || 'Log fetch failed', 'error');
    } finally {
      setLogLoading(false);
    }
  }, [logFile, logGrep]);

  useEffect(() => {
    loadDiag();
    loadLogs('backend.log');
  }, []);

  const handleRunAllProbes = async () => {
    setProbingAll(true);
    const out: Record<string, TestConnectionResponse> = {};
    await Promise.all(
      ALL_SERVICES.map(async (srv) => {
        try {
          out[srv.id] = await AdminConfigService.testConnection(srv.id);
        } catch (err: any) {
          out[srv.id] = {
            success: false,
            service: srv.id,
            status_code: 500,
            latency_ms: 0,
            message: err.message,
          };
        }
      })
    );
    setProbeResults(out);
    setProbingAll(false);
    const okCount = Object.values(out).filter((r) => r.success).length;
    dispatchToast(`آزمون جامع تکمیل شد: ${okCount} از ${ALL_SERVICES.length} سرویس متصل.`, okCount === ALL_SERVICES.length ? 'success' : 'warning');
  };

  return (
    <div className="space-y-6">
      {/* 1. Unified 10-Service Probe Scorecard */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Zap className="h-5 w-5 text-indigo-600" />
            <div>
              <h3 className="text-sm font-black text-slate-900">
                {isEn ? 'Live Infrastructure & API Scorecard' : 'پایش سلامت زنده تمامی ۱۰ سرویس و زیرساخت'}
              </h3>
              <p className="text-[11px] text-slate-500">
                تست واقعی هم‌زمان دیتابیس، تونل کلودفلر، ایمیل Resend دو دامنه، تلگرام، هوش مصنوعی Groq و کلیدهای اندروید
              </p>
            </div>
          </div>

          <button
            disabled={probingAll}
            onClick={handleRunAllProbes}
            className="flex items-center gap-2 px-5 py-2.5 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-black cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${probingAll ? 'animate-spin' : ''}`} />
            <span>{probingAll ? 'در حال پینگ همه سرویس‌ها...' : 'اجرای تست جامع همه سرویس‌ها'}</span>
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
          {ALL_SERVICES.map((srv) => {
            const r = probeResults[srv.id];
            return (
              <div
                key={srv.id}
                className={`p-3.5 rounded-2xl border transition-all ${
                  !r
                    ? 'bg-slate-50 border-slate-200'
                    : r.success
                    ? 'bg-emerald-50 border-emerald-200'
                    : 'bg-rose-50 border-rose-200'
                }`}
              >
                <div className="flex items-center justify-between font-black">
                  <span className="truncate">{srv.label}</span>
                  {r &&
                    (r.success ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                    ) : (
                      <XCircle className="h-4 w-4 text-rose-600 shrink-0" />
                    ))}
                </div>
                {r ? (
                  <div className="text-[10px] mt-1.5 space-y-0.5">
                    <div className="font-mono font-bold">{r.latency_ms}ms | HTTP {r.status_code}</div>
                    <div className="truncate text-slate-600" title={r.message}>{r.message}</div>
                  </div>
                ) : (
                  <div className="text-[10px] text-slate-400 mt-1.5">آماده بررسی زنده</div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 2. Live Server Logs Tailer */}
      <div className="bg-slate-950 rounded-3xl border border-slate-800 p-6 text-white shadow-xl space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <FileCode className="h-5 w-5 text-emerald-400" />
            <h3 className="text-sm font-black">مشاهده زنده لاگ‌های سرور (Log Tailer)</h3>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              value={logFile}
              onChange={(e) => {
                setLogFile(e.target.value);
                loadLogs(e.target.value);
              }}
              className="px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-slate-200 font-mono"
            >
              {(diag?.available_logs || [{ name: 'backend.log' }, { name: 'scanner.log' }]).map((lf) => (
                <option key={lf.name} value={lf.name}>{lf.name}</option>
              ))}
            </select>
            <input
              type="text"
              value={logGrep}
              onChange={(e) => setLogGrep(e.target.value)}
              placeholder="فیلتر متن (مثلاً ERROR)..."
              className="px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-slate-200 font-mono"
            />
            <button
              onClick={() => loadLogs(logFile)}
              disabled={logLoading}
              className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 font-black cursor-pointer"
            >
              {logLoading ? '...' : 'بروزرسانی لاگ'}
            </button>
          </div>
        </div>

        <pre
          dir="ltr"
          className="bg-black/60 border border-slate-800 rounded-2xl p-4 font-mono text-[11px] text-emerald-300 max-h-80 overflow-auto leading-relaxed whitespace-pre-wrap"
        >
          {logLines.length > 0 ? logLines.join('\n') : 'No log lines loaded.'}
        </pre>
      </div>

      {/* 3. Database Tables & Env Backups */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 text-xs">
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-black text-sm text-slate-900">
              <Database className="h-5 w-5 text-indigo-600" />
              <span>بازرسی جداول پایگاه داده ({diag?.database.size_kb || 0} KB)</span>
            </div>
            <button onClick={loadDiag} className="p-1.5 rounded-lg border border-slate-200 cursor-pointer">
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {(diag?.database.tables || []).map((tb) => (
              <div key={tb.table} className="p-2.5 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between">
                <span className="font-mono text-[10px] font-bold text-slate-700 truncate">{tb.table}</span>
                <span className="font-mono font-black text-indigo-600">{tb.rows}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3">
          <h3 className="text-sm font-black text-slate-900">نسخه‌های پشتیبان خودکار فایل تنظیمات (.env.bak)</h3>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {(diag?.env_backups || []).length === 0 ? (
              <p className="text-slate-400">هنوز بکاپی ثبت نشده است.</p>
            ) : (
              diag!.env_backups.map((b) => (
                <div key={b.name} className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between font-mono">
                  <span className="font-bold text-slate-800">{b.name}</span>
                  <span className="text-[10px] text-slate-500">
                    {b.size_bytes} B • {new Date(b.modified_at).toLocaleString('fa-IR')}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
