import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import { AdminMasterService, NotificationsHubResponse } from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  Bell,
  RefreshCw,
  Send,
} from '../../components/common/TailwindIcons';

export const AdminNotificationsSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<NotificationsHubResponse | null>(null);
  const [tgForm, setTgForm] = useState({
    target: 'admin' as 'admin' | 'channel' | 'chat_id',
    chat_id: '',
    text: '',
  });
  const [sending, setSending] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getNotificationsHub();
      setData(res);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to load notifications hub', 'error');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleSendTelegram = async () => {
    if (!tgForm.text.trim()) {
      dispatchToast('متن پیام تلگرام را وارد کنید.', 'error');
      return;
    }
    setSending(true);
    try {
      const res = await AdminMasterService.sendTelegramMessage(tgForm);
      dispatchToast(res.message, 'success');
      setTgForm({ ...tgForm, text: '' });
    } catch (err: any) {
      dispatchToast(err.message || 'Telegram send failed', 'error');
    } finally {
      setSending(false);
    }
  };

  const handleUnlinkTelegram = async (userId: string, linkId: number) => {
    try {
      const res = await AdminMasterService.executeUserAction(userId, {
        action: 'unlink_telegram',
        target_id: linkId,
      });
      dispatchToast(res.message, 'success');
      await load();
    } catch (err: any) {
      dispatchToast(err.message || 'Unlink failed', 'error');
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Status Strip */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3 text-xs">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-black text-sm text-slate-900">
              <Send className="h-5 w-5 text-brand-600" />
              <span>زیرساخت ربات و کانال تلگرام</span>
            </div>
            <button onClick={load} className="p-2 rounded-xl border border-slate-200 hover:bg-slate-50 cursor-pointer">
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
          {data && (
            <div className="grid grid-cols-2 gap-3 pt-2">
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">ربات رسمی</div>
                <div className="font-mono font-black text-slate-900 mt-0.5">@{data.telegram.bot_username || '—'}</div>
              </div>
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">کاربران متصل</div>
                <div className="text-lg font-black text-brand-600 mt-0.5">{data.telegram.linked_count}</div>
              </div>
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">ورود با تلگرام</div>
                <div className="text-lg font-black text-slate-900 mt-0.5">{data.telegram.authenticated_sessions}</div>
              </div>
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">وضعیت ماژول</div>
                <div className={`font-black mt-0.5 ${data.telegram.enabled ? 'text-emerald-600' : 'text-amber-600'}`}>
                  {data.telegram.enabled ? '✓ Active' : 'Disabled'}
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-3 text-xs">
          <div className="flex items-center gap-2 font-black text-sm text-slate-900">
            <Bell className="h-5 w-5 text-purple-600" />
            <span>سرویس Web Push و نوتیفیکیشن PWA</span>
          </div>
          {data && (
            <div className="grid grid-cols-2 gap-3 pt-2">
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">کلیدهای رمزنگاری VAPID</div>
                <div className={`font-black mt-0.5 ${data.web_push.vapid_configured ? 'text-emerald-600' : 'text-rose-600'}`}>
                  {data.web_push.vapid_configured ? '✓ Configured' : 'Missing Keys'}
                </div>
              </div>
              <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100">
                <div className="text-slate-500 font-bold">دستگاه‌های مشترک پوش</div>
                <div className="text-lg font-black text-purple-600 mt-0.5">{data.web_push.subscribers_count}</div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Live Telegram Message Dispatcher */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4 text-xs">
        <h3 className="text-sm font-black text-slate-900">
          {isEn ? 'Live Telegram Broadcast & Test Messenger' : 'ارسال مستقیم پیام تلگرام از طریق ربات رسمی'}
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="font-bold text-slate-600 block mb-1">مقصد ارسال</label>
            <select
              value={tgForm.target}
              onChange={(e) => setTgForm({ ...tgForm, target: e.target.value as 'admin' | 'channel' | 'chat_id' })}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-bold"
            >
              <option value="admin">چت مدیر سیستم (Admin Chat ID)</option>
              <option value="channel">کانال رسمی سیگنال‌ها (Channel)</option>
              <option value="chat_id">آیدی عددی دلخواه (Custom Chat ID)</option>
            </select>
          </div>
          {tgForm.target === 'chat_id' && (
            <div>
              <label className="font-bold text-slate-600 block mb-1">Chat ID مقصد</label>
              <input
                type="text"
                value={tgForm.chat_id}
                onChange={(e) => setTgForm({ ...tgForm, chat_id: e.target.value })}
                placeholder="123456789"
                className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-mono"
              />
            </div>
          )}
          <div className={tgForm.target === 'chat_id' ? 'sm:col-span-3' : 'sm:col-span-2'}>
            <label className="font-bold text-slate-600 block mb-1">متن پیام (پشتیبانی از تگ‌های HTML)</label>
            <div className="flex gap-2">
              <input
                type="text"
                value={tgForm.text}
                onChange={(e) => setTgForm({ ...tgForm, text: e.target.value })}
                placeholder="<b>اطلاعیه سیستم:</b> سرویس پایدار است..."
                className="flex-1 px-3 py-2.5 rounded-xl border border-slate-200"
              />
              <button
                disabled={sending}
                onClick={handleSendTelegram}
                className="px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-black cursor-pointer disabled:opacity-50"
              >
                {sending ? '...' : 'ارسال آنی'}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Linked Telegram Accounts Table */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-5 border-b border-slate-100 font-black text-sm text-slate-900">
          فهرست کاربران متصل به ربات تلگرام ({data?.telegram.links.length || 0})
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-start">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
              <tr>
                <th className="py-3 px-4 text-start">ایمیل کاربر</th>
                <th className="py-3 px-4 text-start">اکانت تلگرام</th>
                <th className="py-3 px-4 text-start">Chat ID</th>
                <th className="py-3 px-4 text-end">عملیات</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data?.telegram.links || []).map((tl) => (
                <tr key={tl.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-mono font-bold text-slate-800">{tl.user_email}</td>
                  <td className="py-3 px-4">
                    <span className="font-bold text-brand-700">@{tl.tg_username || '—'}</span>{' '}
                    <span className="text-slate-500">({tl.tg_first_name || '—'})</span>
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-600">{tl.chat_id}</td>
                  <td className="py-3 px-4 text-end">
                    <button
                      onClick={() => handleUnlinkTelegram(tl.user_id, tl.id)}
                      className="px-3 py-1 rounded-lg bg-rose-50 text-rose-700 border border-rose-200 font-bold cursor-pointer"
                    >
                      قطع اتصال
                    </button>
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
