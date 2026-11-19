import React, { useState } from 'react';
import { HelpCircle, ChevronDown, Headphones } from '../common/TailwindIcons';

interface FaqViewProps {
  onNavigateTab: (tab: string) => void;
}

interface FaqItem {
  question: string;
  answer: string;
}

export const FaqView: React.FC<FaqViewProps> = ({ onNavigateTab }) => {
  const faqs: FaqItem[] = [
    {
      question: 'چطور در IBO-TS ثبت‌نام کنم؟',
      answer: 'دو مسیر سریع: حساب گوگل (در دامنه .com) یا ثبت ایمیل با کد یکبار مصرف (OTP). ثبت‌نام رایگان است و همان لحظه داشبورد آزاد می‌شود؛ برای اجرای خودکار معاملات ربات به اشتراک فعال نیاز دارید.'
    },
    {
      question: 'اشتراک‌ها چه پلن‌هایی دارند و قیمت آن‌ها دقیق چقدر است؟',
      answer: 'پلن‌های 1 هفته، 1 ماه، 3 ماه، 6 ماه و 1 سال. قیمت‌ها دقیقاً از سرور (رویداد واحد) خوانده می‌شود و در صفحه تعرفه نمایش داده می‌شود؛ اعداد نمایشی و کش‌شده وجود ندارد.'
    },
    {
      question: 'پرداخت کریپتو چطور تأیید می‌شود و چقدر طول می‌کشد؟',
      answer: 'آدرس‌های رسمی USDT در صفحه تعرفه؛ بعد از واریز، فقط tx_hash را در صفحه اشتراک ثبت کنید. تعداد تأییدهای شبکه بررسی می‌شود و در صورت درستی، اشتراک به‌طور خودکار فعال می‌شود. اگر تراکنش شناسایی نشد، سفارش در حالت «در انتظار» می‌ماند و پشتیبانی آن را پیگیری می‌کند.'
    },
    {
      question: 'چطور صرافی خود را به IBO-TS وصل کنم؟',
      answer: 'در اپ/داشبورد گزینه «Connect Exchange» را باز کنید؛ کلید API را از صرافی خود بسازید — فقط مجوز خواندن و معامله، بدون مجوز برداشت — و در Vault ثبت کنید. حداقل بستگی به صرافی دارد و کلیدها رمزنگاری‌شده ذخیره می‌شوند.'
    },
    {
      question: 'آیا ربات بدون اجازه معامله می‌کند؟',
      answer: 'نه؛ فعال‌سازی و مدیریت ریسک در اختیار شماست و هر تغییر مهم، دو-مرحله‌ای تأیید می‌شود. در هر لحظه می‌توانید ربات را متوقف، محدوده ریسک را تغییر داده یا صرافی را قطع کنید.'
    },
    {
      question: 'اپلیکیشن اندروید از کجا بگیرم؟',
      answer: 'از صفحه «دانلود اپلیکیشن» همین لیست: کافه بازار، مایکت یا فایل رسمی مستقیم. فقط همین منابع رسمی معتبرند.'
    },
    {
      question: 'اگر اشتراکم تمام شود چه اتفاقی می‌افتد؟',
      answer: 'اجرای خودکار معاملات ربات متوقف می‌شود اما حساب، اطلاعات و کارنامه‌ها حذف نمی‌شوند؛ به‌محض تمدید، از همان‌جا ادامه می‌دهید.'
    },
    {
      question: 'چرا در میز مانیتورینگ پوزیشن بازی نمی‌بینم؟',
      answer: 'دو دلیل کاملاً صادقانه: اشتراک فعال ندارید، یا در حال حاضر استراتژی انحصاری ربات پوزیشن باز جدیدی با شروط مدیریت ریسک شناسایی نکرده است. به‌جای باز کردن موقعیت‌های پرریسک یا داده نمایشی، وضعیت واقعی بازار را نشانتان می‌دهیم — این اصل ما است.'
    },
    {
      question: 'حریم خصوصی و داده‌ها چطور؟',
      answer: 'داده حساب، اتصالات صرافی و سوابق، فقط برای ارائه سرویس و مقابله با سوءاستفاده استفاده می‌شوند؛ رمزنگاری‌شده ذخیره می‌شوند و به شخص ثالث فروخته نمی‌شوند. جزئیات در صفحه حریم خصوصی.'
    },
    {
      question: 'به چه کسی و چطور پشتیبانی را اینجا پیگیری کنم؟',
      answer: 'از ربات تلگرام @IBOTradingBot یا بخش تیکت پشتیبانی مسیر پیگیری داشته‌اید؛ حتی پس از خرید اشتراک، روش پشتیبانی فعال است. جزئیات در صفحه پشتیبانی.'
    }
  ];

  const [openIndexes, setOpenIndexes] = useState<number[]>([0]);

  const toggleFaq = (index: number) => {
    setOpenIndexes((prev) =>
      prev.includes(index) ? prev.filter((i) => i !== index) : [...prev, index]
    );
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto py-2">
      {/* Hero Badge & Title */}
      <div className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-sky-200/80 bg-gradient-to-r from-sky-50 via-indigo-50 to-purple-50 px-4 py-1 text-xs font-black text-brand-700 shadow-sm animate-gradient-flow">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
          <span>پاسخ‌های شفاف و رسمی — راهنمای جامع کاربران IBO-TS</span>
          <span className="h-2 w-2 rounded-full bg-indigo-500" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          پاسخ‌های <span className="animated-gradient-text">قطعی</span> به سوال‌های واقعی کاربران
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 font-medium max-w-2xl mx-auto">
          قبل از تماس با پشتیبانی، این بخش را بررسی کنید — مهم‌ترین سوال‌ها درباره حساب، پرداخت، امنیت و عملکرد خودکار ربات؛ دقیق، واضح و بدون عبارات مبهم بازاریابی.
        </p>
      </div>

      {/* Accordion List */}
      <div className="space-y-3">
        {faqs.map((faq, idx) => {
          const isOpen = openIndexes.includes(idx);
          return (
            <div
              key={idx}
              className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-sm transition-all"
            >
              <button
                onClick={() => toggleFaq(idx)}
                className="w-full flex items-center justify-between p-4 sm:p-5 text-right font-black text-xs sm:text-sm text-slate-800 hover:text-brand-600 transition-colors"
              >
                <div className="flex items-center gap-2.5">
                  <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-sky-50 text-brand-600">
                    <HelpCircle className="h-4 w-4" />
                  </div>
                  <span>{faq.question}</span>
                </div>
                <ChevronDown
                  className={`h-4 w-4 text-slate-400 transition-transform duration-200 flex-shrink-0 ${
                    isOpen ? 'rotate-180 text-brand-600' : ''
                  }`}
                />
              </button>
              {isOpen && (
                <div className="px-5 pb-5 pt-1 text-xs sm:text-sm text-slate-600 leading-relaxed border-t border-slate-100 bg-slate-50/50">
                  {faq.answer}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Support CTA */}
      <div className="text-center pt-4">
        <button
          onClick={() => onNavigateTab('support')}
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow text-white px-5 py-2.5 text-xs font-black shadow-md hover:shadow-lg transition-all"
        >
          <Headphones className="h-4 w-4" />
          <span>سوال دیگری دارید؟ صفحه پشتیبانی</span>
        </button>
      </div>
    </div>
  );
};
