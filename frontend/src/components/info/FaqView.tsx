import React, { useState } from 'react';
import { useI18n } from '../../i18n';
import { PricingService } from '../../services/pricing';
import { HelpCircle, ChevronDown, Headphones } from '../common/TailwindIcons';

interface FaqViewProps {
  onNavigateTab: (tab: string) => void;
  onBackToDashboard?: () => void;
}

interface FaqItem {
  question: string;
  answer: string;
}

export const FaqView: React.FC<FaqViewProps> = ({ onNavigateTab }) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';
  const isBazaarApk = PricingService.isMyketApp() && PricingService.getMarket() === 'bazaar';
  const isMyketApk = PricingService.isMyketApp() && PricingService.getMarket() === 'myket';
  const isDomesticStoreApk = isBazaarApk || isMyketApk;

  const faqsFa: FaqItem[] = [
    {
      question: 'چطور در IBO-TS ثبت‌نام کنم؟',
      answer: 'دو مسیر سریع: حساب گوگل و گیت‌هاب یا ثبت ایمیل با کد یکبار مصرف (OTP). ثبت‌نام رایگان است و همان لحظه داشبورد باز می‌شود؛ برای اجرای خودکار معاملات ربات به اشتراک فعال نیاز دارید.'
    },
    {
      question: 'اشتراک‌ها چه پلن‌هایی دارند و قیمت آن‌ها دقیق چقدر است؟',
      answer: 'پلن‌های 7 روزه، 30 روزه، 90 روزه، 180 روزه و 365 روزه. قیمت‌ها مستقیماً از سرور استعلام می‌شود و در صفحه تعرفه نمایش داده می‌شود.'
    },
    isBazaarApk
      ? {
          question: 'پرداخت و فعال‌سازی اشتراک در اپلیکیشن چگونه انجام می‌شود؟',
          answer: 'تمامی پرداخت‌ها به‌صورت مستقیم و امن از طریق درگاه پرداخت درون‌برنامه‌ای کافه‌بازار به تومان انجام می‌شود و اشتراک بلافاصله پس از تأیید کافه‌بازار فعال می‌گردد.'
        }
      : isMyketApk
        ? {
            question: 'پرداخت و فعال‌سازی اشتراک در اپلیکیشن چگونه انجام می‌شود؟',
            answer: 'تمامی پرداخت‌ها به‌صورت مستقیم و امن از طریق درگاه پرداخت درون‌برنامه‌ای مایکت به تومان انجام می‌شود و اشتراک بلافاصله پس از تأیید مایکت فعال می‌گردد.'
          }
        : {
            question: 'پرداخت کریپتو چطور تأیید می‌شود و چقدر طول می‌کشد؟',
            answer: 'آدرس‌های رسمی USDT در صفحه تعرفه در دسترس است؛ پس از واریز، فقط هش تراکنش (TxID) را ثبت کنید. پس از بررسی تعداد تاییدهای شبکه، اشتراک به‌طور خودکار فعال می‌شود.'
          },
    {
      question: 'چطور صرافی خود را به IBO-TS وصل کنم؟',
      answer: 'در بخش تنظیمات گزینه اتصال صرافی (Vault) را باز کنید؛ کلید API را از صرافی خود بسازید — فقط مجوز خواندن و معامله، بدون مجوز برداشت — و در خزانه‌دار رمزنگاری‌شده ثبت کنید.'
    },
    {
      question: 'آیا ربات بدون اجازه معامله می‌کند؟',
      answer: 'خیر؛ فعال‌سازی، انتخاب جفت‌ارزها و مدیریت ریسک تماماً در اختیار شماست. در هر لحظه می‌توانید ربات را متوقف یا صرافی را قطع کنید.'
    },
    isBazaarApk
      ? {
          question: 'اپلیکیشن اندروید را از کجا دانلود کنم؟',
          answer: 'نسخه رسمی اندروید از طریق کافه‌بازار منتشر شده است و نسخه تحت وب (PWA) نیز از صفحه «دانلود اپلیکیشن» در دسترس است.'
        }
      : isMyketApk
        ? {
            question: 'اپلیکیشن اندروید را از کجا دانلود کنم؟',
            answer: 'نسخه رسمی اندروید از طریق مایکت منتشر شده است و نسخه تحت وب (PWA) نیز از صفحه «دانلود اپلیکیشن» در دسترس است.'
          }
        : {
            question: 'اپلیکیشن اندروید را از کجا دانلود کنم؟',
            answer: 'از صفحه «دانلود اپلیکیشن»: فایل رسمی مستقیم APK، کافه بازار یا مایکت.'
          },
    {
      question: 'اگر اشتراکم تمام شود چه اتفاقی می‌افتد؟',
      answer: 'اجرای خودکار معاملات ربات متوقف می‌شود اما حساب، اطلاعات و سوابق شما حذف نمی‌شوند؛ به‌محض تمدید اشتراک، دسترسی فعال می‌گردد.'
    },
    {
      question: 'چرا در میز مانیتورینگ موقعیت بازی نمی‌بینم؟',
      answer: isDomesticStoreApk
        ? 'یا اشتراک فعال ندارید، یا در حال حاضر شرایط استراتژی تحلیلی ربات با فیلترهای ورود بازار همخوان نبوده است. سیستم داده‌های ساختگی نمایش نمی‌دهد و هیچ تضمینی برای سود یا معامله بدون ریسک وجود ندارد.'
        : 'یا اشتراک فعال ندارید، یا در حال حاضر شرایط استراتژی کم‌ریسک ربات با فیلترهای ورود بازار همخوان نبوده است. سیستم داده‌های ساختگی نمایش نمی‌دهد.'
    },
    {
      question: 'امنیت کلیدها چگونه تامین می‌شود؟',
      answer: 'کلیدهای صرافی با الگوریتم نظامی AES-256 در خزانه‌دار ایزوله سرور رمزنگاری شده و دسترسی برداشت وجه تحت هیچ شرایطی پذیرفته نمی‌شود.'
    },
    {
      question: 'پشتیبانی را از چه طریقی پیگیری کنم؟',
      answer: 'از طریق فرم ارسال تیکت در صفحه پشتیبانی و همچنین ربات تلگرام @IBOTradingSignalsBot.'
    }
  ];

  const faqsEn: FaqItem[] = [
    {
      question: 'How do I create an account on IBO-TS?',
      answer: 'Two instant options: One-click sign-in via Google and GitHub, or email verification with a one-time OTP code. Registration is free and grants immediate access to the analytical dashboard.'
    },
    {
      question: 'What subscription plans are available?',
      answer: 'We provide 7-day, 30-day, 90-day, 180-day, and 365-day access tiers. Pricing is synchronized in real time with the backend server on the Pricing page.'
    },
    isBazaarApk
      ? {
          question: 'How are subscription payments processed and activated?',
          answer: 'All payments are processed securely in Iranian Toman through Cafe Bazaar official in-app billing, and your subscription activates immediately upon Bazaar confirmation.'
        }
      : isMyketApk
        ? {
            question: 'How are subscription payments processed and activated?',
            answer: 'All payments are processed securely in Iranian Toman through Myket official in-app billing, and your subscription activates immediately upon Myket confirmation.'
          }
        : {
            question: 'How are USDT crypto payments verified?',
            answer: 'Official deposit addresses are listed on the Pricing checkout. After transferring USDT on TRC20 or BEP20, submit your TxID for instant automated on-chain verification.'
          },
    {
      question: 'How do I connect my exchange account?',
      answer: 'Navigate to Settings -> Exchange Vault. Generate API keys from your exchange console with trade-only permissions (withdrawals disabled) and save them to the encrypted Vault.'
    },
    {
      question: 'Does the bot execute trades without my permission?',
      answer: 'No. Execution is strictly bound by your chosen risk limits, trading pairs, and active toggles. You retain complete control to pause the bot or revoke API access at any moment.'
    },
    isBazaarApk
      ? {
          question: 'Where can I access the mobile application?',
          answer: 'The official Android edition is distributed via Cafe Bazaar, and you can also access our Progressive Web App (PWA) from the Download page.'
        }
      : isMyketApk
        ? {
            question: 'Where can I access the mobile application?',
            answer: 'The official Android edition is distributed via Myket, and you can also access our Progressive Web App (PWA) from the Download page.'
          }
        : {
            question: 'Where can I download the mobile application?',
            answer: 'Visit the Download page to get the verified Android APK, or install our Progressive Web App (PWA) directly to your home screen.'
          },
    {
      question: 'What happens when my subscription period expires?',
      answer: 'Automated order dispatch pauses, but your account history, key vault settings, and performance data remain intact for immediate continuation upon renewal.'
    },
    {
      question: 'Why are there no open positions right now?',
      answer: 'Either your subscription is inactive, or the algorithm has not identified an entry setup meeting our strict risk-reward criteria. We never synthesize mock positions.'
    },
    {
      question: 'How are my API keys secured?',
      answer: 'All credentials are encrypted with AES-256 within an isolated database vault. We never request and strictly refuse API keys enabled with withdrawal permissions.'
    },
    {
      question: 'How do I contact customer support?',
      answer: 'Open a support ticket on the Support page or message our official Telegram bot @IBOTradingSignalsBot for responsive assistance.'
    }
  ];

  const faqs = isEn ? faqsEn : faqsFa;
  const [openIndexes, setOpenIndexes] = useState<number[]>([0]);

  const toggleFaq = (index: number) => {
    setOpenIndexes((prev) =>
      prev.includes(index) ? prev.filter((i) => i !== index) : [...prev, index]
    );
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto py-2 font-sans">
      {/* Hero Badge & Title */}
      <div className="text-center space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-brand-200/80 bg-gradient-to-r from-brand-50 via-brand-50 to-purple-50 px-4 py-1 text-xs font-black text-brand-700 shadow-sm animate-gradient-flow">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-ping" />
          <span>{isEn ? 'Clear & Authoritative Answers — IBO-TS User Guide' : 'پاسخ‌های شفاف و رسمی — راهنمای جامع کاربران IBO-TS'}</span>
          <span className="h-2 w-2 rounded-full bg-brand-500" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
          {isEn ? 'Frequently Asked Questions' : 'پاسخ‌های قطعی به سوال‌های واقعی کاربران'}
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 font-medium max-w-2xl mx-auto">
          {isBazaarApk
            ? (isEn
                ? 'Key answers regarding account access, Cafe Bazaar billing, API security, and analytical software tools.'
                : 'مهم‌ترین سوال‌ها درباره حساب، پرداخت درون‌برنامه‌ای کافه‌بازار، امنیت و ابزارهای تحلیلی ربات؛ دقیق، واضح و شفاف.')
            : isMyketApk
              ? (isEn
                  ? 'Key answers regarding account access, Myket billing, API security, and analytical software tools.'
                  : 'مهم‌ترین سوال‌ها درباره حساب، پرداخت درون‌برنامه‌ای مایکت، امنیت و ابزارهای تحلیلی ربات؛ دقیق، واضح و شفاف.')
              : (isEn
                  ? 'Key answers regarding account access, crypto payments, API security, and automated bot execution.'
                  : 'مهم‌ترین سوال‌ها درباره حساب، پرداخت، امنیت و عملکرد خودکار ربات؛ دقیق، واضح و شفاف.')}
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
                className={`w-full flex items-center justify-between p-4 sm:p-5 font-black text-xs sm:text-sm text-slate-800 hover:text-brand-600 transition-colors ${
                  isEn ? 'text-left' : 'text-right'
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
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
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 via-brand-600 to-purple-600 animate-gradient-flow text-white px-5 py-2.5 text-xs font-black shadow-md hover:shadow-lg transition-all"
        >
          <Headphones className="h-4 w-4" />
          <span>{isEn ? 'Need More Help? Contact Support' : 'سوال دیگری دارید؟ صفحه پشتیبانی'}</span>
        </button>
      </div>
    </div>
  );
};
