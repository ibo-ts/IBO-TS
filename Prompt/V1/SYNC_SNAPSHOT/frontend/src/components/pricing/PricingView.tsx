import React, { useState, useEffect } from 'react';
import { PricingService, SubscriptionPlan, UserOrder } from '../../services/pricing';
import {
  Check,
  ShieldCheck,
  CreditCard,
  History,
  ArrowRight
} from 'lucide-react';

interface PricingViewProps {
  onBackToDashboard: () => void;
}

export const PricingView: React.FC<PricingViewProps> = ({ onBackToDashboard }) => {
  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [orders, setOrders] = useState<UserOrder[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([PricingService.getPlans(), PricingService.getOrders()]).then(
      ([p, o]) => {
        setPlans(p);
        setOrders(o);
        setLoading(false);
      }
    );
  }, []);

  return (
    <div className="space-y-8 font-sans">
      {/* Header & Back */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            تعرفه اشتراک و اتصال مستقیم به ربات
          </h1>
          <p className="text-xs text-slate-500">
            پرداخت مستقیم با تتر (USDT) روی شبکه‌های TRC20/BEP20 و درگاه درون‌برنامه‌ای مایکت و کافه‌بازار.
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
          <span>نرخ‌های رسمی — همگام‌سازی مستقیم با سرور</span>
        </div>
        <h2 className="text-2xl font-black text-slate-900 tracking-tight">
          اشتراک خود را چند دقیقه‌ای فعال کنید
        </h2>
        <p className="text-xs text-slate-500 leading-relaxed">
          پلن موردنظر را انتخاب فرمایید؛ بلافاصله پس از پرداخت، دسترسی به سیگنال‌ها و قابلیت اجرای ترید خودکار توسط ربات برای حساب شما آزاد خواهد شد.
        </p>
      </div>

      {/* Subscription Plans Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {loading ? (
          <div className="col-span-full py-12 text-center text-xs text-slate-400">
            در حال دریافت پلن‌های رسمی...
          </div>
        ) : (
          plans.map((p) => {
            const finalUsdt = p.base_price_usdt + (p.bot_addon_price_usdt || 5);
            return (
              <div
                key={p.code}
                className={`relative flex flex-col justify-between rounded-2xl border p-5 transition-all ${
                  p.is_popular
                    ? 'border-brand-500 bg-white shadow-lg ring-1 ring-brand-500/20'
                    : 'border-slate-200 bg-white shadow-sm hover:shadow-md'
                }`}
              >
                {p.is_popular && (
                  <span className="absolute -top-3 right-4 rounded-full bg-brand-600 px-3 py-0.5 text-[10px] font-bold text-white shadow-sm">
                    محبوب‌ترین
                  </span>
                )}

                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-slate-900">{p.title_fa}</h3>
                    {p.discount_label && (
                      <span className="rounded-md bg-amber-50 px-2 py-0.5 text-[10px] font-bold text-amber-600 border border-amber-200">
                        {p.discount_label}
                      </span>
                    )}
                  </div>

                  <div className="border-y border-slate-100 py-3 text-center space-y-1">
                    <div className="text-2xl font-black text-slate-900 font-mono" dir="ltr">
                      ${finalUsdt} <span className="text-xs font-bold text-slate-500">USDT</span>
                    </div>
                    <div className="text-[11px] font-bold text-slate-400 font-mono" dir="ltr">
                      {p.base_price_toman.toLocaleString('en-US')} تومان
                    </div>
                  </div>

                  <ul className="space-y-2 text-xs text-slate-600">
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-emerald-600 flex-shrink-0" />
                      <span>دسترسی کامل به سیگنال‌های زنده</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-emerald-600 flex-shrink-0" />
                      <span>مدت {p.duration_days} روز اعتبار</span>
                    </li>
                    <li className="flex items-center gap-2 text-brand-700 font-bold">
                      <Check className="h-4 w-4 text-brand-600 flex-shrink-0" />
                      <span>اتصال ربات اتوتریدر (+5$ Addon)</span>
                    </li>
                  </ul>
                </div>

                <div className="pt-6">
                  <button
                    onClick={() => PricingService.triggerPurchase(p.code)}
                    className="w-full rounded-xl bg-emerald-600 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-emerald-500 transition-colors flex items-center justify-center gap-1.5"
                  >
                    <CreditCard className="h-3.5 w-3.5" />
                    <span>انتخاب و پرداخت</span>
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
          <h3 className="text-sm font-bold text-slate-900">تاریخچه سفارش‌های من</h3>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-right text-xs">
            <thead className="bg-slate-50 text-slate-600 font-bold border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">شناسه سفارش</th>
                <th className="py-3 px-4">پلن خریداری‌شده</th>
                <th className="py-3 px-4">مبلغ</th>
                <th className="py-3 px-4">روش پرداخت</th>
                <th className="py-3 px-4 text-center">وضعیت</th>
                <th className="py-3 px-4">تاریخ ثبت</th>
                <th className="py-3 px-4">اعتبار تا</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-sans">
              {orders.map((ord) => (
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
                    <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[10px] font-bold text-emerald-700 border border-emerald-200">
                      موفق
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-500" dir="ltr">
                    {ord.created_at}
                  </td>
                  <td className="py-3 px-4 font-mono font-bold text-emerald-600" dir="ltr">
                    {ord.expires_at}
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
