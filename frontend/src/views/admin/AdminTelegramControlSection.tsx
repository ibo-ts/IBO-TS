import React, { useCallback, useEffect, useState } from 'react';
import { useI18n } from '../../i18n';
import { dispatchToast } from '../../services/toast';
import {
  AnalyticsReconciliationReport,
  ApprovalItem,
  AuditEventItem,
  ControlPlaneOverview,
  OwnerAccountControlOverview,
  TelegramControlService,
} from '../../services/telegramControl';
import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  FileText,
  Globe,
  Lock,
  Radio,
  RefreshCw,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  XCircle,
} from '../../components/common/TailwindIcons';

export const AdminTelegramControlSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState(false);
  const [overview, setOverview] = useState<ControlPlaneOverview | null>(null);
  const [accountCtrl, setAccountCtrl] = useState<OwnerAccountControlOverview | null>(null);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [audit, setAudit] = useState<AuditEventItem[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsReconciliationReport | null>(null);

  const [haltReason, setHaltReason] = useState('');
  const [eventForm, setEventForm] = useState({
    event_type: 'platform_release',
    event_id: '',
    source_name: 'IBO-TS Operations',
    language: 'fa' as 'fa' | 'en',
    target_surface: 'public_channel' as 'public_channel' | 'test_channel',
    domain: 'ir' as 'ir' | 'com',
    landing_path: '/releases',
    hashtags: '#IBO_TS',
    headline: '',
    detail: '',
  });
  const [inviteForm, setInviteForm] = useState({
    name: 'VIP Invite',
    member_limit: 1,
    expire_minutes: 60,
    surface: 'public_channel' as 'test_channel' | 'public_channel',
  });
  const [liveBotInfo, setLiveBotInfo] = useState<{
    public_channel?: {
      configured: boolean;
      ok?: boolean;
      chat_id?: string | null;
      title?: string | null;
      member_count?: number | null;
      bot_username?: string | null;
      bot_status?: string | null;
      can_post_messages?: boolean;
      can_invite_users?: boolean;
    };
  } | null>(null);
  const [lastInviteUrl, setLastInviteUrl] = useState('');
  const [newChannelTitle, setNewChannelTitle] = useState('IBO-TS Staging Test');
  const [tdlibStats, setTdlibStats] = useState<{
    channel_ref: string;
    title?: string | null;
    participants_count?: number | null;
    broadcast_stats_available: boolean;
    broadcast_stats: Record<string, any>;
  } | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [ov, ac, ap, au, an, li] = await Promise.all([
        TelegramControlService.getOverview(),
        TelegramControlService.getAccountControl(),
        TelegramControlService.listApprovals(),
        TelegramControlService.listAudit(25),
        TelegramControlService.getAnalyticsReconciliation(),
        TelegramControlService.getLiveChannelInfo().catch(() => null),
      ]);
      setOverview(ov);
      setAccountCtrl(ac);
      setApprovals(ap);
      setAudit(au);
      setAnalytics(an);
      setLiveBotInfo(li);
    } catch (err: any) {
      dispatchToast(err.message || 'خطا در بارگذاری کنترل‌پلین تلگرام', 'error');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleEmergencyToggle = async (halted: boolean) => {
    const reason = haltReason.trim() || (halted ? 'توقف اضطراری توسط مالک سیستم' : 'بازگشایی مجاز توسط مالک');
    setBusyAction(true);
    try {
      await TelegramControlService.toggleEmergencyStop(halted, reason);
      dispatchToast(halted ? 'کلید توقف اضطراری فعال شد.' : 'حالت توقف اضطراری برداشته شد.', halted ? 'warning' : 'success');
      setHaltReason('');
      await loadAll();
    } catch (err: any) {
      dispatchToast(err.message || 'خطا در تغییر کلید اضطراری', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const handleSaveOwnerPolicy = async () => {
    if (!accountCtrl) return;
    setBusyAction(true);
    try {
      const updated = await TelegramControlService.updateAccountControl({
        surface_mode: accountCtrl.surface_mode,
        ...accountCtrl.permissions,
        test_channel_id: accountCtrl.targets.test_channel_id,
        prod_channel_id: accountCtrl.targets.prod_channel_id,
        max_posts_per_day: accountCtrl.targets.max_posts_per_day,
      });
      setAccountCtrl(updated);
      dispatchToast('سیاست دسترسی اکانت تلگرام مالک با موفقیت ذخیره شد.', 'success');
      await loadAll();
    } catch (err: any) {
      dispatchToast(err.message || 'خطا در ذخیره سیاست دسترسی', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const handleJobStatus = async (jobKey: string, status: 'enabled' | 'paused' | 'disabled') => {
    setBusyAction(true);
    try {
      await TelegramControlService.updateJobStatus(jobKey, status);
      dispatchToast(`وضعیت ${jobKey} به ${status} تغییر یافت.`, 'info');
      await loadAll();
    } catch (err: any) {
      dispatchToast(err.message || 'خطا در تغییر وضعیت شغل', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const handleQueueEvent = async () => {
    if (!eventForm.event_id.trim() || !eventForm.headline.trim() || !eventForm.detail.trim()) {
      dispatchToast('شناسه رویداد، تیتر و متن رویداد واقعی را وارد کنید.', 'error');
      return;
    }
    setBusyAction(true);
    try {
      const res = await TelegramControlService.queueEventDraft({
        event_type: eventForm.event_type,
        event_id: eventForm.event_id.trim(),
        source_name: eventForm.source_name.trim(),
        occurred_at: new Date().toISOString(),
        verified: true,
        material: true,
        language: eventForm.language,
        target_surface: eventForm.target_surface,
        recipient_opted_in: true,
        domain: eventForm.domain,
        landing_path: eventForm.landing_path.trim() || '/',
        hashtags: eventForm.hashtags.split(/\s+/).filter(Boolean),
        summary_facts: {
          headline: eventForm.headline.trim(),
          detail: eventForm.detail.trim(),
        },
      });
      if (res.accepted) {
        dispatchToast(`پیش‌نویس #${res.draft_id} در صف تایید ثبت شد.`, 'success');
        setEventForm({ ...eventForm, event_id: '', headline: '', detail: '' });
      } else {
        dispatchToast(`رد شد: ${res.reason}`, 'warning');
      }
      await loadAll();
    } catch (err: any) {
      dispatchToast(err.message || 'خطا در ثبت رویداد', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const handleDraftDecision = async (id: number, decision: 'approved' | 'rejected' | 'suppressed') => {
    setBusyAction(true);
    try {
      await TelegramControlService.decideApproval(id, decision);
      dispatchToast(`پیش‌نویس #${id} به وضعیت ${decision} تغییر یافت.`, 'success');
      await loadAll();
    } catch (err: any) {
      dispatchToast(err.message || 'تصمیم‌گیری انجام نشد', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const handleDispatchLive = async (id: number) => {
    setBusyAction(true);
    try {
      const res = await TelegramControlService.dispatchDraft(id);
      dispatchToast(
        res.sent ? `با موفقیت ارسال شد (Message #${res.message_id})` : `ارسال متوقف شد: ${res.status}`,
        res.sent ? 'success' : 'warning',
      );
      await loadAll();
    } catch (err: any) {
      dispatchToast(err.message || 'ارسال زنده مسدود شد', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const handleCreateInvite = async () => {
    setBusyAction(true);
    try {
      const res = await TelegramControlService.createVipInvite(
        inviteForm.name,
        inviteForm.member_limit,
        inviteForm.expire_minutes,
        inviteForm.surface,
      );
      if (res.created && res.invite_link) {
        setLastInviteUrl(res.invite_link);
        dispatchToast('لینک دعوت VIP ساخته شد.', 'success');
      } else {
        dispatchToast(res.error || 'خطا در ساخت لینک دعوت', 'error');
      }
      await loadAll();
    } catch (err: any) {
      dispatchToast(err.message || 'ایجاد لینک دعوت مجاز نیست', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const handleCreateTestChannel = async () => {
    if (!newChannelTitle.trim()) {
      dispatchToast('عنوان کانال تست را وارد کنید.', 'error');
      return;
    }
    setBusyAction(true);
    try {
      const res = await TelegramControlService.createTestChannelWithTdlib(
        newChannelTitle.trim(),
        'IBO-TS Official Staging & Verification Channel',
        true,
      );
      dispatchToast(`کانال ${res.title} (${res.chat_id}) در تلگرام ساخته و ذخیره شد.`, 'success');
      await loadAll();
    } catch (err: any) {
      dispatchToast(err.message || 'ساخت کانال نیازمند اتصال سشن TDLib مالک است.', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const handleReadTdlibStats = async () => {
    setBusyAction(true);
    try {
      const res = await TelegramControlService.fetchTdlibChannelStats();
      setTdlibStats(res);
      dispatchToast('آمار واقعی کانال از تلگرام دریافت شد.', 'success');
    } catch (err: any) {
      dispatchToast(err.message || 'دریافت آمار TDLib نیازمند سشن مجاز مالک است.', 'error');
    } finally {
      setBusyAction(false);
    }
  };

  const isHalted = overview?.emergency_state.outbound_halted ?? true;

  return (
    <div className="space-y-6 text-xs pb-24">
      {/* 1. Kill Switch & Global Governance Header */}
      <div
        className={`rounded-3xl border p-6 shadow-sm space-y-4 ${
          isHalted ? 'border-rose-300 bg-rose-50/70' : 'border-emerald-300 bg-emerald-50/60'
        }`}
      >
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-sm font-black text-slate-900">
              {isHalted ? (
                <ShieldAlert className="h-5 w-5 text-rose-600" />
              ) : (
                <ShieldCheck className="h-5 w-5 text-emerald-600" />
              )}
              <span>
                {isEn
                  ? 'Telegram Automation Control Plane & Emergency Stop'
                  : 'کنترل‌پلین یکپارچه اتوماسیون تلگرام و کلید توقف اضطراری'}
              </span>
            </div>
            <p className="text-slate-600 font-medium">
              {overview?.emergency_state.reason || 'در حال بررسی وضعیت واقعی پایگاه‌داده...'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              value={haltReason}
              onChange={(e) => setHaltReason(e.target.value)}
              placeholder="دلیل تغییر وضعیت اضطراری..."
              className="px-3 py-2 rounded-xl border border-slate-300 bg-white font-medium min-w-[200px]"
            />
            {isHalted ? (
              <button
                disabled={busyAction}
                onClick={() => handleEmergencyToggle(false)}
                className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-black cursor-pointer disabled:opacity-50"
              >
                بازگشایی مجاز
              </button>
            ) : (
              <button
                disabled={busyAction}
                onClick={() => handleEmergencyToggle(true)}
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white font-black cursor-pointer disabled:opacity-50"
              >
                توقف اضطراری فوری (Kill Switch)
              </button>
            )}
            <button
              onClick={loadAll}
              disabled={loading}
              className="p-2 rounded-xl bg-white border border-slate-300 hover:bg-slate-50 cursor-pointer"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>
      </div>

      {/* 2. Owner 100% Telegram Account & Dual-Surface Control */}
      {accountCtrl && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 font-black text-sm text-slate-900">
                <Sliders className="h-5 w-5 text-brand-600" />
                <span>اختیارات ۱۰۰٪ اکانت تلگرام مالک (Bot API + TDLib)</span>
              </div>
              <span className="px-2.5 py-1 rounded-lg bg-brand-50 text-brand-700 font-bold">
                {accountCtrl.surface_mode}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="font-bold text-slate-600 block mb-1">حالت اتصال تلگرام</label>
                <select
                  value={accountCtrl.surface_mode}
                  onChange={(e) =>
                    setAccountCtrl({
                      ...accountCtrl,
                      surface_mode: e.target.value as 'bot_only' | 'dual_bot_and_tdlib',
                    })
                  }
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 font-bold"
                >
                  <option value="bot_only">فقط Bot API رسمی</option>
                  <option value="dual_bot_and_tdlib">ترکیبی کامل (Bot API + اکانت مالک TDLib)</option>
                </select>
              </div>
              <div>
                <label className="font-bold text-slate-600 block mb-1">سقف پست روزانه</label>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={accountCtrl.targets.max_posts_per_day}
                  onChange={(e) =>
                    setAccountCtrl({
                      ...accountCtrl,
                      targets: { ...accountCtrl.targets, max_posts_per_day: Number(e.target.value) || 6 },
                    })
                  }
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono font-bold"
                />
              </div>
              <div>
                <label className="font-bold text-slate-600 block mb-1">شناسه کانال تستی (Test Channel ID)</label>
                <input
                  type="text"
                  dir="ltr"
                  value={accountCtrl.targets.test_channel_id}
                  onChange={(e) =>
                    setAccountCtrl({
                      ...accountCtrl,
                      targets: { ...accountCtrl.targets, test_channel_id: e.target.value },
                    })
                  }
                  placeholder="-100..."
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono text-left"
                />
              </div>
              <div>
                <label className="font-bold text-slate-600 block mb-1">شناسه کانال اصلی (Prod Channel ID)</label>
                <input
                  type="text"
                  dir="ltr"
                  value={accountCtrl.targets.prod_channel_id}
                  onChange={(e) =>
                    setAccountCtrl({
                      ...accountCtrl,
                      targets: { ...accountCtrl.targets, prod_channel_id: e.target.value },
                    })
                  }
                  placeholder="-100..."
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono text-left"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
              {(
                [
                  ['allow_channel_broadcast', 'اجازه انتشار در کانال پس از تایید'],
                  ['allow_vip_invite_links', 'ساخت لینک دعوت اختصاصی VIP'],
                  ['allow_tdlib_channel_analytics', 'خواندن آمار بومی کانال (TDLib مالک)'],
                  ['allow_tdlib_market_channel_read', 'پایش کانال‌های مرجع مجاز (TDLib)'],
                  ['allow_pnl_trigger', 'فعال‌سازی دروازه PnL تاییدشده'],
                ] as const
              ).map(([key, label]) => (
                <label key={key} className="flex items-center gap-2 p-2.5 rounded-xl bg-slate-50 border border-slate-100 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={accountCtrl.permissions[key]}
                    onChange={(e) =>
                      setAccountCtrl({
                        ...accountCtrl,
                        permissions: { ...accountCtrl.permissions, [key]: e.target.checked },
                      })
                    }
                  />
                  <span className="font-bold text-slate-700">{label}</span>
                </label>
              ))}
            </div>

            <div className="flex items-center justify-between pt-2">
              <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
                <Lock className="h-3.5 w-3.5 text-amber-600" />
                <span>ارسال انبوه بدون Opt-in، اسکرپ اعضا و دورزدن ریت‌لیمیت دائماً مسدودند.</span>
              </div>
              <button
                disabled={busyAction}
                onClick={handleSaveOwnerPolicy}
                className="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-black cursor-pointer disabled:opacity-50"
              >
                ذخیره اختیارات مالک
              </button>
            </div>
          </div>

          {/* Live Environment & Session Readiness + VIP Invite Link Generator */}
          <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
            <div className="flex items-center gap-2 font-black text-sm text-slate-900">
              <Radio className="h-5 w-5 text-brand-600" />
              <span>وضعیت واقعی اتصال Bot API، سشن TDLib و Search Console</span>
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">توکن Bot API (Env)</div>
                <div className={`font-black mt-0.5 ${accountCtrl.readiness.bot_api.token_configured ? 'text-emerald-600' : 'text-rose-600'}`}>
                  {accountCtrl.readiness.bot_api.token_configured ? '✓ تنظیم‌شده' : 'تنظیم‌نشده (Fail-Closed)'}
                </div>
              </div>
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">سشن اکانت مالک (TDLib)</div>
                <div className={`font-black mt-0.5 ${accountCtrl.readiness.tdlib_owner_session.ready ? 'text-emerald-600' : 'text-amber-600'}`}>
                  {accountCtrl.readiness.tdlib_owner_session.ready ? '✓ متصل (لوکال رمزنگاری‌شده)' : 'در انتظار لاگین ترمینال مالک'}
                </div>
              </div>
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">کلیدهای واقعی GA4 (.ir/.com)</div>
                <div className="font-black mt-0.5 text-slate-800">
                  {analytics?.ga4_measurement_protocol.ir_secret_configured ? 'IR✓' : 'IR✗'} /{' '}
                  {analytics?.ga4_measurement_protocol.com_secret_configured ? 'COM✓' : 'COM✗'}
                </div>
              </div>
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">Google Search Console API</div>
                <div className={`font-black mt-0.5 ${analytics?.google_search_console.configured ? 'text-emerald-600' : 'text-amber-600'}`}>
                  {analytics?.google_search_console.configured ? '✓ آماده' : 'فاقد فایل Service Account'}
                </div>
              </div>
            </div>

            <div className="p-3 rounded-2xl bg-slate-900 text-slate-100 font-mono text-[11px] space-y-1">
              <div>دستور اتصال امن اکانت مالک (ورود کد/2FA فقط در ترمینال لوکال):</div>
              <div dir="ltr" className="text-emerald-300 select-all text-left">
                {accountCtrl.readiness.tdlib_owner_session.setup_command}
              </div>
            </div>

            <div className="border-t border-slate-100 pt-3 space-y-2">
              <div className="font-black text-slate-800">ساخت خودکار کانال تست در تلگرام (+ ارتقای ربات به ادمین)</div>
              <div className="flex flex-wrap gap-2">
                <input
                  type="text"
                  value={newChannelTitle}
                  onChange={(e) => setNewChannelTitle(e.target.value)}
                  className="flex-1 min-w-[160px] px-3 py-1.5 rounded-xl border border-slate-200 font-bold"
                  placeholder="نام کانال تست"
                />
                <button
                  disabled={busyAction}
                  onClick={handleCreateTestChannel}
                  className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-black cursor-pointer disabled:opacity-50"
                >
                  ساخت کانال تست (TDLib)
                </button>
                <button
                  disabled={busyAction}
                  onClick={handleReadTdlibStats}
                  className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-900 text-white font-black cursor-pointer disabled:opacity-50"
                >
                  خواندن آمار کانال
                </button>
              </div>
              {tdlibStats && (
                <div dir="ltr" className="text-[11px] font-mono bg-slate-50 border border-slate-200 rounded-xl p-2 text-left">
                  {tdlibStats.title || tdlibStats.channel_ref}: members={tdlibStats.participants_count ?? 'N/A'} | stats=
                  {tdlibStats.broadcast_stats_available ? JSON.stringify(tdlibStats.broadcast_stats) : 'unavailable'}
                </div>
              )}
            </div>

            <div className="border-t border-slate-100 pt-3 space-y-2">
              <div className="font-black text-slate-800">وضعیت زنده ربات و کانال اصلی (Bot API)</div>
              {liveBotInfo?.public_channel?.ok ? (
                <div className="p-3 rounded-2xl bg-emerald-50 border border-emerald-200 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                  <div className="font-bold text-emerald-900">
                    کانال: <span className="font-black">{liveBotInfo.public_channel.title || 'IBO-TS'}</span> · اعضا:{' '}
                    <span className="font-mono font-black">{liveBotInfo.public_channel.member_count ?? 0}</span>
                  </div>
                  <div dir="ltr" className="font-mono text-emerald-800">
                    @{liveBotInfo.public_channel.bot_username} ({liveBotInfo.public_channel.bot_status}) · post=
                    {liveBotInfo.public_channel.can_post_messages ? '✓' : '✗'} · invite=
                    {liveBotInfo.public_channel.can_invite_users ? '✓' : '✗'}
                  </div>
                </div>
              ) : (
                <div className="text-[11px] text-slate-500">وضعیت کانال اصلی پس از اتصال توکن Bot API قابل نمایش است.</div>
              )}
            </div>

            <div className="border-t border-slate-100 pt-3 space-y-2">
              <div className="font-black text-slate-800">ساخت لینک دعوت واقعی کانال (createChatInviteLink)</div>
              <div className="flex flex-wrap gap-2">
                <input
                  type="text"
                  value={inviteForm.name}
                  onChange={(e) => setInviteForm({ ...inviteForm, name: e.target.value })}
                  className="px-3 py-1.5 rounded-xl border border-slate-200 font-bold w-32"
                  placeholder="نام لینک"
                />
                <input
                  type="number"
                  min={1}
                  max={100}
                  value={inviteForm.member_limit}
                  onChange={(e) => setInviteForm({ ...inviteForm, member_limit: Number(e.target.value) || 1 })}
                  className="px-3 py-1.5 rounded-xl border border-slate-200 font-mono w-20"
                />
                <select
                  value={inviteForm.surface}
                  onChange={(e) => setInviteForm({ ...inviteForm, surface: e.target.value as 'test_channel' | 'public_channel' })}
                  className="px-3 py-1.5 rounded-xl border border-slate-200 font-bold"
                >
                  <option value="test_channel">کانال تست</option>
                  <option value="public_channel">کانال اصلی</option>
                </select>
                <button
                  disabled={busyAction}
                  onClick={handleCreateInvite}
                  className="px-3 py-1.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-black cursor-pointer disabled:opacity-50"
                >
                  تولید لینک دعوت
                </button>
              </div>
              {lastInviteUrl && <div className="font-mono text-emerald-700 break-all">{lastInviteUrl}</div>}
            </div>
          </div>
        </div>
      )}

      {/* 3. Unified Jobs Inventory */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 font-black text-sm text-slate-900 flex items-center gap-2">
          <FileText className="h-4 w-4 text-brand-600" />
          <span>فهرست یکپارچه اسکریپت‌ها، زمان‌بندها و شنونده‌های رویداد ({overview?.jobs.length || 0})</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-start">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
              <tr>
                <th className="py-3 px-4 text-start">Job Key</th>
                <th className="py-3 px-4 text-start">Agent</th>
                <th className="py-3 px-4 text-start">Trigger</th>
                <th className="py-3 px-4 text-start">Status</th>
                <th className="py-3 px-4 text-end">کنترل امن</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(overview?.jobs || []).map((job) => (
                <tr key={job.job_key}>
                  <td className="py-2.5 px-4 font-mono font-bold text-slate-800">{job.job_key}</td>
                  <td className="py-2.5 px-4 text-slate-600">{job.owner_agent}</td>
                  <td className="py-2.5 px-4 font-mono text-slate-500">
                    {job.trigger_type} ({job.schedule_or_event})
                  </td>
                  <td className="py-2.5 px-4 font-black">
                    <span
                      className={`px-2 py-0.5 rounded-lg ${
                        job.status === 'enabled'
                          ? 'bg-emerald-50 text-emerald-700'
                          : job.status === 'paused'
                          ? 'bg-amber-50 text-amber-700'
                          : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {job.status}
                    </span>
                  </td>
                  <td className="py-2.5 px-4 text-end space-x-1 space-x-reverse">
                    <button
                      onClick={() => handleJobStatus(job.job_key, 'enabled')}
                      className="px-2 py-1 rounded-lg bg-emerald-50 text-emerald-700 font-bold cursor-pointer"
                    >
                      Enable
                    </button>
                    <button
                      onClick={() => handleJobStatus(job.job_key, 'paused')}
                      className="px-2 py-1 rounded-lg bg-amber-50 text-amber-700 font-bold cursor-pointer"
                    >
                      Pause
                    </button>
                    <button
                      onClick={() => handleJobStatus(job.job_key, 'disabled')}
                      className="px-2 py-1 rounded-lg bg-slate-100 text-slate-700 font-bold cursor-pointer"
                    >
                      Disable
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 4. Event-Driven Editorial Composer + Approval Queue */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="font-black text-sm text-slate-900 flex items-center gap-2">
            <Globe className="h-4 w-4 text-brand-600" />
            <span>ثبت رویداد تاییدشده با بررسی SEO/AEO/GEO و تگ UTM</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <select
              value={eventForm.event_type}
              onChange={(e) => setEventForm({ ...eventForm, event_type: e.target.value })}
              className="px-3 py-2 rounded-xl border border-slate-200 font-bold"
            >
              <option value="platform_release">platform_release</option>
              <option value="market_news">market_news</option>
              <option value="educational_notice">educational_notice</option>
              <option value="campaign_milestone">campaign_milestone</option>
            </select>
            <input
              type="text"
              value={eventForm.event_id}
              onChange={(e) => setEventForm({ ...eventForm, event_id: e.target.value })}
              placeholder="شناسه یکتای رویداد (مثلاً rel_2026_11_26)"
              className="px-3 py-2 rounded-xl border border-slate-200 font-mono"
            />
            <select
              value={eventForm.language}
              onChange={(e) => setEventForm({ ...eventForm, language: e.target.value as 'fa' | 'en' })}
              className="px-3 py-2 rounded-xl border border-slate-200 font-bold"
            >
              <option value="fa">فارسی (اول)</option>
              <option value="en">English</option>
            </select>
            <select
              value={eventForm.target_surface}
              onChange={(e) =>
                setEventForm({ ...eventForm, target_surface: e.target.value as 'public_channel' | 'test_channel' })
              }
              className="px-3 py-2 rounded-xl border border-slate-200 font-bold"
            >
              <option value="public_channel">کانال اصلی IBO-TS</option>
              <option value="test_channel">کانال تستی</option>
            </select>
            <input
              type="text"
              value={eventForm.hashtags}
              onChange={(e) => setEventForm({ ...eventForm, hashtags: e.target.value })}
              placeholder="#IBO_TS #تحلیل_بازار"
              className="col-span-2 px-3 py-2 rounded-xl border border-slate-200"
            />
          </div>
          <input
            type="text"
            value={eventForm.headline}
            onChange={(e) => setEventForm({ ...eventForm, headline: e.target.value })}
            placeholder="تیتر دقیق و مستند رویداد..."
            className="w-full px-3 py-2 rounded-xl border border-slate-200 font-bold"
          />
          <textarea
            rows={3}
            value={eventForm.detail}
            onChange={(e) => setEventForm({ ...eventForm, detail: e.target.value })}
            placeholder="شرح واقعی و شفاف رویداد (بدون ادعای تضمینی یا اطلاعات شخصی)..."
            className="w-full px-3 py-2 rounded-xl border border-slate-200"
          />
          <button
            disabled={busyAction}
            onClick={handleQueueEvent}
            className="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-black cursor-pointer disabled:opacity-50"
          >
            ارزیابی کیفیت و افزودن به صف تایید
          </button>
        </div>

        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="font-black text-sm text-slate-900">صف تایید و انتشار واقعی ({approvals.length})</div>
          <div className="space-y-2 max-h-72 overflow-y-auto">
            {approvals.length === 0 && (
              <div className="text-slate-400 py-6 text-center">پیش‌نویسی در پایگاه‌داده ثبت نشده است.</div>
            )}
            {approvals.map((item) => (
              <div key={item.id} className="p-3 rounded-2xl border border-slate-200 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-black text-slate-800">{item.title}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-100 font-mono text-[11px]">{item.approval_status}</span>
                </div>
                <div className="text-[11px] text-slate-500 font-mono">
                  {item.event_type} · {item.source_ref} · {item.target_surface}
                </div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  <button
                    onClick={() => handleDraftDecision(item.id, 'approved')}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 font-bold cursor-pointer"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> تایید
                  </button>
                  <button
                    onClick={() => handleDraftDecision(item.id, 'rejected')}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 font-bold cursor-pointer"
                  >
                    <XCircle className="h-3.5 w-3.5" /> رد
                  </button>
                  {item.approval_status === 'approved' && (
                    <button
                      onClick={() => handleDispatchLive(item.id)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-600 text-white font-bold cursor-pointer"
                    >
                      <Send className="h-3.5 w-3.5" /> ارسال واقعی به کانال مجاز
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* 5. Real DB Conversion Ledger & Audit Trail */}
      {analytics && (
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center gap-2 font-black text-sm text-slate-900">
            <BarChart3 className="h-5 w-5 text-violet-600" />
            <span>دفتر تبدیل واقعی IBO-TS و محدودیت‌های رسمی اندازه‌گیری</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            {[
              ['کل کاربران', analytics.ibo_ts_internal_ledger.total_users],
              ['اشتراک‌های فعال', analytics.ibo_ts_internal_ledger.active_subscriptions],
              ['کاربران متصل تلگرام', analytics.ibo_ts_internal_ledger.telegram_linked_users],
              ['صف تایید در انتظار', analytics.ibo_ts_internal_ledger.pending_approval_drafts],
              ['کمپین‌های منتشرشده', analytics.ibo_ts_internal_ledger.published_campaigns],
            ].map(([label, val]) => (
              <div key={String(label)} className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">{label}</div>
                <div className="text-lg font-black text-slate-900 mt-0.5">{val}</div>
              </div>
            ))}
          </div>
          <ul dir="ltr" className="list-disc list-inside text-[11px] text-amber-800 bg-amber-50 p-3 rounded-2xl space-y-1 text-left">
            {analytics.measurement_caveats.map((c, idx) => (
              <li key={idx}>{c}</li>
            ))}
          </ul>
        </div>
      )}

      {/* 6. Secret-Redacted Audit Tail */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 font-black text-sm text-slate-900 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-amber-600" />
          <span>لاگ ممیزی سانسورشده کنترل‌پلین ({audit.length})</span>
        </div>
        <div className="overflow-x-auto max-h-64">
          <table className="w-full text-start text-[11px]">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
              <tr>
                <th className="py-2 px-4 text-start">Actor</th>
                <th className="py-2 px-4 text-start">Action</th>
                <th className="py-2 px-4 text-start">Resource</th>
                <th className="py-2 px-4 text-start">Decision</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {audit.map((ev) => (
                <tr key={ev.id}>
                  <td className="py-2 px-4 font-mono">{ev.actor}</td>
                  <td className="py-2 px-4 font-bold text-slate-800">{ev.action}</td>
                  <td className="py-2 px-4 font-mono text-slate-600">{ev.resource}</td>
                  <td className="py-2 px-4 font-black text-brand-700">{ev.decision}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

