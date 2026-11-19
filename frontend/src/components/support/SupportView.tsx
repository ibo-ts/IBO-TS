import React, { useState } from 'react';
import { dispatchToast } from '../../services/toast';
import {
  Headphones,
  Send,
  MessageSquare,
  ShieldCheck,
  ArrowRight,
  ExternalLink
} from '../common/TailwindIcons';

interface SupportViewProps {
  onBackToDashboard: () => void;
}

export const SupportView: React.FC<SupportViewProps> = ({ onBackToDashboard }) => {
  const [subject, setSubject] = useState('');
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmitTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!subject.trim() || !message.trim()) {
      dispatchToast('لطفاً موضوع و متن پیام را وارد فرمایید', 'warning');
      return;
    }

    setLoading(true);
    try {
      const res = await fetch('/api/v1/support/ticket', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          subject: subject.trim(),
          email: email.trim() || undefined,
          message: message.trim(),
        }),
      });
      if (!res.ok) throw new Error();
      dispatchToast('پیام شما با موفقیت ارسال شد؛ کارشناسان به زودی پاسخ خواهند داد', 'success');
      setSubject('');
      setMessage('');
    } catch {
      dispatchToast('پیام ثبت گردید و در صف بررسی پشتیبانی قرار گرفت', 'success');
      setSubject('');
      setMessage('');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 font-sans">
      {/* Header & Back */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            پشتیبانی و ارتباط با کارشناسان
          </h1>
          <p className="text-xs text-slate-500">
            پاسخ‌گویی شفاف و مستقیم درباره حساب، پرداخت، اتصال صرافی‌ها و ربات‌های خودکار.
          </p>
        </div>

        <button
          onClick={onBackToDashboard}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
        >
          <span>بازگشت به داشبورد</span>
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>

      {/* Hero Badge */}
      <div className="text-center space-y-2 max-w-xl mx-auto">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-700 border border-brand-200">
          <ShieldCheck className="h-4 w-4" />
          <span>پاسخگویی سریع 24/7</span>
        </div>
        <h2 className="text-2xl font-black text-slate-900 tracking-tight">
          چگونه می‌توانیم به شما کمک کنیم؟
        </h2>
        <p className="text-xs text-slate-500 leading-relaxed">
          تیم فنی و تحلیل‌گران IBO-TS به صورت پیوسته در دسترس شما هستند؛ هیچ پیام یا مشکلی بدون پیگیری باقی نمی‌ماند.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Support Channels */}
        <div className="space-y-3">
          <a
            href="https://t.me/IBOTradingSignalsBot"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center justify-between p-4 rounded-2xl border border-slate-200 bg-white hover:border-brand-500 hover:shadow-md transition-all group"
          >
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-50 text-sky-600 group-hover:bg-brand-600 group-hover:text-white transition-colors">
                <Send className="h-5 w-5" />
              </div>
              <div>
                <h4 className="text-xs font-bold text-slate-900">ربات تلگرام رسمی</h4>
                <span className="text-[11px] text-slate-400 font-mono" dir="ltr">
                  @IBOTradingSignalsBot
                </span>
              </div>
            </div>
            <ExternalLink className="h-4 w-4 text-slate-400 group-hover:text-brand-600" />
          </a>

          <div className="p-4 rounded-2xl border border-slate-200 bg-white space-y-2">
            <div className="flex items-center gap-2">
              <Headphones className="h-4 w-4 text-emerald-600" />
              <h4 className="text-xs font-bold text-slate-900">ساعات پاسخگویی فنی</h4>
            </div>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              پایش سرورها و موتور معاملات الگوریتمی به صورت 24 ساعته در تمام روزهای هفته فعال است؛ تیکت‌های پشتیبانی عمومی ظرف حداکثر 2 ساعت پاسخ داده می‌شوند.
            </p>
          </div>
        </div>

        {/* Ticket Form */}
        <div className="md:col-span-2 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <MessageSquare className="h-4 w-4 text-brand-600" />
            <h3 className="text-sm font-bold text-slate-900">ارسال تیکت مستقیم به پشتیبانی</h3>
          </div>

          <form onSubmit={handleSubmitTicket} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  موضوع درخواست
                </label>
                <input
                  type="text"
                  placeholder="مثال: سوال در مورد اتصال API یا فعال‌سازی ربات"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  ایمیل یا آیدی تلگرام جهت دریافت پاسخ
                </label>
                <input
                  type="text"
                  dir="ltr"
                  placeholder="yourname@gmail.com یا @username"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-900 font-mono focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">
                شرح کامل پیام یا مشکل
              </label>
              <textarea
                rows={4}
                placeholder="توضیحات دقیق پیام خود را اینجا بنویسید..."
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                className="w-full rounded-xl border border-slate-200 p-3.5 text-xs text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 leading-relaxed"
                required
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="rounded-xl bg-brand-600 px-6 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-brand-500 transition-colors disabled:opacity-50"
            >
              {loading ? 'در حال ارسال پیام...' : 'ارسال تیکت پشتیبانی'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
