import React, { useState } from 'react';
import { useI18n } from '../../i18n';
import { dispatchToast } from '../../services/toast';
import {
  MessageSquare,
  Send,
  Headphones,
  ShieldCheck,
  ArrowRight,
  ExternalLink
} from '../common/TailwindIcons';

interface SupportViewProps {
  onBackToDashboard: () => void;
}

export const SupportView: React.FC<SupportViewProps> = ({ onBackToDashboard }) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [subject, setSubject] = useState('');
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmitTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!subject.trim() || !message.trim()) {
      dispatchToast(isEn ? 'Please fill in subject and message.' : 'لطفاً موضوع و متن پیام را وارد فرمایید.', 'warning');
      return;
    }

    setLoading(true);
    try {
      const res = await fetch('/api/v1/support/ticket', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          subject: subject.trim(),
          contact_info: email.trim(),
          message: message.trim(),
        }),
      });

      if (res.ok) {
        dispatchToast(isEn ? 'Support ticket submitted successfully.' : 'پیام شما با موفقیت ثبت شد و تیم پشتیبانی به زودی بررسی خواهد کرد.', 'success');
        setSubject('');
        setEmail('');
        setMessage('');
      } else {
        dispatchToast(isEn ? 'Failed to submit ticket. Please try again.' : 'ثبت تیکت با خطا مواجه شد. لطفاً دوباره تلاش کنید.', 'error');
      }
    } catch {
      dispatchToast(isEn ? 'Network connection error' : 'خطای ارتباط با سرور', 'error');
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
            {isEn ? 'Direct Support Center' : 'مرکز پشتیبانی مستقیم IBO-TS'}
          </h1>
          <p className="text-xs text-slate-500">
            {isEn
              ? 'Transparent assistance for accounts, crypto billing, exchange API connections, and automated trading bots.'
              : 'پاسخ‌گویی شفاف و مستقیم درباره حساب، پرداخت، اتصال صرافی‌ها و ربات‌های خودکار.'}
          </p>
        </div>

        {/* Canary Yellow Back Button with Bold Black Font */}
        <button
          onClick={onBackToDashboard}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-4 py-2 text-xs font-black shadow-md border border-yellow-500/30 transition-all hover:scale-[1.02] active:scale-[0.98]"
        >
          <span>{isEn ? 'Back to Dashboard' : 'بازگشت به داشبورد'}</span>
          <ArrowRight className={`h-4 w-4 ${isEn ? '' : 'rotate-180'}`} />
        </button>
      </div>

      {/* Hero Badge */}
      <div className="text-center space-y-2 max-w-xl mx-auto">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-700 border border-brand-200">
          <ShieldCheck className="h-4 w-4" />
          <span>{isEn ? '24/7 Technical Response' : 'پاسخگویی سریع 24/7'}</span>
        </div>
        <h2 className="text-2xl font-black text-slate-900 tracking-tight">
          {isEn ? 'How Can We Assist You?' : 'چگونه می‌توانیم به شما کمک کنیم؟'}
        </h2>
        <p className="text-xs text-slate-500 leading-relaxed">
          {isEn
            ? 'The IBO-TS engineering and quantitative teams monitor services 24/7. No inquiry goes unanswered.'
            : 'تیم فنی و تحلیل‌گران IBO-TS به صورت پیوسته در دسترس شما هستند؛ هیچ پیام یا مشکلی بدون پیگیری باقی نمی‌ماند.'}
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
                <h4 className="text-xs font-bold text-slate-900">{isEn ? 'Official Telegram Bot' : 'ربات تلگرام رسمی'}</h4>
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
              <h4 className="text-xs font-bold text-slate-900">{isEn ? 'Technical Support Hours' : 'ساعات پاسخگویی فنی'}</h4>
            </div>
            <p className="text-[11px] text-slate-500 leading-relaxed">
              {isEn
                ? 'Server infrastructure and trade dispatch are monitored 24/7 every day. General tickets are answered within 2 hours.'
                : 'پایش سرورها و موتور معاملات الگوریتمی به صورت 24 ساعته در تمام روزهای هفته فعال است؛ تیکت‌های پشتیبانی عمومی ظرف حداکثر 2 ساعت پاسخ داده می‌شوند.'}
            </p>
          </div>
        </div>

        {/* Ticket Form */}
        <div className="md:col-span-2 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <MessageSquare className="h-4 w-4 text-brand-600" />
            <h3 className="text-sm font-bold text-slate-900">{isEn ? 'Open a Direct Support Ticket' : 'ارسال تیکت مستقیم به پشتیبانی'}</h3>
          </div>

          <form onSubmit={handleSubmitTicket} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  {isEn ? 'Subject' : 'موضوع درخواست'}
                </label>
                <input
                  type="text"
                  placeholder={isEn ? 'e.g., API key connection or bot activation' : 'مثال: سوال در مورد اتصال API یا فعال‌سازی ربات'}
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  {isEn ? 'Contact Email or Telegram Handle' : 'ایمیل یا آیدی تلگرام جهت دریافت پاسخ'}
                </label>
                <input
                  type="text"
                  dir="ltr"
                  placeholder="yourname@gmail.com / @username"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs text-slate-900 font-mono focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">
                {isEn ? 'Message Details' : 'شرح کامل پیام یا مشکل'}
              </label>
              <textarea
                rows={4}
                placeholder={isEn ? 'Describe your issue or inquiry in detail...' : 'توضیحات دقیق پیام خود را اینجا بنویسید...'}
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
              {loading ? (isEn ? 'Sending...' : 'در حال ارسال پیام...') : (isEn ? 'Submit Ticket' : 'ارسال تیکت پشتیبانی')}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
