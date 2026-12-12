import React, { useState, useEffect } from 'react';
import { useI18n } from '../../i18n';
import { PricingService, SubscriptionPlan, UserOrder, DepositWallets } from '../../services/pricing';
import { PurchaseModal } from './PurchaseModal';
import {
  Check,
  ShieldCheck,
  CreditCard,
  History
} from '../common/TailwindIcons';

interface PricingViewProps {
  onBackToDashboard: () => void;
}

const PLAN_TITLES_EN: Record<string, string> = {
  '1w': 'Weekly Starter Plan',
  '1m': 'Monthly VIP Plan',
  '3m': 'Quarterly Pro Plan',
  '6m': 'Semi-Annual Premium Plan',
  '1y': 'Annual VIP Exclusive Plan',
};

const PLAN_TITLES_FA: Record<string, string> = {
  '1w': 'اشتراک هفتگی پایه (افتتاحیه)',
  '1m': 'اشتراک 1 ماهه طلایی VIP (افتتاحیه)',
  '3m': 'اشتراک 3 ماهه کوانتوم (افتتاحیه)',
  '6m': 'اشتراک 6 ماهه الماس دایموند (افتتاحیه)',
  '1y': 'اشتراک سالانه VIP اختصاصی (افتتاحیه)',
};

const PLAN_DISCOUNTS_EN: Record<string, string> = {
  '1w': 'Launch Trial',
  '1m': 'Most Popular',
  '3m': '15% Off',
  '6m': '25% Off',
  '1y': '40% Off',
};

const PLAN_DISCOUNTS_FA: Record<string, string> = {
  '1w': 'هفتگی — 7 روزه',
  '1m': 'محبوب‌ترین پلن',
  '3m': '15% تخفیف ویژه',
  '6m': '25% تخفیف فصلی',
  '1y': '40% تخفیف طلایی',
};

const PLAN_DURATIONS_FA: Record<string, string> = {
  '1w': 'مدت 7 روز اعتبار کامل',
  '1m': 'مدت 30 روز اعتبار کامل',
  '3m': 'مدت 90 روز اعتبار کامل',
  '6m': 'مدت 180 روز اعتبار کامل',
  '1y': 'مدت 365 روز اعتبار کامل',
};

