import React, { useState, useEffect } from 'react';
import { useI18n } from '../../i18n';
import { PricingService, SubscriptionPlan, UserOrder, DepositWallets } from '../../services/pricing';
import { PurchaseModal } from './PurchaseModal';
import {
  Check,
  ShieldCheck,
  CreditCard,
  History,
  ArrowRight
} from '../common/TailwindIcons';

interface PricingViewProps {
  onBackToDashboard: () => void;
}

const PLAN_TITLES_EN: Record<string, string> = {
  '1w': 'Weekly Starter Plan (Launch)',
  '1m': 'Monthly Standard Plan',
  '3m': 'Quarterly Pro Plan',
  '6m': 'Semi-Annual Premium Plan',
  '1y': 'Annual VIP Exclusive Plan',
};

const PLAN_DISCOUNTS_EN: Record<string, string> = {
  '1w': 'Launch Promo — 7 Days',
  '3m': '20% Seasonal Discount',
  '6m': '35% Special Discount',
  '1y': '50% Maximum Savings',
};

export const PricingView: React.FC<PricingViewProps> = ({ onBackToDashboard }) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';
  const isApk = PricingService.isMyketApp();

  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [wallets, setWallets] = useState<DepositWallets>({});
  const [orders, setOrders] = useState<UserOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPlan, setSelectedPlan] = useState<SubscriptionPlan | null>(null);
  const [isPurchaseModalOpen, setIsPurchaseModalOpen] = useState(false);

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

  return (
    <div className="space-y-8 font-sans">
      {/* Header & Back */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            {isEn ? 'Subscription Plans & Direct Bot Connection' : 'تعرفه اشتراک و اتصال مستقیم به ربات'}
          </h1>
          <p className="text-xs text-slate-500">
            {isApk
              ? (isEn ? 'Fast, secure activation through Myket in-app store billing.' : 'فعال‌سازی سریع و امن اشتراک از طریق درگاه رسمی درون‌برنامه‌ای مایکت.')
              : (isEn ? 'Direct USDT payment on TRC20/BEP20 or secure store payment with instant activation.' : 'پرداخت مستقیم با تتر (USDT) روی شبکه‌های TRC20/BEP20 و درگاه درون‌برنامه‌ای مایکت و کافه‌بازار.')}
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
          plans.map((p, idx) => {
            const botAddonUsdt = p.bot_addon_price_usdt || 15;
            const finalUsdt = p.base_price_usdt + botAddonUsdt;
            const planPalettes = [
              { border: 'border-blue-200/90 hover:border-blue-400', bg: 'bg-gradient-to-br from-white via-blue-50/40 to-indigo-50/30', glow: 'shadow-[0_10px_30px_rgba(2,132,199,0.12)]' },
              { border: 'border-emerald-200/90 hover:border-emerald-400', bg: 'bg-gradient-to-br from-white via-emerald-50/40 to-teal-50/30', glow: 'shadow-[0_10px_30px_rgba(16,185,129,0.12)]' },
              { border: 'border-indigo-200/90 hover:border-indigo-400', bg: 'bg-gradient-to-br from-white via-indigo-50/40 to-purple-50/30', glow: 'shadow-[0_10px_30px_rgba(99,102,241,0.12)]' },
              { border: 'border-amber-200/90 hover:border-amber-400', bg: 'bg-gradient-to-br from-white via-amber-50/40 to-orange-50/30', glow: 'shadow-[0_10px_30px_rgba(245,158,11,0.12)]' },
              { border: 'border-cyan-200/90 hover:border-cyan-400', bg: 'bg-gradient-to-br from-white via-cyan-50/40 to-sky-50/30', glow: 'shadow-[0_10px_30px_rgba(6,182,212,0.12)]' },
            ];
            const palette = planPalettes[idx % planPalettes.length];

            return (
              <div
                key={p.code}
                className={`relative flex flex-col justify-between rounded-3xl border p-5 sm:p-6 transition-all hover:-translate-y-1 ${palette.bg} ${palette.border} ${palette.glow} ${
                  p.is_popular ? 'ring-2 ring-blue-500 shadow-xl' : 'shadow-sm hover:shadow-md'
                }`}
              >
                {p.is_popular && (
                  <span className="absolute -top-3.5 right-4 rounded-full bg-gradient-to-r from-blue-600 to-indigo-600 px-3.5 py-1 text-[10px] font-black text-white shadow-md shadow-blue-500/25 animate-gradient-flow">
                    {isEn ? 'Most Popular' : 'محبوب‌ترین پلن'}
                  </span>
                )}

                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-black text-slate-900">
                      {isEn ? (p as any).title_en || PLAN_TITLES_EN[p.code] || p.title_fa : p.title_fa}
                    </h3>
                    {p.discount_label && (
                      <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-[10px] font-black text-amber-700 border border-amber-200">
                        {isEn ? PLAN_DISCOUNTS_EN[p.code] || p.discount_label : p.discount_label}
                      </span>
                    )}
                  </div>

                  <div className="border-y border-slate-200/60 py-3.5 text-center space-y-1">
                    {isApk ? (
                      <div className="text-xl font-black text-slate-900 font-sans">
                        {p.base_price_toman.toLocaleString('en-US')} {isEn ? 'Toman' : 'تومان'}
                      </div>
                    ) : (
                      <>
                        <div className="text-2xl font-black text-slate-900 font-mono" dir="ltr">
                          ${finalUsdt} <span className="text-xs font-bold text-slate-500">USDT</span>
                        </div>
                        <div className="text-[11px] font-bold text-slate-400 font-mono" dir="ltr">
                          {p.base_price_toman.toLocaleString('en-US')} {isEn ? 'Toman' : 'تومان'}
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
                        {isEn ? `${p.duration_days} Days Full Access` : `مدت ${p.duration_days} روز اعتبار`}
                      </span>
                    </li>
                    <li className="flex items-center gap-2 text-blue-700 font-black">
                      <Check className="h-4 w-4 text-blue-600 flex-shrink-0" />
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
                    className="w-full rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 py-3 text-xs font-black text-white shadow-md shadow-emerald-500/20 transition-all flex items-center justify-center gap-2 hover:scale-[1.02]"
                  >
                    <CreditCard className="h-4 w-4" />
                    <span>{isEn ? 'Select & Pay' : 'انتخاب و پرداخت'}</span>
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>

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
                    <td className="py-3 px-4 text-slate-600 font-semibold">{ord.method}</td>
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
