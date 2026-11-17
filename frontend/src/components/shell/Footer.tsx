import React from 'react';
import { ShieldAlert, ExternalLink, Globe } from 'lucide-react';

interface FooterProps {
  onNavigateTab: (tab: string) => void;
}

export const Footer: React.FC<FooterProps> = ({ onNavigateTab }) => {
  return (
    <footer className="w-full border-t border-slate-200 bg-slate-50 text-slate-600 text-xs mt-12 pb-24 sm:pb-8">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 py-10 space-y-8">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-8">
          {/* Col 1: Platform Quick Links */}
          <div className="space-y-3">
            <h3 className="font-bold text-slate-900 text-sm">بخش‌های پلتفرم</h3>
            <ul className="space-y-2">
              <li>
                <button
                  onClick={() => onNavigateTab('features')}
                  className="hover:text-brand-600 transition-colors"
                >
                  امکانات سامانه
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigateTab('performance')}
                  className="hover:text-brand-600 transition-colors"
                >
                  کارنامه عملکرد
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigateTab('pricing')}
                  className="hover:text-brand-600 transition-colors"
                >
                  پلن‌های اشتراک
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigateTab('download')}
                  className="hover:text-brand-600 transition-colors"
                >
                  دانلود اپلیکیشن اندروید
                </button>
              </li>
            </ul>
          </div>

          {/* Col 2: Legal & Support */}
          <div className="space-y-3">
            <h3 className="font-bold text-slate-900 text-sm">قوانین و امنیت</h3>
            <ul className="space-y-2">
              <li>
                <button
                  onClick={() => onNavigateTab('privacy')}
                  className="hover:text-brand-600 transition-colors text-right"
                >
                  حریم خصوصی داده‌ها
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigateTab('terms')}
                  className="hover:text-brand-600 transition-colors text-right"
                >
                  شرایط استفاده و قوانین
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigateTab('about')}
                  className="hover:text-brand-600 transition-colors text-right"
                >
                  درباره ما
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigateTab('faq')}
                  className="hover:text-brand-600 transition-colors text-right"
                >
                  سوالات متداول (FAQ)
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigateTab('ai')}
                  className="hover:text-brand-600 transition-colors text-right"
                >
                  راهنمای هوش مصنوعی (AI)
                </button>
              </li>
              <li>
                <button
                  onClick={() => onNavigateTab('support')}
                  className="hover:text-brand-600 transition-colors text-right"
                >
                  ارتباط با پشتیبانی
                </button>
              </li>
            </ul>
          </div>

          {/* Col 3 & 4: Risk Disclaimer Card (Span 2) */}
          <div className="sm:col-span-2 rounded-2xl border border-amber-200 bg-amber-50/60 p-4 space-y-2">
            <div className="flex items-center gap-2 text-amber-800 font-bold text-xs">
              <ShieldAlert className="h-4 w-4" />
              <span>بیانیه ریسک و مسئولیت سرمایه‌گذاری</span>
            </div>
            <p className="text-slate-600 leading-relaxed text-[11px]">
              معاملات در بازارهای مالی و دارایی‌های دیجیتال دارای ریسک ذاتی نوسانات قیمتی است. هیچ عملکرد گذشته‌ای تضمین‌کننده قطعی آینده نیست. کاربران باید مدیریت سرمایه مسئولانه را در اولویت قرار دهند.
            </p>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="border-t border-slate-200 pt-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 text-[11px] text-slate-500">
          <div>
            © 2026 IBO-TS Financial Technologies. کلیه حقوق محفوظ است.
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <a
              href="https://t.me/IBOTradingSignalsBot"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-3 py-1 font-bold text-sky-700 hover:bg-sky-100 transition-colors"
            >
              <span>ربات پشتیبانی تلگرام</span>
              <ExternalLink className="h-3 w-3" />
            </a>

            <span className="text-slate-300">|</span>

            <div className="flex items-center gap-2">
              <Globe className="h-3.5 w-3.5 text-slate-400" />
              <a href="https://ibo-ts.ir" target="_blank" rel="noopener" className="hover:text-slate-900 font-mono">
                ibo-ts.ir (نسخه ایران)
              </a>
              <span className="text-slate-300">|</span>
              <a href="https://ibo-ts.com" target="_blank" rel="noopener" className="hover:text-slate-900 font-mono">
                ibo-ts.com (نسخه بین‌الملل)
              </a>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
};
