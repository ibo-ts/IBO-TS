import React, { useState, useEffect, useCallback } from 'react';
import { useI18n } from '../../i18n';
import {
  AdminMasterService,
  GlobalSubscriptionItem,
  PricingPlanAdmin,
  downloadCsv,
} from '../../services/adminMaster';
import { dispatchToast } from '../../services/toast';
import {
  Check,
  CreditCard,
  Download,
  RefreshCw,
  Search,
  Sliders,
} from '../../components/common/TailwindIcons';

export const AdminSubscriptionsSection: React.FC = () => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [subTab, setSubTab] = useState<'ledger' | 'plans'>('ledger');
  const [loading, setLoading] = useState(true);
  const [subs, setSubs] = useState<GlobalSubscriptionItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  const [q, setQ] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [methodFilter, setMethodFilter] = useState('all');
  const [busyId, setBusyId] = useState<number | null>(null);

  // Plans state
  const [plansLoading, setPlansLoading] = useState(false);
  const [plans, setPlans] = useState<PricingPlanAdmin[]>([]);
  const [savingPlanId, setSavingPlanId] = useState<number | null>(null);

  const loadSubs = useCallback(async (targetPage = page) => {
    setLoading(true);
    try {
      const res = await AdminMasterService.getGlobalSubscriptions({
        q,
        status_filter: statusFilter,
        payment_method: methodFilter,
        page: targetPage,
        page_size: 25,
      });
      setSubs(res.subscriptions);
      setTotal(res.total);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to fetch subscriptions', 'error');
    } finally {
      setLoading(false);
    }
  }, [q, statusFilter, methodFilter, page]);

  const loadPlans = useCallback(async () => {
    setPlansLoading(true);
    try {
      const res = await AdminMasterService.getPricingPlans();
      setPlans(res.plans);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to fetch pricing plans', 'error');
    } finally {
      setPlansLoading(false);
    }
  }, []);

  useEffect(() => {
    if (subTab === 'ledger') {
      loadSubs(1);
      setPage(1);
    } else {
      loadPlans();
    }
  }, [subTab, statusFilter, methodFilter]);

  const handlePatchSub = async (subId: number, patch: Record<string, any>) => {
    setBusyId(subId);
    try {
      const res = await AdminMasterService.patchSubscription(subId, patch);
      dispatchToast(res.message, 'success');
      await loadSubs(page);
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to update subscription', 'error');
    } finally {
      setBusyId(null);
    }
  };

  const handleSavePlan = async (plan: PricingPlanAdmin) => {
    setSavingPlanId(plan.id);
    try {
      const res = await AdminMasterService.updatePricingPlan(plan.id, {
        base_price_toman: plan.base_price_toman,
        base_price_usdt: plan.base_price_usdt,
        bot_addon_price_toman: plan.bot_addon_price_toman,
        bot_addon_price_usdt: plan.bot_addon_price_usdt,
        discount_label: plan.discount_label || '',
        is_popular: plan.is_popular,
        is_active: plan.is_active,
      });
      dispatchToast(res.message, 'success');
      await loadPlans();
    } catch (err: any) {
      dispatchToast(err.message || 'Failed to save plan pricing', 'error');
    } finally {
      setSavingPlanId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Sub-navigation Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-white p-4 rounded-3xl border border-slate-200 shadow-sm">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setSubTab('ledger')}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-black transition-all cursor-pointer ${
              subTab === 'ledger'
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <CreditCard className="h-4 w-4" />
            <span>{isEn ? 'All Subscriptions & Orders' : 'دفتر کل اشتراک‌ها و تراکنش‌ها'}</span>
          </button>
          <button
            onClick={() => setSubTab('plans')}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-black transition-all cursor-pointer ${
              subTab === 'plans'
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            <Sliders className="h-4 w-4" />
            <span>{isEn ? 'Pricing Plans Editor' : 'تنظیم قیمت پلن‌ها و تعرفه‌ها'}</span>
          </button>
        </div>

        <div className="flex items-center gap-2">
          {subTab === 'ledger' && (
            <button
              onClick={() => {
                if (!subs.length) {
                  dispatchToast('تراکنشی برای خروجی CSV وجود ندارد.', 'info');
                  return;
                }
                downloadCsv(
                  `ibo-ts_subscriptions_p${page}_${new Date().toISOString().slice(0, 10)}.csv`,
                  ['ID', 'User Email', 'Plan', 'Bot Addon', 'USDT', 'Toman', 'Method', 'TX Hash', 'Status', 'Expires At'],
                  subs.map((s) => [
                    s.id,
                    s.user_email,
                    s.plan_code,
                    s.has_bot_addon,
                    s.price_usdt,
                    s.price_toman,
                    s.payment_method,
                    s.tx_hash || '',
                    s.payment_status,
                    s.expires_at || '',
                  ])
                );
                dispatchToast('فایل CSV تراکنش‌ها دانلود شد.', 'success');
              }}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-xs font-black text-emerald-800 cursor-pointer"
            >
              <Download className="h-3.5 w-3.5" />
              <span>{isEn ? 'CSV' : 'خروجی CSV'}</span>
            </button>
          )}
          <button
            onClick={() => (subTab === 'ledger' ? loadSubs(page) : loadPlans())}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs font-bold text-slate-700 cursor-pointer"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${(loading || plansLoading) ? 'animate-spin' : ''}`} />
            <span>{isEn ? 'Refresh' : 'بروزرسانی'}</span>
          </button>
        </div>
      </div>

      {/* TAB 1: SUBSCRIPTIONS LEDGER */}
      {subTab === 'ledger' && (
        <div className="space-y-4">
          <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex flex-col md:flex-row gap-3 items-stretch md:items-center">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                setPage(1);
                loadSubs(1);
              }}
              className="flex-1 flex gap-2"
            >
              <div className="relative flex-1">
                <Search className="absolute right-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  placeholder={isEn ? 'Search user email, TX hash, plan code...' : 'جستجوی ایمیل، هش تراکنش (TXID) یا کد پلن...'}
                  className="w-full pr-10 pl-4 py-2 rounded-xl border border-slate-200 bg-slate-50 text-xs font-bold outline-none focus:border-indigo-500"
                />
              </div>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-black cursor-pointer"
              >
                {isEn ? 'Filter' : 'جستجو'}
              </button>
            </form>

            <div className="flex flex-wrap gap-2 text-xs">
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-3 py-2 rounded-xl border border-slate-200 bg-slate-50 font-bold"
              >
                <option value="all">{isEn ? 'Status: All' : 'وضعیت: همه'}</option>
                <option value="active">{isEn ? 'Active' : 'فعال'}</option>
                <option value="pending">{isEn ? 'Pending' : 'در انتظار تایید'}</option>
                <option value="expired">{isEn ? 'Expired' : 'منقضی'}</option>
                <option value="cancelled">{isEn ? 'Cancelled' : 'لغوشده'}</option>
              </select>

              <select
                value={methodFilter}
                onChange={(e) => setMethodFilter(e.target.value)}
                className="px-3 py-2 rounded-xl border border-slate-200 bg-slate-50 font-bold"
              >
                <option value="all">{isEn ? 'Gateway: All' : 'درگاه: همه'}</option>
                <option value="crypto_usdt">Crypto USDT</option>
                <option value="bazaar">Cafe Bazaar</option>
                <option value="myket">Myket</option>
                <option value="admin_grant">Admin Grant</option>
              </select>
            </div>
          </div>

          <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-start">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-black">
                  <tr>
                    <th className="py-3.5 px-4 text-start">#ID / {isEn ? 'User' : 'کاربر'}</th>
                    <th className="py-3.5 px-4 text-start">{isEn ? 'Plan' : 'طرح اشتراک'}</th>
                    <th className="py-3.5 px-4 text-start">{isEn ? 'Amount & Gateway' : 'مبلغ و درگاه'}</th>
                    <th className="py-3.5 px-4 text-start">{isEn ? 'Status & Expiry' : 'وضعیت و انقضا'}</th>
                    <th className="py-3.5 px-4 text-end">{isEn ? 'Quick Manage' : 'مدیریت فوری'}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {loading ? (
                    <tr>
                      <td colSpan={5} className="py-12 text-center text-slate-400">
                        <RefreshCw className="h-6 w-6 animate-spin mx-auto mb-2 text-indigo-600" />
                        در حال دریافت لیست اشتراک‌ها...
                      </td>
                    </tr>
                  ) : subs.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-12 text-center text-slate-400 font-bold">
                        اشتراکی یافت نشد.
                      </td>
                    </tr>
                  ) : (
                    subs.map((s) => (
                      <tr key={s.id} className="hover:bg-slate-50">
                        <td className="py-3.5 px-4">
                          <div className="font-black text-slate-900">#{s.id} • {s.user_name || '—'}</div>
                          <div className="font-mono text-[11px] text-slate-500">{s.user_email}</div>
                        </td>
                        <td className="py-3.5 px-4">
                          <div className="font-black text-slate-800">{s.plan_title}</div>
                          <div className="flex items-center gap-1.5 mt-0.5">
                            <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                              {s.plan_code}
                            </span>
                            {s.has_bot_addon && (
                              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-indigo-100 text-indigo-700">
                                +Bot Addon
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="py-3.5 px-4">
                          <div className="font-mono font-bold text-slate-800">
                            ${s.price_usdt} | {s.price_toman.toLocaleString()} T
                          </div>
                          <div className="text-[10px] text-slate-500 font-mono">
                            {s.payment_method} {s.tx_hash ? `• ${s.tx_hash.slice(0, 14)}...` : ''}
                          </div>
                        </td>
                        <td className="py-3.5 px-4">
                          <span
                            className={`px-2.5 py-0.5 rounded-lg text-[10px] font-black ${
                              s.is_currently_valid
                                ? 'bg-emerald-100 text-emerald-800'
                                : s.payment_status === 'pending'
                                ? 'bg-amber-100 text-amber-800'
                                : 'bg-slate-100 text-slate-600'
                            }`}
                          >
                            {s.payment_status}
                          </span>
                          <div className="text-[10px] text-slate-400 font-mono mt-1">
                            {s.expires_at ? new Date(s.expires_at).toLocaleDateString('fa-IR') : '—'}
                          </div>
                        </td>
                        <td className="py-3.5 px-4 text-end">
                          <div className="flex flex-wrap justify-end gap-1">
                            {s.payment_status !== 'active' && (
                              <button
                                disabled={busyId === s.id}
                                onClick={() => handlePatchSub(s.id, { payment_status: 'active', extend_days: 30 })}
                                className="px-2.5 py-1 rounded-lg bg-emerald-600 text-white font-bold cursor-pointer"
                              >
                                فعال‌سازی
                              </button>
                            )}
                            <button
                              disabled={busyId === s.id}
                              onClick={() => handlePatchSub(s.id, { extend_days: 30, payment_status: 'active' })}
                              className="px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 font-bold cursor-pointer"
                            >
                              +۳۰ روز
                            </button>
                            <button
                              disabled={busyId === s.id}
                              onClick={() => handlePatchSub(s.id, { has_bot_addon: !s.has_bot_addon })}
                              className="px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700 border border-indigo-200 font-bold cursor-pointer"
                            >
                              {s.has_bot_addon ? 'حذف ربات' : '+ربات'}
                            </button>
                            {s.payment_status === 'active' && (
                              <button
                                disabled={busyId === s.id}
                                onClick={() => handlePatchSub(s.id, { payment_status: 'cancelled' })}
                                className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 border border-rose-200 font-bold cursor-pointer"
                              >
                                لغو
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {total > 25 && (
              <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100 text-xs">
                <button
                  disabled={page <= 1}
                  onClick={() => {
                    const np = page - 1;
                    setPage(np);
                    loadSubs(np);
                  }}
                  className="px-3 py-1 rounded-xl border border-slate-200 font-bold disabled:opacity-40 cursor-pointer"
                >
                  قبلی
                </button>
                <span className="font-mono font-bold">
                  صفحه {page} از {Math.ceil(total / 25)}
                </span>
                <button
                  disabled={page * 25 >= total}
                  onClick={() => {
                    const np = page + 1;
                    setPage(np);
                    loadSubs(np);
                  }}
                  className="px-3 py-1 rounded-xl border border-slate-200 font-bold disabled:opacity-40 cursor-pointer"
                >
                  بعدی
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: PRICING PLANS CMS EDITOR */}
      {subTab === 'plans' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {plansLoading ? (
            <div className="md:col-span-2 p-12 text-center bg-white rounded-3xl border border-slate-200 text-xs text-slate-400">
              در حال بارگذاری تعرفه‌ها...
            </div>
          ) : (
            plans.map((plan, idx) => (
              <div key={plan.id} className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4 text-xs">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-mono text-[11px] font-black px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700 border border-indigo-200">
                      {plan.code} • {plan.duration_days} روز
                    </span>
                    <h4 className="text-base font-black text-slate-900 mt-2">{plan.title_fa}</h4>
                  </div>
                  <div className="flex flex-col items-end gap-1.5">
                    <label className="flex items-center gap-1.5 font-bold text-slate-700">
                      <input
                        type="checkbox"
                        checked={plan.is_active}
                        onChange={(e) => {
                          const next = [...plans];
                          next[idx].is_active = e.target.checked;
                          setPlans(next);
                        }}
                      />
                      فعال در سایت
                    </label>
                    <label className="flex items-center gap-1.5 font-bold text-amber-700">
                      <input
                        type="checkbox"
                        checked={plan.is_popular}
                        onChange={(e) => {
                          const next = [...plans];
                          next[idx].is_popular = e.target.checked;
                          setPlans(next);
                        }}
                      />
                      برچسب محبوب (Popular)
                    </label>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="font-bold text-slate-600 block mb-1">قیمت پایه (تومان)</label>
                    <input
                      type="number"
                      value={plan.base_price_toman}
                      onChange={(e) => {
                        const next = [...plans];
                        next[idx].base_price_toman = parseInt(e.target.value) || 0;
                        setPlans(next);
                      }}
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono font-bold"
                    />
                  </div>
                  <div>
                    <label className="font-bold text-slate-600 block mb-1">قیمت پایه (USDT)</label>
                    <input
                      type="number"
                      value={plan.base_price_usdt}
                      onChange={(e) => {
                        const next = [...plans];
                        next[idx].base_price_usdt = parseInt(e.target.value) || 0;
                        setPlans(next);
                      }}
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono font-bold"
                    />
                  </div>
                  <div>
                    <label className="font-bold text-slate-600 block mb-1">افزونه ربات (تومان)</label>
                    <input
                      type="number"
                      value={plan.bot_addon_price_toman}
                      onChange={(e) => {
                        const next = [...plans];
                        next[idx].bot_addon_price_toman = parseInt(e.target.value) || 0;
                        setPlans(next);
                      }}
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono font-bold"
                    />
                  </div>
                  <div>
                    <label className="font-bold text-slate-600 block mb-1">افزونه ربات (USDT)</label>
                    <input
                      type="number"
                      value={plan.bot_addon_price_usdt}
                      onChange={(e) => {
                        const next = [...plans];
                        next[idx].bot_addon_price_usdt = parseInt(e.target.value) || 0;
                        setPlans(next);
                      }}
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 font-mono font-bold"
                    />
                  </div>
                  <div className="col-span-2">
                    <label className="font-bold text-slate-600 block mb-1">برچسب تخفیف / پیشنهاد (Discount Label)</label>
                    <input
                      type="text"
                      value={plan.discount_label || ''}
                      onChange={(e) => {
                        const next = [...plans];
                        next[idx].discount_label = e.target.value;
                        setPlans(next);
                      }}
                      placeholder="مثلاً ۲۵٪ تخفیف ویژه"
                      className="w-full px-3 py-2 rounded-xl border border-slate-200 font-bold"
                    />
                  </div>
                </div>

                <div className="flex justify-end pt-2 border-t border-slate-100">
                  <button
                    disabled={savingPlanId === plan.id}
                    onClick={() => handleSavePlan(plan)}
                    className="flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-black cursor-pointer disabled:opacity-50"
                  >
                    <Check className="h-4 w-4" />
                    <span>{savingPlanId === plan.id ? 'در حال ذخیره...' : 'ذخیره تعرفه پلن'}</span>
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};