export const PricingView: React.FC<PricingViewProps> = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';
  const isApk = PricingService.isMyketApp();
  const market = PricingService.getMarket();
  const isBazaar = market === 'bazaar';
  const isCompanion = PricingService.isCompanionOnlyStore();

  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [wallets, setWallets] = useState<DepositWallets>({});
  const [orders, setOrders] = useState<UserOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPlan, setSelectedPlan] = useState<SubscriptionPlan | null>(null);
  const [isPurchaseModalOpen, setIsPurchaseModalOpen] = useState(false);
  const [bazaarLivePrices, setBazaarLivePrices] = useState<Record<string, string>>({});
  const [myketLivePrices, setMyketLivePrices] = useState<Record<string, string>>({});

  const isBazaarApk = isApk && isBazaar;
  const isMyketApk = isApk && market === 'myket';

  const loadData = () => {
    Promise.all([PricingService.getPlansWithWallets(), PricingService.getOrders()]).then(
      ([pData, o]) => {
        setPlans(pData.plans);
        setWallets(pData.wallets);
        setOrders(o);
        setLoading(false);
      }
    );
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!isBazaarApk || plans.length === 0 || typeof window === 'undefined') return;
    const win = window as Window & {
      onBazaarProduct?: (details: { ok?: boolean; productId?: string; price?: string }) => void;
    };
    const prevHandler = win.onBazaarProduct;

    win.onBazaarProduct = (details) => {
      if (details?.ok && details.productId && details.price) {
        setBazaarLivePrices((prev) => ({
          ...prev,
          [details.productId as string]: String(details.price),
        }));
      }
      if (typeof prevHandler === 'function') {
        prevHandler(details);
      }
    };

    if (typeof window.IboApp?.getBazaarProduct === 'function') {
      plans.forEach((p) => {
        window.IboApp?.getBazaarProduct?.(`ibo_plan_${p.code}_bot`);
      });
    }

    return () => {
      win.onBazaarProduct = prevHandler;
    };
  }, [isBazaarApk, plans]);

  useEffect(() => {
    if (!isMyketApk || plans.length === 0 || typeof window === 'undefined') return;
    const win = window as Window & {
      onMyketProduct?: (details: { ok?: boolean; productId?: string; price?: string }) => void;
    };
    const prevHandler = win.onMyketProduct;

    win.onMyketProduct = (details) => {
      if (details?.ok && details.productId && details.price) {
        setMyketLivePrices((prev) => ({
          ...prev,
          [details.productId as string]: String(details.price),
        }));
      }
      if (typeof prevHandler === 'function') {
        prevHandler(details);
      }
    };

    if (typeof window.IboApp?.getMyketProduct === 'function') {
      plans.forEach((p) => {
        window.IboApp?.getMyketProduct?.(`ibo_plan_${p.code}_bot`);
      });
    }

    return () => {
      win.onMyketProduct = prevHandler;
    };
  }, [isMyketApk, plans]);

  return (
    <div className="space-y-8 font-sans">
      {/* Header */}
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-xl font-black text-slate-900 tracking-tight">
          {isEn ? 'Subscription Plans & Direct Bot Connection' : 'تعرفه اشتراک و اتصال مستقیم به ربات'}
        </h1>
        <p className="text-xs text-slate-500">
          {isCompanion
            ? (isEn ? 'Synchronized enterprise companion edition — active subscriptions sync automatically with your account.' : 'نسخه همراه سازمانی — اشتراک فعال حساب کاربری شما به‌صورت خودکار همگام‌سازی می‌شود.')
            : isApk
            ? (isEn
                ? (isBazaar ? 'Fast, secure activation through Cafe Bazaar in-app store billing.' : 'Fast, secure activation through Myket in-app store billing.')
                : (isBazaar ? 'فعال‌سازی سریع و امن اشتراک از طریق درگاه رسمی درون‌برنامه‌ای کافه‌بازار.' : 'فعال‌سازی سریع و امن اشتراک از طریق درگاه رسمی درون‌برنامه‌ای مایکت.'))
            : (isEn ? 'Direct USDT payment on TRC20/BEP20 or secure store payment with instant activation.' : 'پرداخت مستقیم با تتر (USDT) روی شبکه‌های TRC20/BEP20 و درگاه درون‌برنامه‌ای مایکت و کافه‌بازار.')}
        </p>
      </div>

      {/* Hero Badge */}
      <div className="text-center space-y-2 max-w-xl mx-auto">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-700 border border-brand-200">
          <ShieldCheck className="h-4 w-4" />
          <span>{isEn ? 'Official Pricing — Directly Synced with Server' : 'نرخ‌های رسمی — همگام‌سازی مستقیم با سرور'}</span>
        </div>
        <h2 className="text-2xl font-black text-slate-900 tracking-tight">
          {isEn ? 'Activate Your Subscription in Minutes' : 'اشتراک خود را چند دقیقه‌ای فعال کنید'}
        </h2>
        <p className="text-xs text-slate-500 leading-relaxed">
          {isEn
            ? 'Select your preferred plan. Immediately after payment, the auto-trader bot activates to execute trades on your linked exchange.'
            : 'پلن موردنظر را انتخاب فرمایید؛ بلافاصله پس از پرداخت، ربات اتوتریدر برای اجرای خودکار معاملات روی حساب صرافی شما فعال می‌شود.'}
        </p>
      </div>

      {/* Subscription Plans Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
        {loading ? (
          <div className="col-span-full py-12 text-center text-xs text-slate-400">
            {isEn ? 'Loading 5 official plans from server...' : 'در حال دریافت 5 پلن رسمی از پایگاه داده...'}
          </div>
        ) : (
          plans.map((p) => {
            const botAddonUsdt = p.bot_addon_price_usdt || 15;
            const finalUsdt = p.base_price_usdt + botAddonUsdt;

            return (
              <div
                key={p.code}
                className={`relative flex flex-col justify-between rounded-2xl border p-5 sm:p-6 transition-all ${
                  p.is_popular
                    ? 'border-brand-500 ring-2 ring-brand-500/20 bg-white shadow-md'
                    : 'border-slate-200 bg-white shadow-sm hover:shadow-md'
                }`}
              >
                {p.is_popular && (
                  <div className="mb-3">
                    <span className="inline-flex items-center rounded-full bg-brand-50 px-2.5 py-0.5 text-[11px] font-bold text-brand-700 border border-brand-200">
                      {isEn ? 'Most Popular' : 'محبوب‌ترین پلن'}
                    </span>
                  </div>
                )}

                <div className="space-y-4">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-sm font-black text-slate-900">
                      {isEn ? PLAN_TITLES_EN[p.code] || p.title_fa : PLAN_TITLES_FA[p.code] || p.title_fa}
                    </h3>
                    <span className="inline-flex items-center rounded-md bg-amber-50 px-2 py-0.5 text-[10px] font-bold text-amber-700 border border-amber-200">
                      {isEn ? PLAN_DISCOUNTS_EN[p.code] || 'Special' : PLAN_DISCOUNTS_FA[p.code] || p.discount_label}
                    </span>
                  </div>

                  <div className="border-y border-slate-100 py-3.5 text-center space-y-1">
                    {isCompanion ? (
                      <div className="text-sm font-black text-slate-700 font-sans">
                        {isEn ? 'Synced Enterprise Tier' : 'سطح اشتراک همگام‌سازی‌شده'}
                      </div>
                    ) : isBazaarApk ? (
                      <div className="text-xl font-black text-slate-900 font-sans">
                        {bazaarLivePrices[`ibo_plan_${p.code}_bot`] ||
                          `${(p.base_price_toman + (p.bot_addon_price_toman || 0)).toLocaleString(isEn ? 'en-US' : 'fa-IR')} ${isEn ? 'Toman' : 'تومان'}`}
                      </div>
                    ) : isMyketApk ? (
                      <div className="text-xl font-black text-slate-900 font-sans">
                        {myketLivePrices[`ibo_plan_${p.code}_bot`] ||
                          `${(p.base_price_toman + (p.bot_addon_price_toman || 0)).toLocaleString(isEn ? 'en-US' : 'fa-IR')} ${isEn ? 'Toman' : 'تومان'}`}
                      </div>
                    ) : isApk ? (
                      <div className="text-xl font-black text-slate-900 font-sans">
                        {p.base_price_toman.toLocaleString(isEn ? 'en-US' : 'fa-IR')} {isEn ? 'Toman' : 'تومان'}
                      </div>
                    ) : isEn ? (
                      <div className="text-2xl font-black text-slate-900 font-mono" dir="ltr">
                        ${finalUsdt} <span className="text-xs font-bold text-slate-500">USDT</span>
                      </div>
                    ) : (
                      <>
                        <div className="text-2xl font-black text-slate-900 font-mono" dir="ltr">
                          ${finalUsdt} <span className="text-xs font-bold text-slate-500">USDT</span>
                        </div>
                        <div className="text-[11px] font-bold text-slate-500 font-mono" dir="rtl">
                          {p.base_price_toman.toLocaleString('fa-IR')} تومان
                        </div>
                      </>
                    )}
                  </div>

                  <ul className="space-y-2.5 text-xs text-slate-600 font-bold">
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-emerald-600 flex-shrink-0" />
                      <span>{isEn ? 'Automated bot execution' : 'اجرای خودکار معاملات توسط ربات'}</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-emerald-600 flex-shrink-0" />
                      <span className="font-black text-slate-800">
                        {isEn ? `${p.duration_days} Days Full Access` : PLAN_DURATIONS_FA[p.code] || `مدت ${p.duration_days.toLocaleString('fa-IR')} روز اعتبار`}
                      </span>
                    </li>
                    <li className="flex items-center gap-2 text-brand-700 font-black">
                      <Check className="h-4 w-4 text-brand-600 flex-shrink-0" />
                      <span>{isEn ? 'Full Platform + Auto-Trader Bot' : 'اشتراک کامل پلتفرم + ربات اتوتریدر'}</span>
                    </li>
                  </ul>
                </div>

                <div className="pt-6">
                  <button
                    onClick={() => {
                      setSelectedPlan(p);
                      setIsPurchaseModalOpen(true);
                    }}
                    className="w-full rounded-xl bg-brand-600 hover:bg-brand-500 py-3 text-xs font-black text-white shadow-sm transition-all flex items-center justify-center gap-2 hover:scale-[1.01]"
                  >
                    <CreditCard className="h-4 w-4" />
                    <span>
                      {isCompanion
                        ? (isEn ? 'Plan Details' : 'مشاهده جزئیات')
                        : (isEn ? 'Select & Pay' : 'انتخاب و پرداخت')}
                    </span>
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Digital Subscription & Analytical Tool Risk Disclosure (Cafe Bazaar & Myket APKs) */}
      {(isBazaarApk || isMyketApk) && (
        <div className="rounded-2xl border border-amber-200/80 bg-amber-50/70 p-4 text-xs text-amber-900 leading-relaxed space-y-1">
          <div className="font-black">
            {isEn
              ? 'Digital Subscription & Analytical Tool Risk Disclosure'
              : 'شفافیت اشتراک دیجیتال و سلب مسئولیت ریسک'}
          </div>
          <p className="font-medium text-amber-800">
            {isEn
              ? 'This subscription provides access to technical analysis, market scanning, and software automation tools only. It does not guarantee profits, fixed returns, or financial advice. All trading decisions and financial risks remain solely with the user.'
              : 'این اشتراک صرفاً دسترسی به ابزارهای تحلیل تکنیکال، اسکنر بازار و اتوماسیون نرم‌افزاری (اشتراک دیجیتال) را فراهم می‌کند و هیچ‌گونه تضمین سود، بازدهی قطعی یا مشاوره مالی ارائه نمی‌دهد. مسئولیت کامل معاملات و مدیریت ریسک در بازارهای مالی بر عهده کاربر است.'}
          </p>
        </div>
      )}

      {/* Orders History Section */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <History className="h-4 w-4 text-slate-500" />
          <h3 className="text-sm font-bold text-slate-900">{isEn ? 'Order History' : 'تاریخچه سفارش‌های من'}</h3>
        </div>

        <div className="overflow-x-auto">
          <table className={`w-full text-xs ${isEn ? 'text-left' : 'text-right'}`}>
            <thead className="bg-slate-50 text-slate-600 font-bold border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">{isEn ? 'Order ID' : 'شناسه سفارش'}</th>
                <th className="py-3 px-4">{isEn ? 'Purchased Plan' : 'پلن خریداری‌شده'}</th>
                <th className="py-3 px-4">{isEn ? 'Amount' : 'مبلغ'}</th>
                <th className="py-3 px-4">{isEn ? 'Method' : 'روش پرداخت'}</th>
                <th className="py-3 px-4 text-center">{isEn ? 'Status' : 'وضعیت'}</th>
                <th className="py-3 px-4">{isEn ? 'Date' : 'تاریخ ثبت'}</th>
                <th className="py-3 px-4">{isEn ? 'Valid Until' : 'اعتبار تا'}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-sans">
              {orders.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    {isEn ? 'No orders registered for this account.' : 'هیچ سفارشی برای این حساب کاربری ثبت نشده است.'}
                  </td>
                </tr>
              ) : (
                orders.map((ord) => (
                  <tr key={ord.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-slate-800" dir="ltr">
                      {ord.id}
                    </td>
                    <td className="py-3 px-4 font-bold text-slate-900">{ord.plan_title}</td>
                    <td className="py-3 px-4 font-mono font-semibold text-slate-700" dir="ltr">
                      {ord.amount}
                    </td>
                    <td className="py-3 px-4 text-slate-600 font-semibold">
                      {isBazaarApk ? (
                        <span className="inline-flex items-center gap-1.5">
                          {ord.method === 'bazaar' ? (
                            <>
                              <img src="/assets/logos/bazaar.png" alt="Cafe Bazaar" className="w-4 h-4 object-contain" />
                              <span>{isEn ? 'Cafe Bazaar' : 'کافه‌بازار'}</span>
                            </>
                          ) : (
                            <>
                              <CreditCard className="w-4 h-4 text-slate-500" />
                              <span>{isEn ? 'In-App Store / Online' : 'پرداخت درون‌برنامه‌ای / آنلاین'}</span>
                            </>
                          )}
                        </span>
                      ) : isMyketApk ? (
                        <span className="inline-flex items-center gap-1.5">
                          {ord.method === 'myket' ? (
                            <>
                              <img src="/assets/logos/myket.png" alt="Myket" className="w-4 h-4 object-contain" />
                              <span>{isEn ? 'Myket' : 'مایکت'}</span>
                            </>
                          ) : (
                            <>
                              <CreditCard className="w-4 h-4 text-slate-500" />
                              <span>{isEn ? 'In-App Store / Online' : 'پرداخت درون‌برنامه‌ای / آنلاین'}</span>
                            </>
                          )}
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1.5">
                          {ord.method === 'bazaar' ? (
                            <img src="/assets/logos/bazaar.png" alt="Cafe Bazaar" className="w-4 h-4 object-contain" />
                          ) : ord.method === 'myket' ? (
                            <img src="/assets/logos/myket.png" alt="Myket" className="w-4 h-4 object-contain" />
                          ) : (
                            <img src="/assets/logos/usdt.png" alt="Crypto" className="w-4 h-4 object-contain" />
                          )}
                          <span>{ord.method}</span>
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-center">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-black border ${
                          ord.status === 'success'
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : ord.status === 'pending'
                            ? 'bg-amber-50 text-amber-700 border-amber-200'
                            : 'bg-slate-100 text-slate-600 border-slate-200'
                        }`}
                      >
                        {ord.status === 'success'
                          ? (isEn ? 'Success' : 'موفق')
                          : ord.status === 'pending'
                          ? (isEn ? 'Pending' : 'در انتظار تایید')
                          : ord.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-500" dir="ltr">
                      {ord.created_at}
                    </td>
                    <td className="py-3 px-4 font-mono font-bold text-emerald-600" dir="ltr">
                      {ord.expires_at}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Interactive Purchase & Crypto Verification Modal */}
      <PurchaseModal
        isOpen={isPurchaseModalOpen}
        onClose={() => setIsPurchaseModalOpen(false)}
        plan={selectedPlan}
        wallets={wallets}
        onSuccess={() => {
          loadData();
        }}
      />
    </div>
  );
};
