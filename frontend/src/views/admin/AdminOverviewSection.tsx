import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import { AdminMasterService, OverviewResponse } from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  Activity,
  AlertTriangle,
  Bell,
  Bot,
  CheckCircle2,
  CreditCard,
  Globe,
  Key,
  Mail,
  MessageSquare,
  Radio,
  RefreshCw,
  Send,
  ShieldAlert,
  Smartphone,
  TrendingUp,
  Users,
  Wallet,
  Zap,
} from '../../components/common/TailwindIcons';

interface Props {
  onNavigateSection: (section: string) => void;
}

export const AdminOverviewSection: React.FC<Props> = ({ onNavigateSection }) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<OverviewResponse | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getOverview();
      setData(res);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load overview telemetry', 'error');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const kpis = data?.kpis;
  const accounts = data?.email_quota?.accounts || {};

  return (
    <div className="space-y-6">
      {/* Top Hero Banner */}
      <div className="rounded-3xl bg-gradient-to-br from-slate-900 via-brand-950 to-slate-900 p-6 sm:p-8 text-white shadow-xl border border-slate-800">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/20 border border-emerald-400/30 text-emerald-300 text-xs font-bold">
              <Activity className="h-3.5 w-3.5 animate-pulse" />
              <span>{isEn ? 'Live Platform Telemetry' : 'تلمتری زنده کل زیرساخت IBO-TS'}</span>
            </div>
            <h2 className="text-2xl font-black">
              {isEn ? 'Master Operations Command Center' : 'مرکز فرماندهی و پایش سلامت یکپارچه سامانه'}
            </h2>
            <p className="text-xs text-slate-300 max-w-2xl">
              {isEn
                ? 'Real-time overview of user accounts, subscription revenue, automated trading bots, dual-domain email quotas, and detected operational anomalies.'
                : 'نمای لحظه‌ای وضعیت کاربران، درآمد اشتراک‌ها، ربات‌های اتوترید، سهمیه ایمیل دو دامنه (.com / .ir) و رادار خودکار کشف مشکلات احتمالی.'}
            </p>
          </div>
          <button
            onClick={load}
            disabled={loading}
            className="self-start md:self-auto flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-white/10 hover:bg-white/20 text-xs font-bold border border-white/10 transition-all cursor-pointer"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            <span>{isEn ? 'Refresh Telemetry' : 'بروزرسانی لحظه‌ای'}</span>
          </button>
        </div>

        {/* KPI Cards inside Dark Command Header */}
        {kpis && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-6 pt-6 border-t border-white/10">
            <button
              onClick={() => onNavigateSection('users')}
              className="text-start bg-white/5 hover:bg-white/10 rounded-2xl p-4 border border-white/5 transition-all cursor-pointer"
            >
              <div className="flex items-center justify-between text-xs text-slate-400 font-bold">
                <span>{isEn ? 'Total Users' : 'کل کاربران سامانه'}</span>
                <Users className="h-4 w-4 text-brand-400" />
              </div>
              <div className="text-2xl font-black mt-1">{kpis.total_users.toLocaleString()}</div>
              <div className="text-[11px] text-emerald-400 mt-0.5 inline-flex items-center gap-1">
                {kpis.verified_pct}% {isEn ? 'verified' : 'تایید شده'}
                {kpis.locked_users > 0 && <span className="inline-flex items-center gap-0.5">• {kpis.locked_users} <ShieldAlert className="w-3 h-3 text-rose-400" /></span>}
              </div>
            </button>

            <button
              onClick={() => onNavigateSection('subscriptions')}
              className="text-start bg-white/5 hover:bg-white/10 rounded-2xl p-4 border border-white/5 transition-all cursor-pointer"
            >
              <div className="flex items-center justify-between text-xs text-slate-400 font-bold">
                <span>{isEn ? 'Active Subscriptions' : 'اشتراک‌های فعال'}</span>
                <CreditCard className="h-4 w-4 text-emerald-400" />
              </div>
              <div className="text-2xl font-black mt-1">{kpis.active_subscriptions}</div>
              <div className="text-[11px] text-slate-300 mt-0.5">
                ${kpis.revenue_usdt.toLocaleString()} | {kpis.revenue_toman.toLocaleString()} T
              </div>
            </button>

            <button
              onClick={() => onNavigateSection('trading')}
              className="text-start bg-white/5 hover:bg-white/10 rounded-2xl p-4 border border-white/5 transition-all cursor-pointer"
            >
              <div className="flex items-center justify-between text-xs text-slate-400 font-bold">
                <span>{isEn ? 'Auto-Trading Bots' : 'ربات‌های فعال'}</span>
                <Bot className="h-4 w-4 text-amber-400" />
              </div>
              <div className="text-2xl font-black mt-1">{kpis.active_bots}</div>
              <div className="text-[11px] mt-0.5">
                {kpis.autotrade_kill_switch ? (
                  <span className="text-rose-400 font-bold">KILL SWITCH ON</span>
                ) : (
                  <span className="text-emerald-400">
                    {kpis.active_exchanges} {isEn ? 'exchanges linked' : 'صرافی متصل'}
                  </span>
                )}
              </div>
            </button>

            <button
              onClick={() => onNavigateSection('support')}
              className="text-start bg-white/5 hover:bg-white/10 rounded-2xl p-4 border border-white/5 transition-all cursor-pointer"
            >
              <div className="flex items-center justify-between text-xs text-slate-400 font-bold">
                <span>{isEn ? 'Inbox & Comms' : 'تیکت و ایمیل ۲۴س'}</span>
                <Mail className="h-4 w-4 text-brand-400" />
              </div>
              <div className="text-2xl font-black mt-1">{kpis.unread_tickets}</div>
              <div className="text-[11px] text-slate-300 mt-0.5 inline-flex items-center gap-1">
                {isEn ? 'Unread tickets' : 'تیکت باز'} • {kpis.sent_emails_24h} <Mail className="w-3 h-3 text-brand-400" />
              </div>
            </button>
          </div>
        )}
      </div>

      {/* Two-Column Diagnostic Radar & Dual-Domain Email Quota */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Anomaly Radar */}
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center border border-amber-200">
                <ShieldAlert className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-sm font-black text-slate-900">
                  {isEn ? 'Automated Anomaly & Problem Radar' : 'رادار هوشمند کشف مشکلات و موارد نیازمند اقدام'}
                </h3>
                <p className="text-[11px] text-slate-500">
                  {isEn ? 'Live diagnostic checks across database, users, bots & queues' : 'پایش خودکار خطاهای کاربران، ربات‌های ناقص، ایمیل‌های ناموفق و صف‌های معطل'}
                </p>
              </div>
            </div>
            <span className="text-xs font-black px-2.5 py-1 rounded-full bg-slate-100 text-slate-700">
              {data?.anomalies.length || 0} {isEn ? 'alerts' : 'مورد'}
            </span>
          </div>

          {loading && !data ? (
            <div className="py-10 text-center text-xs text-slate-400">در حال اسکن سیستم...</div>
          ) : data?.anomalies.length === 0 ? (
            <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-6 text-center space-y-2">
              <CheckCircle2 className="h-8 w-8 text-emerald-600 mx-auto" />
              <div className="text-sm font-black text-emerald-900">
                {isEn ? 'All Systems Nominal — Zero Anomalies' : 'وضعیت کامل نرمال — هیچ خطا یا ناهنجاری یافت نشد'}
              </div>
              <p className="text-xs text-emerald-700">
                {isEn ? 'No locked accounts, failed emails, or misconfigured bots detected.' : 'تمام حساب‌ها، ربات‌ها، صف‌های تسویه و ارسال ایمیل در وضعیت سالم قرار دارند.'}
              </p>
            </div>
          ) : (
            <div className="space-y-2.5">
              {data?.anomalies.map((an) => {
                const badgeClass =
                  an.severity === 'critical'
                    ? 'bg-rose-50 border-rose-200 text-rose-800'
                    : an.severity === 'warning'
                    ? 'bg-amber-50 border-amber-200 text-amber-900'
                    : 'bg-brand-50 border-brand-200 text-brand-900';
                return (
                  <div
                    key={an.id}
                    className={`flex items-center justify-between gap-3 p-3.5 rounded-2xl border ${badgeClass}`}
                  >
                    <div className="flex items-center gap-2.5">
                      <AlertTriangle className="h-4 w-4 shrink-0" />
                      <span className="text-xs font-bold">{isEn ? an.title_en : an.title_fa}</span>
                    </div>
                    <button
                      onClick={() => onNavigateSection(an.target_section)}
                      className="shrink-0 px-3 py-1.5 rounded-xl bg-white text-slate-800 hover:bg-slate-900 hover:text-white text-[11px] font-black shadow-sm transition-all cursor-pointer"
                    >
                      {isEn ? 'Inspect' : 'بررسی و رفع'}
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Dual-Domain Email Quota & Channels */}
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-xl bg-brand-50 text-brand-600 flex items-center justify-center border border-brand-200">
                <Globe className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-sm font-black text-slate-900">
                  {isEn ? 'Dual-Domain Quota & Channel Reach' : 'سهمیه ارسال ایمیل دو دامنه و کانال‌های ارتباطی'}
                </h3>
                <p className="text-[11px] text-slate-500">
                  {isEn ? 'Resend quotas (ibo-ts.ir & ibo-ts.com), Telegram & Push reach' : 'پایش مصرف روزانه/ماهانه Resend برای دات‌آی‌آر و دات‌کام به همراه تلگرام و پوش'}
                </p>
              </div>
            </div>
          </div>

          <div className="space-y-3">
            {['ir', 'com'].map((domKey) => {
              const acc = accounts[domKey] || {};
              const dailyPct = Number(acc.daily_pct || 0);
              const monthlyPct = Number(acc.monthly_pct || 0);
              return (
                <div key={domKey} className="p-3.5 rounded-2xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="flex items-center justify-between text-xs font-black text-slate-800">
                    <span className="inline-flex items-center gap-1.5"><Globe className="w-3.5 h-3.5 text-brand-600" /> {domKey === 'ir' ? 'ibo-ts.ir (Persian RTL)' : 'ibo-ts.com (Global LTR)'}</span>
                    <span className="font-mono text-brand-600">
                      {acc.daily_sent || 0} / {acc.daily_limit || 100} {isEn ? 'today' : 'امروز'} ({dailyPct}%)
                    </span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-200 overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all ${
                        dailyPct >= 80 ? 'bg-rose-500' : dailyPct >= 50 ? 'bg-amber-500' : 'bg-emerald-500'
                      }`}
                      style={{ width: `${Math.min(100, Math.max(2, dailyPct))}%` }}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-slate-500">
                    <span>
                      {isEn ? 'Monthly:' : 'ماهانه:'} {acc.monthly_sent || 0} / {acc.monthly_limit || 3000} ({monthlyPct}%)
                    </span>
                    <span className="inline-flex items-center gap-1 font-bold">
                      {acc.throttled ? <><ShieldAlert className="w-3.5 h-3.5 text-rose-600" /> Throttled</> : <><CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" /> Ready</>}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          {kpis && (
            <div className="grid grid-cols-3 gap-2 pt-2">
              <button
                onClick={() => onNavigateSection('notifications')}
                className="p-3 rounded-2xl bg-brand-50 hover:bg-brand-100 border border-brand-200 text-center transition-all cursor-pointer"
              >
                <Send className="h-4 w-4 text-brand-600 mx-auto mb-1" />
                <div className="text-sm font-black text-slate-900">{kpis.telegram_linked}</div>
                <div className="text-[10px] font-bold text-slate-600">{isEn ? 'Telegram Linked' : 'اتصال تلگرام'}</div>
              </button>
              <button
                onClick={() => onNavigateSection('notifications')}
                className="p-3 rounded-2xl bg-purple-50 hover:bg-purple-100 border border-purple-200 text-center transition-all cursor-pointer"
              >
                <Bell className="h-4 w-4 text-purple-600 mx-auto mb-1" />
                <div className="text-sm font-black text-slate-900">{kpis.push_subscribers}</div>
                <div className="text-[10px] font-bold text-slate-600">{isEn ? 'Web Push' : 'پوش مرورگر'}</div>
              </button>
              <button
                onClick={() => onNavigateSection('accounting')}
                className="p-3 rounded-2xl bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-center transition-all cursor-pointer"
              >
                <Wallet className="h-4 w-4 text-emerald-600 mx-auto mb-1" />
                <div className="text-sm font-black text-slate-900">{kpis.pending_payouts}</div>
                <div className="text-[10px] font-bold text-slate-600">{isEn ? 'Pending Payouts' : 'تسویه معوق'}</div>
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Specialized Modules Directory Grid */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h3 className="text-sm font-black text-slate-900">
          {isEn ? 'Specialized CMS Sections' : 'دسترسی سریع به صفحات فوق‌تخصصی بخش‌های سامانه'}
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {[
            {
              id: 'users',
              icon: <Users className="h-5 w-5 text-brand-600" />,
              title: isEn ? 'Ultra-Flexible Users' : 'مدیریت منعطف کاربران',
              desc: isEn ? '360° user dossier, issue fix, unlock, edit, grant sub' : 'پرونده ۳۶۰ درجه، ویرایش، رفع قفل، عیب‌یابی و تمدید دستی',
            },
            {
              id: 'subscriptions',
              icon: <CreditCard className="h-5 w-5 text-emerald-600" />,
              title: isEn ? 'Plans & Transactions' : 'اشتراک‌ها و تعرفه‌ها',
              desc: isEn ? 'Global order ledger, TX verification & plan pricing' : 'مدیریت تعرفه‌های قیمتی، تایید تراکنش و تمدید اشتراک',
            },
            {
              id: 'trading',
              icon: <Bot className="h-5 w-5 text-amber-600" />,
              title: isEn ? 'Bots, Vault & Scanner' : 'ربات‌ها، خزانه و اسکنر',
              desc: isEn ? 'Auto-trader Kill Switch, active bots & audit trail' : 'کلید اضطراری اتوترید، وضعیت ربات‌ها و لاگ‌های خزانه',
            },
            {
              id: 'support',
              icon: <MessageSquare className="h-5 w-5 text-brand-600" />,
              title: isEn ? 'Support & Email Logs' : 'پشتیبانی و ایمیل‌ها',
              desc: isEn ? 'Ticket inbox, Resend telemetry, failed log inspector' : 'پاسخ به تیکت‌ها، مانیتورینگ ایمیل‌های ناموفق و ارسال مستقیم',
            },
            {
              id: 'notifications',
              icon: <Send className="h-5 w-5 text-brand-600" />,
              title: isEn ? 'Telegram & Web Push' : 'تلگرام و نوتیفیکیشن',
              desc: isEn ? 'Linked TG users, Web Push subscribers & live send' : 'کاربران متصل تلگرام، پوش وب و ارسال پیام فوری به کانال',
            },
            {
              id: 'accounting',
              icon: <TrendingUp className="h-5 w-5 text-violet-600" />,
              title: isEn ? 'Affiliate Ledger' : 'حساب‌وکتاب همکاران',
              desc: isEn ? 'Partner commissions, payout queue & referral tree' : 'تراز مالی، تسویه تتر همکاران و تنظیمات پلکان پورسانت',
            },
            {
              id: 'configs',
              icon: <Key className="h-5 w-5 text-teal-600" />,
              title: isEn ? '100% System Configs' : 'پیکربندی و کلیدهای سیستم',
              desc: isEn ? 'Env keys, Keystore/v1-v3 APK, live ping tests' : 'کلیدهای Resend، اندروید APK، OAuth و تست اتصال زنده',
            },
            {
              id: 'signals',
              icon: <Radio className="h-5 w-5 text-amber-600" />,
              title: isEn ? 'Signals & Scanner Feed' : 'سیگنال‌ها و اسکنر زنده',
              desc: isEn ? 'Audited trades, detected signals & win-rate inspector' : 'ژورنال سیگنال‌ها، کارنامه معاملات و وضعیت اسکنر',
            },
            {
              id: 'stores',
              icon: <Smartphone className="h-5 w-5 text-emerald-700" />,
              title: isEn ? '10-Store APKs & SEO' : 'استورها (۱۰ APK) و سئو',
              desc: isEn ? '10 APK builds compliance, Bazaar OAuth & sitemaps' : '۱۰ مارکت اندروید، مجوز OAuth کافه‌بازار و فایل‌های سئو',
            },
            {
              id: 'diagnostics',
              icon: <Zap className="h-5 w-5 text-rose-600" />,
              title: isEn ? 'Diagnostics & Logs' : 'عیب‌یابی و لاگ‌های سرور',
              desc: isEn ? 'DB table inspector, server log tailer & backups' : 'لاگ زنده backend/scanner، جداول دیتابیس و بکاپ‌ها',
            },
          ].map((card) => (
            <button
              key={card.id}
              onClick={() => onNavigateSection(card.id)}
              className="text-start p-4 rounded-2xl border border-slate-200 hover:border-brand-400 hover:shadow-md bg-slate-50/60 hover:bg-white transition-all cursor-pointer space-y-2"
            >
              <div className="flex items-center gap-2">
                {card.icon}
                <span className="text-xs font-black text-slate-900">{card.title}</span>
              </div>
              <p className="text-[11px] text-slate-500 leading-relaxed">{card.desc}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
