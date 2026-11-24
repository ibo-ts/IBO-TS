import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import { AdminMasterService, CommunicationsResponse } from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  Check,
  Mail,
  MessageSquare,
  RefreshCw,
  Search,
  Send,
} from '../../components/common/TailwindIcons';

export const AdminSupportCommsSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [tab, setTab] = useState<'tickets' | 'email_logs' | 'dispatch'>('tickets');
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<CommunicationsResponse | null>(null);
  const [q, setQ] = useState('');
  const [ticketFilter, setTicketFilter] = useState('all');
  const [emailFilter, setEmailFilter] = useState('all');

  // Ticket Reply state
  const [replyTargetId, setReplyTargetId] = useState<number | null>(null);
  const [replyText, setReplyText] = useState('');
  const [replyBusy, setReplyBusy] = useState(false);

  // Direct Email Dispatcher state
  const [mailForm, setMailForm] = useState({
    to_email: '',
    domain: 'ibo-ts.ir' as 'ibo-ts.com' | 'ibo-ts.ir',
    subject: '',
    body: '',
  });
  const [mailSending, setMailSending] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getCommunications({
        q,
        ticket_status: ticketFilter,
        email_status: emailFilter,
      });
      setData(res);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load communications', 'error');
    } finally {
      setLoading(false);
    }
  }, [q, ticketFilter, emailFilter]);

  useEffect(() => {
    load();
  }, [ticketFilter, emailFilter]);

  const handleSendReply = async (ticketId: number) => {
    if (!replyText.trim()) return;
    setReplyBusy(true);
    try {
      const res = await AdminMasterService.replySupportTicket(ticketId, replyText.trim());
      dispatchToast(res.message, 'success');
      setReplyTargetId(null);
      setReplyText('');
      await load();
    } catch (err: any) {
      dispatchToast(err.message || 'Reply failed', 'error');
    } finally {
      setReplyBusy(false);
    }
  };

  const handlePatchTicket = async (ticketId: number, status: 'unread' | 'replied' | 'closed') => {
    try {
      const res = await AdminMasterService.patchTicketStatus(ticketId, status);
      dispatchToast(res.message, 'success');
      await load();
    } catch (err: any) {
      dispatchToast(err.message || 'Status update failed', 'error');
    }
  };

  const handleSendDirectEmail = async () => {
    if (!mailForm.to_email.trim() || !mailForm.subject.trim() || !mailForm.body.trim()) {
      dispatchToast('لطفاً ایمیل گیرنده، موضوع و متن پیام را کامل کنید.', 'error');
      return;
    }
    setMailSending(true);
    try {
      const res = await AdminMasterService.sendAdminEmail(mailForm);
      dispatchToast(res.message, 'success');
      setMailForm({ ...mailForm, subject: '', body: '' });
      await load();
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to dispatch email', 'error');
    } finally {
      setMailSending(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Sub-navigation Bar */}
      <div className="bg-white p-4 rounded-3xl border border-slate-200 shadow-sm flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setTab('tickets')}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-black cursor-pointer transition-all ${
              tab === 'tickets' ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <MessageSquare className="h-4 w-4" />
            <span>{isEn ? 'Support Tickets' : 'تیکت‌های پشتیبانی'} ({data?.tickets.length || 0})</span>
          </button>
          <button
            onClick={() => setTab('email_logs')}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-black cursor-pointer transition-all ${
              tab === 'email_logs' ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <Mail className="h-4 w-4" />
            <span>{isEn ? 'Email Logs & Quotas' : 'گزارش ارسال ایمیل‌ها و سهمیه'} ({data?.email_logs.length || 0})</span>
          </button>
          <button
            onClick={() => setTab('dispatch')}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-black cursor-pointer transition-all ${
              tab === 'dispatch' ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <Send className="h-4 w-4" />
            <span>{isEn ? 'Direct Email Composer' : 'ارسال ایمیل مستقیم / تست'}</span>
          </button>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            load();
          }}
          className="flex gap-2"
        >
          <div className="relative">
            <Search className="absolute right-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="جستجوی ایمیل / موضوع..."
              className="pr-9 pl-3 py-2 rounded-xl border border-slate-200 bg-slate-50 text-xs font-bold outline-none"
            />
          </div>
          <button
            type="button"
            onClick={load}
            className="p-2 rounded-xl border border-slate-200 hover:bg-slate-50 cursor-pointer"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </form>
      </div>

      {/* TAB 1: SUPPORT TICKETS */}
      {tab === 'tickets' && (
        <div className="space-y-4">
          <div className="flex gap-2 text-xs">
            {['all', 'unread', 'replied', 'closed'].map((st) => (
              <button
                key={st}
                onClick={() => setTicketFilter(st)}
                className={`px-3.5 py-1.5 rounded-xl font-black cursor-pointer ${
                  ticketFilter === st ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-600'
                }`}
              >
                {st === 'all' ? 'همه تیکت‌ها' : st === 'unread' ? 'خوانده‌نشده' : st === 'replied' ? 'پاسخ‌داده‌شده' : 'بسته‌شده'}
              </button>
            ))}
          </div>

          <div className="space-y-3">
            {(data?.tickets || []).length === 0 ? (
              <div className="bg-white rounded-3xl border border-slate-200 p-10 text-center text-xs text-slate-400 font-bold">
                تیکتی با این فیلتر وجود ندارد.
              </div>
            ) : (
              data!.tickets.map((t) => (
                <div key={t.id} className="bg-white rounded-3xl border border-slate-200 p-5 shadow-sm space-y-3 text-xs">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-black text-slate-900 text-sm">#{t.id} • {t.subject}</span>
                        <span className={`px-2 py-0.5 rounded-lg text-[10px] font-black ${
                          t.status === 'unread'
                            ? 'bg-rose-100 text-rose-700'
                            : t.status === 'replied'
                            ? 'bg-emerald-100 text-emerald-700'
                            : 'bg-slate-100 text-slate-600'
                        }`}>
                          {t.status}
                        </span>
                      </div>
                      <div className="font-mono text-[11px] text-slate-500 mt-0.5">
                        {t.sender_name || 'کاربر'} • {t.sender_email} •{' '}
                        {t.created_at ? new Date(t.created_at).toLocaleString('fa-IR') : ''}
                      </div>
                    </div>

                    <div className="flex gap-1.5">
                      <button
                        onClick={() => {
                          setReplyTargetId(replyTargetId === t.id ? null : t.id);
                          setReplyText(t.reply_text || '');
                        }}
                        className="px-3 py-1.5 rounded-xl bg-indigo-600 text-white font-black cursor-pointer"
                      >
                        پاسخ با ایمیل
                      </button>
                      {t.status !== 'closed' ? (
                        <button
                          onClick={() => handlePatchTicket(t.id, 'closed')}
                          className="px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold cursor-pointer"
                        >
                          بستن تیکت
                        </button>
                      ) : (
                        <button
                          onClick={() => handlePatchTicket(t.id, 'unread')}
                          className="px-3 py-1.5 rounded-xl bg-amber-50 text-amber-800 border border-amber-200 font-bold cursor-pointer"
                        >
                          بازگشایی
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="p-3.5 rounded-2xl bg-slate-50 border border-slate-100 text-slate-700 leading-relaxed whitespace-pre-wrap">
                    {t.message}
                  </div>

                  {t.reply_text && (
                    <div className="p-3.5 rounded-2xl bg-emerald-50/70 border border-emerald-200 text-emerald-900">
                      <div className="font-black text-[11px] mb-1">✓ پاسخ ارسالی قبلی:</div>
                      <div className="whitespace-pre-wrap">{t.reply_text}</div>
                    </div>
                  )}

                  {replyTargetId === t.id && (
                    <div className="p-4 rounded-2xl bg-indigo-50/50 border border-indigo-200 space-y-3">
                      <textarea
                        rows={4}
                        value={replyText}
                        onChange={(e) => setReplyText(e.target.value)}
                        placeholder={`نوشتن پاسخ رسمی برای ${t.sender_email}...`}
                        className="w-full p-3 rounded-xl border border-indigo-200 bg-white text-xs outline-none"
                      />
                      <div className="flex justify-end gap-2">
                        <button
                          onClick={() => setReplyTargetId(null)}
                          className="px-3 py-1.5 rounded-xl text-slate-600 font-bold cursor-pointer"
                        >
                          انصراف
                        </button>
                        <button
                          disabled={replyBusy || !replyText.trim()}
                          onClick={() => handleSendReply(t.id)}
                          className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 text-white font-black cursor-pointer disabled:opacity-50"
                        >
                          <Check className="h-3.5 w-3.5" />
                          <span>{replyBusy ? 'در حال ارسال...' : 'ثبت و ارسال ایمیل پاسخ'}</span>
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* TAB 2: OUTBOUND EMAIL LOGS */}
      {tab === 'email_logs' && (
        <div className="space-y-4">
          <div className="flex gap-2 text-xs">
            {['all', 'sent', 'failed'].map((st) => (
              <button
                key={st}
                onClick={() => setEmailFilter(st)}
                className={`px-3.5 py-1.5 rounded-xl font-black cursor-pointer ${
                  emailFilter === st ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-600'
                }`}
              >
                {st === 'all' ? 'همه ایمیل‌ها' : st === 'sent' ? 'ارسال موفق (Sent)' : 'ناموفق (Failed)'}
              </button>
            ))}
          </div>

          <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-start">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
                  <tr>
                    <th className="py-3 px-4 text-start">گیرنده / فرستنده</th>
                    <th className="py-3 px-4 text-start">نوع / موضوع</th>
                    <th className="py-3 px-4 text-start">کانال و وضعیت</th>
                    <th className="py-3 px-4 text-start">زمان</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(data?.email_logs || []).map((e) => (
                    <tr key={e.id} className="hover:bg-slate-50">
                      <td className="py-3 px-4">
                        <div className="font-mono font-bold text-slate-900">{e.recipient_email}</div>
                        <div className="font-mono text-[10px] text-slate-400">از: {e.sender_email}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded bg-slate-100 font-mono text-[10px] font-bold">
                          {e.email_type}
                        </span>
                        <div className="font-bold text-slate-700 mt-1">{e.subject}</div>
                        {e.error_detail && (
                          <div className="text-[11px] font-mono text-rose-600 mt-0.5">{e.error_detail}</div>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-black ${
                          e.status === 'sent' ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-700'
                        }`}>
                          {e.status}
                        </span>
                        <div className="text-[10px] font-mono text-slate-400 mt-1">{e.delivery_channel}</div>
                      </td>
                      <td className="py-3 px-4 text-[10px] font-mono text-slate-500">
                        {e.created_at ? new Date(e.created_at).toLocaleString('fa-IR') : ''}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: DIRECT DUAL-DOMAIN COMPOSER */}
      {tab === 'dispatch' && (
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4 max-w-2xl text-xs">
          <h3 className="text-base font-black text-slate-900">ارسال مستقیم ایمیل سیستمی (تست زنده Resend دو دامنه)</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="font-bold text-slate-600 block mb-1">گیرنده (To Email)</label>
              <input
                type="email"
                value={mailForm.to_email}
                onChange={(e) => setMailForm({ ...mailForm, to_email: e.target.value })}
                placeholder="user@gmail.com"
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-mono"
              />
            </div>
            <div>
              <label className="font-bold text-slate-600 block mb-1">دامنه و قالب ارسال</label>
              <select
                value={mailForm.domain}
                onChange={(e) => setMailForm({ ...mailForm, domain: e.target.value as 'ibo-ts.com' | 'ibo-ts.ir' })}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-bold"
              >
                <option value="ibo-ts.ir">🇮🇷 ibo-ts.ir (فارسی RTL از @ibo-ts.ir)</option>
                <option value="ibo-ts.com">🌐 ibo-ts.com (انگلیسی LTR از @ibo-ts.com)</option>
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="font-bold text-slate-600 block mb-1">موضوع ایمیل (Subject)</label>
              <input
                type="text"
                value={mailForm.subject}
                onChange={(e) => setMailForm({ ...mailForm, subject: e.target.value })}
                placeholder="IBO-TS Official Support Notice..."
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-bold"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="font-bold text-slate-600 block mb-1">متن پیام</label>
              <textarea
                rows={6}
                value={mailForm.body}
                onChange={(e) => setMailForm({ ...mailForm, body: e.target.value })}
                placeholder="متن ایمیل را وارد کنید..."
                className="w-full p-3 rounded-xl border border-slate-200"
              />
            </div>
          </div>

          <div className="flex justify-end">
            <button
              disabled={mailSending}
              onClick={handleSendDirectEmail}
              className="flex items-center gap-2 px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-black cursor-pointer disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              <span>{mailSending ? 'در حال ارسال زنده...' : 'ارسال آنی ایمیل'}</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
