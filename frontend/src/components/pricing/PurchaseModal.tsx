import React, { useState } from 'react';
import {
  X,
  Check,
  CreditCard,
  AlertTriangle,
  ExternalLink,
  ShieldCheck,
  Smartphone
} from '../common/TailwindIcons';
import { PricingService, SubscriptionPlan, DepositWallets } from '../../services/pricing';
import { useI18n } from '../../i18n';

interface PurchaseModalProps {
  isOpen: boolean;
  onClose: () => void;
  plan: SubscriptionPlan | null;
  wallets: DepositWallets;
  onSuccess: () => void;
}

const PLAN_TITLES_EN: Record<string, string> = {
  '1w': 'Weekly Starter Plan (Launch)',
  '1m': 'Monthly Standard Plan',
  '3m': 'Quarterly Pro Plan',
  '6m': 'Semi-Annual Premium Plan',
  '1y': 'Annual VIP Exclusive Plan',
};

export const PurchaseModal: React.FC<PurchaseModalProps> = ({
  isOpen,
  onClose,
  plan,
  wallets: _wallets,
  onSuccess,
}) => {
  const { locale, t } = useI18n();
  const isEn = locale === 'en';
  const isApk = PricingService.isMyketApp();
  const market = PricingService.getMarket();
  const isBazaar = market === 'bazaar';
  const isBazaarApk = isApk && isBazaar;
  const isMyketApk = isApk && market === 'myket';
  const isCompanion = PricingService.isCompanionOnlyStore();
  // SnappPay temporarily hidden (feature-flagged off)
  const SNAPPPAY_ENABLED = false;
  const [method, setMethod] = useState<'crypto' | 'snapppay' | 'bazaar' | 'myket'>(
    isApk ? (isBazaar ? 'bazaar' : 'myket') : 'crypto'
  );
  const [snappPayMode, setSnappPayMode] = useState<'installment_4' | 'direct'>('installment_4');
  const [snappPayMobile, setSnappPayMobile] = useState('');
  const [snappPayConfigured, setSnappPayConfigured] = useState<boolean | null>(null);
  const [snappPayPortalUrl, setSnappPayPortalUrl] = useState('https://portal.snapppay.ir');
  const [payCurrency, setPayCurrency] = useState<'USDT' | 'TRX' | 'TON' | 'BTC' | 'ETH' | 'BNB'>('USDT');
  const [invoiceUrl, setInvoiceUrl] = useState<string | null>(null);
  const [pendingOrderId, setPendingOrderId] = useState<number | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [liveBazaarPrice, setLiveBazaarPrice] = useState<string | null>(null);
  const [liveMyketPrice, setLiveMyketPrice] = useState<string | null>(null);

  // If in APK, enforce native store method strictly (store policy compliance)
  React.useEffect(() => {
    const apkStore = isBazaar ? 'bazaar' : 'myket';
    if (isApk && method !== apkStore) {
      setMethod(apkStore);
    }
  }, [isApk, isBazaar, method]);

  // Listen to native StoreBilling purchase callbacks (Cafe Bazaar & Myket AIDL v3)
  React.useEffect(() => {
    if (!isOpen || !isApk || isCompanion) return;

    const prevStore = window.onStorePurchaseResult;
    const prevBazaar = window.onBazaarPurchaseResult;
    const prevMyket = window.onMyketPurchaseResult;

    const handleNativeResult = async (result: any) => {
      if (!result) return;
      if (result.ok && result.purchaseToken) {
        setIsSubmitting(true);
        setFeedback({ type: 'success', message: t('modal.storeVerifying') });
        const skuInfo = PricingService.parseSkuInfo(result.productId, result.developerPayload);
        const verified = await PricingService.verifyStorePurchase({
          plan_code: skuInfo.plan_code || plan?.code || '1m',
          store: result.market || (isBazaar ? 'bazaar' : 'myket'),
          purchase_token: result.purchaseToken,
          sku_id: result.productId,
          has_bot_addon: skuInfo.has_bot_addon,
        });
        setIsSubmitting(false);
        if (verified.success) {
          setFeedback({ type: 'success', message: t('modal.storeSuccess') });
          setTimeout(() => {
            onSuccess();
            onClose();
          }, 1800);
        } else {
          setFeedback({ type: 'error', message: verified.message || t('modal.storeVerifyFailed') });
        }
      } else if (result.code === 7) {
        // ITEM_ALREADY_OWNED: sync unconsumed tokens from store client
        if (typeof window.IboApp?.syncStorePurchases === 'function') {
          window.IboApp.syncStorePurchases();
        } else if (typeof window.IboApp?.syncMyketPurchases === 'function') {
          window.IboApp.syncMyketPurchases();
        }
        setFeedback({ type: 'success', message: t('modal.storeVerifying') });
      } else {
        setIsSubmitting(false);
        setFeedback({ type: 'error', message: t('modal.storeCanceled') });
      }
    };

    window.onStorePurchaseResult = handleNativeResult;
    window.onBazaarPurchaseResult = handleNativeResult;
    window.onMyketPurchaseResult = handleNativeResult;

    return () => {
      window.onStorePurchaseResult = prevStore;
      window.onBazaarPurchaseResult = prevBazaar;
      window.onMyketPurchaseResult = prevMyket;
    };
  }, [isOpen, isApk, isCompanion, isBazaar, plan?.code, onSuccess, onClose, t]);

  // Query live Cafe Bazaar Pishkhan product price when in Bazaar APK
  React.useEffect(() => {
    setLiveBazaarPrice(null);
    if (!isOpen || !isBazaarApk || !plan || typeof window === 'undefined') return;

    const targetSku = `ibo_plan_${plan.code}_bot`;
    const win = window as Window & {
      onBazaarProduct?: (details: { ok?: boolean; productId?: string; price?: string }) => void;
    };
    const prevHandler = win.onBazaarProduct;

    win.onBazaarProduct = (details) => {
      if (details?.ok && details.productId === targetSku && details.price) {
        setLiveBazaarPrice(String(details.price));
      }
      if (typeof prevHandler === 'function') {
        prevHandler(details);
      }
    };

    if (typeof window.IboApp?.getBazaarProduct === 'function') {
      window.IboApp.getBazaarProduct(targetSku);
    }

    return () => {
      win.onBazaarProduct = prevHandler;
    };
  }, [isOpen, isBazaarApk, plan?.code]);

  // Query live Myket product price when in Myket APK
  React.useEffect(() => {
    setLiveMyketPrice(null);
    if (!isOpen || !isMyketApk || !plan || typeof window === 'undefined') return;

    const targetSku = `ibo_plan_${plan.code}_bot`;
    const win = window as Window & {
      onMyketProduct?: (details: { ok?: boolean; productId?: string; price?: string }) => void;
    };
    const prevHandler = win.onMyketProduct;

    win.onMyketProduct = (details) => {
      if (details?.ok && details.productId === targetSku && details.price) {
        setLiveMyketPrice(String(details.price));
      }
      if (typeof prevHandler === 'function') {
        prevHandler(details);
      }
    };

    if (typeof window.IboApp?.getMyketProduct === 'function') {
      window.IboApp.getMyketProduct(targetSku);
    }

    return () => {
      win.onMyketProduct = prevHandler;
    };
  }, [isOpen, isMyketApk, plan?.code]);

  // Universal Escape key dismissal
  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };
    if (isOpen) {
      window.addEventListener('keydown', handleKeyDown);
    }
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  // Query live SnappPay merchant configuration status when SnappPay tab is opened
  React.useEffect(() => {
    if (!isOpen || isApk || method !== 'snapppay' || !plan) return;
    let cancelled = false;
    const totalTomanVal = (plan.base_price_toman || 0) + (plan.bot_addon_price_toman || 0);
    PricingService.getSnappPayStatus(totalTomanVal, snappPayMode).then((status) => {
      if (cancelled) return;
      setSnappPayConfigured(status.configured);
      if (status.onboarding?.portal_url) {
        setSnappPayPortalUrl(status.onboarding.portal_url);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [isOpen, isApk, method, plan, snappPayMode]);

  // Poll instant crypto gateway invoice status while waiting for webhook confirmation
  React.useEffect(() => {
    if (!isOpen || !pendingOrderId) return;
    let cancelled = false;
    const timer = setInterval(async () => {
      const statusRes = await PricingService.getCryptoInvoiceStatus(pendingOrderId);
      if (cancelled || !statusRes.ok) return;
      if (statusRes.is_active) {
        clearInterval(timer);
        setPendingOrderId(null);
        setFeedback({
          type: 'success',
          message: isEn
            ? 'Payment confirmed! Subscription activated & invoice sent to your email.'
            : 'پرداخت آنی تایید شد! اشتراک شما فعال گردید و فاکتور به ایمیلتان ارسال شد.',
        });
        setTimeout(() => {
          onSuccess();
          onClose();
        }, 1800);
      } else if (statusRes.payment_status === 'failed' || statusRes.payment_status === 'expired') {
        clearInterval(timer);
        setPendingOrderId(null);
        setFeedback({
          type: 'error',
          message: isEn
            ? 'Invoice expired or failed. Please create a new payment link.'
            : 'فاکتور منقضی یا ناموفق شد. لطفاً مجدداً لینک پرداخت بسازید.',
        });
      }
    }, 3000);

    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [isOpen, pendingOrderId, isEn, onSuccess, onClose]);

  if (!isOpen || !plan) return null;

  const botAddonUsdt = plan.bot_addon_price_usdt || 15;
  const totalUsdt = plan.base_price_usdt + botAddonUsdt;
  const totalToman = (plan.base_price_toman || 0) + (plan.bot_addon_price_toman || 0);
  const installmentToman = Math.ceil(totalToman / 4);
  const planTitle = isEn ? (plan as any).title_en || PLAN_TITLES_EN[plan.code] || plan.title_fa : plan.title_fa;

  const handleSnappPayCheckout = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleanedMobile = snappPayMobile.replace(/[\s\-()]+/g, '');
    if (!/^(?:\+?98|0)?9\d{9}$/.test(cleanedMobile)) {
      setFeedback({
        type: 'error',
        message: isEn
          ? 'Please enter a valid Iranian mobile number registered with SnappPay (e.g. 09123456789).'
          : 'لطفاً شماره موبایل معتبر ثبت‌شده در اسنپ‌پی وارد کنید (مثال: 09123456789).',
      });
      return;
    }

    setIsSubmitting(true);
    setFeedback(null);

    const res = await PricingService.createSnappPayCheckout({
      plan_code: plan.code,
      has_bot_addon: true,
      mobile: cleanedMobile,
      payment_mode: snappPayMode,
    });

    setIsSubmitting(false);
    if (res.success && res.payment_url && res.order_id) {
      setInvoiceUrl(res.payment_url);
      setPendingOrderId(res.order_id);
      setFeedback({
        type: 'success',
        message: isEn
          ? 'SnappPay gateway session created! Redirecting to complete your payment...'
          : 'درگاه پرداخت اسنپ‌پی آماده شد! در حال انتقال به صفحه پرداخت...',
      });
      window.open(res.payment_url, '_blank', 'noopener,noreferrer');
    } else {
      setFeedback({
        type: 'error',
        message: res.message || (isEn ? 'Failed to connect to SnappPay gateway.' : 'خطا در اتصال به درگاه اسنپ‌پی.'),
      });
    }
  };

  const handleInstantCryptoCheckout = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setFeedback(null);

    const res = await PricingService.createCryptoInvoice({
      plan_code: plan.code,
      has_bot_addon: true,
      pay_currency: payCurrency,
    });

    setIsSubmitting(false);
    if (res.success && res.payment_url && res.order_id) {
      setInvoiceUrl(res.payment_url);
      setPendingOrderId(res.order_id);
      setFeedback({
        type: 'success',
        message: isEn
          ? 'Instant invoice ready! Complete payment in the opened window — activation is automatic.'
          : 'فاکتور آنی صادر شد! پس از پرداخت در صفحه درگاه، اشتراک شما به‌صورت خودکار فعال می‌شود.',
      });
      window.open(res.payment_url, '_blank', 'noopener,noreferrer');
    } else {
      setFeedback({
        type: 'error',
        message: res.message || (isEn ? 'Failed to create instant invoice.' : 'خطا در ایجاد فاکتور آنی.'),
      });
    }
  };

  const handleStorePurchase = async (overrideStore?: 'bazaar' | 'myket') => {
    const targetStore: 'bazaar' | 'myket' = overrideStore || (isBazaar ? 'bazaar' : 'myket');
    const targetIsBazaar = targetStore === 'bazaar';
    if (isApk) {
      const dispatched = PricingService.triggerNativePurchase(plan.code, true);
      if (dispatched) {
        setFeedback({ type: 'success', message: targetIsBazaar ? t('modal.bazaarOpening') : t('modal.myketOpening') });
        return;
      }
      // Native bridge missing/failed: fall back to the store's OWN payment
      // gateway URL so the user is never left with a dead error message.
      setFeedback({ type: 'success', message: targetIsBazaar ? t('modal.bazaarOpening') : t('modal.myketOpening') });
    }
    {
      setIsSubmitting(true);
      const res = await PricingService.getStorePurchaseIntent({
        plan_code: plan.code,
        store: targetStore,
        has_bot_addon: true,
      });
      setIsSubmitting(false);

      if (res && res.intent_url) {
        if (res.is_direct_gateway) {
          window.location.href = res.intent_url;
        } else {
          window.open(res.intent_url, '_blank');
          setFeedback({ type: 'success', message: targetIsBazaar ? t('modal.bazaarOpenedTab') : t('modal.myketOpenedTab') });
        }
      } else {
        setFeedback({ type: 'error', message: targetIsBazaar ? t('modal.bazaarLinkError') : t('modal.myketLinkError') });
      }
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4 overflow-y-auto">
      <div className="relative w-full max-w-lg rounded-3xl border border-slate-200 bg-white p-6 shadow-2xl transition-all font-sans my-8">
        {/* Header & Close */}
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2">
            <CreditCard className="h-5 w-5 text-brand-600" />
            <h2 className="text-base font-black text-slate-900">{t('modal.title')}</h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-full p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 transition-colors"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Plan Summary Card */}
        <div className="mt-4 rounded-2xl border border-slate-200/80 bg-slate-50/70 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-600">{planTitle}</span>
            <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-[10px] font-black text-emerald-700 border border-emerald-200">
              {t('modal.durationDays', { days: plan.duration_days })}
            </span>
          </div>
          {!isCompanion && (
            <div className="flex items-baseline justify-between pt-1 border-t border-slate-200/60">
              <span className="text-xs text-slate-500 font-medium">{t('modal.payableAmount')}</span>
              <div className="text-left font-mono" dir="ltr">
                {isBazaarApk ? (
                  <span className="text-lg font-black text-slate-900 font-sans">
                    {liveBazaarPrice ||
                      `${(plan.base_price_toman + (plan.bot_addon_price_toman || 0)).toLocaleString(isEn ? 'en-US' : 'fa-IR')} ${t('common.toman')}`}
                  </span>
                ) : isMyketApk ? (
                  <span className="text-lg font-black text-slate-900 font-sans">
                    {liveMyketPrice ||
                      `${(plan.base_price_toman + (plan.bot_addon_price_toman || 0)).toLocaleString(isEn ? 'en-US' : 'fa-IR')} ${t('common.toman')}`}
                  </span>
                ) : isApk ? (
                  <span className="text-lg font-black text-slate-900 font-sans">
                    {plan.base_price_toman.toLocaleString('en-US')} {t('common.toman')}
                  </span>
                ) : isEn ? (
                  <span className="text-lg font-black text-slate-900">${totalUsdt} USDT</span>
                ) : (
                  <>
                    <span className="text-lg font-black text-slate-900">${totalUsdt} USDT</span>
                    <span className="text-[11px] font-bold text-slate-400 ml-2">
                      ({plan.base_price_toman.toLocaleString('fa-IR')} تومان)
                    </span>
                  </>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Method Toggle (PWA / Web on both domains unlocks all gateways: Crypto + SnappPay + Cafe Bazaar + Myket) */}
        {!isApk && (
          <div className="mt-5 grid grid-cols-2 sm:grid-cols-3 gap-1.5 p-1 rounded-2xl bg-slate-100/80 border border-slate-200/60">
            <button
              type="button"
              onClick={() => { setMethod('crypto'); setFeedback(null); }}
              className={`py-2 px-2 rounded-xl text-[11px] font-black transition-all flex items-center justify-center gap-1.5 cursor-pointer ${
                method === 'crypto'
                  ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-200/80'
                  : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              <img src="/assets/logos/usdt.png" alt="Crypto USDT" className="w-4 h-4 object-contain flex-shrink-0" />
              <span className="truncate">{isEn ? 'Crypto' : 'رمزارز آنی'}</span>
            </button>
            {SNAPPPAY_ENABLED && (
            <button
              type="button"
              onClick={() => { setMethod('snapppay'); setFeedback(null); }}
              className={`py-2 px-2 rounded-xl text-[11px] font-black transition-all flex items-center justify-center gap-1.5 cursor-pointer ${
                method === 'snapppay'
                  ? 'bg-white text-emerald-700 shadow-sm ring-1 ring-emerald-300/80'
                  : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              <span className="inline-flex items-center justify-center w-4 h-4 rounded-md bg-[#00D170] text-white text-[9px] font-black flex-shrink-0">
                S
              </span>
              <span className="truncate">{isEn ? 'SnappPay' : 'اسنپ‌پی'}</span>
            </button>
            )}
            <button
              type="button"
              onClick={() => { setMethod('bazaar'); setFeedback(null); }}
              className={`py-2 px-2 rounded-xl text-[11px] font-black transition-all flex items-center justify-center gap-1.5 cursor-pointer ${
                method === 'bazaar'
                  ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-200/80'
                  : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              <img src="/assets/logos/bazaar.png" alt="Cafe Bazaar" className="w-4 h-4 object-contain flex-shrink-0" />
              <span className="truncate">{isEn ? 'Cafe Bazaar' : 'کافه‌بازار'}</span>
            </button>
            <button
              type="button"
              onClick={() => { setMethod('myket'); setFeedback(null); }}
              className={`py-2 px-2 rounded-xl text-[11px] font-black transition-all flex items-center justify-center gap-1.5 cursor-pointer ${
                method === 'myket'
                  ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-200/80'
                  : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              <img src="/assets/logos/myket.png" alt="Myket" className="w-4 h-4 object-contain flex-shrink-0" />
              <span className="truncate">{isEn ? 'Myket' : 'مایکت'}</span>
            </button>
          </div>
        )}

        {/* Feedback Alert */}
        {feedback && (
          <div
            className={`mt-4 rounded-xl p-3 text-xs font-bold flex items-center gap-2 ${
              feedback.type === 'success'
                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                : 'bg-rose-50 text-rose-700 border border-rose-200'
            }`}
          >
            {feedback.type === 'success' ? (
              <Check className="h-4 w-4 flex-shrink-0" />
            ) : (
              <AlertTriangle className="h-4 w-4 flex-shrink-0" />
            )}
            <span>{feedback.message}</span>
          </div>
        )}

        {/* Method Content (Crypto is strictly forbidden in APK for Myket store compliance) */}
        {!isApk && method === 'crypto' ? (
          <form onSubmit={handleInstantCryptoCheckout} className="mt-5 space-y-4">
            {/* Instant No-KYC Gateway Info Banner */}
            <div className="rounded-2xl border border-emerald-200/80 bg-gradient-to-br from-emerald-50/70 via-white to-brand-50/50 p-3.5 space-y-1.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-emerald-800 text-xs font-black">
                  <img src="/assets/logos/usdt.png" alt="Crypto" className="w-4 h-4 object-contain flex-shrink-0" />
                  <span>
                    {isEn ? 'Instant No-KYC Crypto Gateway' : 'درگاه پرداخت آنی رمزارز (بدون نیاز به احراز هویت)'}
                  </span>
                </div>
                <div className="flex items-center gap-1">
                  {(['usdt', 'btc', 'eth', 'ton', 'trx', 'bnb'] as const).map((sym) => (
                    <img
                      key={sym}
                      src={`/assets/symbols/${sym}.png`}
                      alt={sym.toUpperCase()}
                      className="w-3.5 h-3.5 object-contain rounded-full"
                    />
                  ))}
                </div>
              </div>
              <p className="text-[11px] font-medium text-slate-600 leading-relaxed">
                {isEn
                  ? 'Automatic instant activation, zero manual TxID copy-paste, instant email invoice, and automated 15% affiliate payout.'
                  : 'فعال‌سازی آنی و خودکار بلافاصله پس از پرداخت، بدون نیاز به ثبت دستی TxID، صدور فوری فاکتور ایمیلی و واریز خودکار پورسانت.'}
              </p>
            </div>

            {/* Preferred Coin Selector */}
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700">
                {isEn ? 'Select Payment Currency' : 'انتخاب ارز پرداختی (تمام شبکه‌ها در درگاه پشتیبانی می‌شوند)'}
              </label>
              <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                {(['USDT', 'TRX', 'TON', 'BTC', 'ETH', 'BNB'] as const).map((coin) => (
                  <button
                    key={coin}
                    type="button"
                    onClick={() => setPayCurrency(coin)}
                    className={`py-2 px-2 rounded-xl border text-center transition-all cursor-pointer flex flex-col items-center justify-center gap-1 ${
                      payCurrency === coin
                        ? 'border-brand-500 bg-brand-50/70 text-brand-900 ring-1 ring-brand-500/20'
                        : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    <img
                      src={`/assets/symbols/${coin.toLowerCase()}.png`}
                      alt={coin}
                      className="w-4 h-4 object-contain"
                    />
                    <div className="text-[11px] font-black font-mono leading-none">{coin}</div>
                  </button>
                ))}
              </div>
            </div>

            {/* Active Invoice Link & Live Polling Indicator */}
            {invoiceUrl && (
              <div className="rounded-2xl border border-brand-200 bg-brand-50/60 p-3.5 space-y-2.5">
                <div className="flex items-center justify-between text-xs font-bold text-brand-900">
                  <span>
                    {isEn ? 'Waiting for instant confirmation...' : 'در انتظار تایید آنی تراکنش از درگاه...'}
                  </span>
                  <span className="h-2.5 w-2.5 rounded-full bg-brand-600 animate-ping" />
                </div>
                <a
                  href={invoiceUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-brand-600 hover:bg-brand-500 py-2.5 text-xs font-black text-white shadow-sm transition-all"
                >
                  <span>{isEn ? 'Open Payment Page' : 'باز کردن صفحه پرداخت درگاه'}</span>
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            )}

            {/* Submit Button */}
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-xl bg-gradient-to-r from-emerald-600 to-emerald-700 hover:from-emerald-500 hover:to-emerald-600 py-3 text-xs font-black text-white shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-50 cursor-pointer"
            >
              {isSubmitting ? (
                <span>{isEn ? 'Creating Instant Invoice...' : 'در حال صدور فاکتور آنی...'}</span>
              ) : (
                <>
                  <ShieldCheck className="h-4 w-4" />
                  <span>
                    {invoiceUrl
                      ? (isEn ? 'Generate New Payment Link' : 'صدور مجدد لینک پرداخت آنی')
                      : (isEn ? 'Pay Instantly & Auto-Activate' : 'پرداخت آنی و فعال‌سازی خودکار')}
                  </span>
                  <ExternalLink className="h-3.5 w-3.5" />
                </>
              )}
            </button>
          </form>
        ) : SNAPPPAY_ENABLED && !isApk && method === 'snapppay' ? (
          <form onSubmit={handleSnappPayCheckout} className="mt-5 space-y-4">
            <div className="rounded-2xl border border-emerald-200/80 bg-gradient-to-br from-emerald-50/80 via-white to-teal-50/40 p-3.5 space-y-1.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-emerald-900 text-xs font-black">
                  <span className="inline-flex items-center justify-center w-5 h-5 rounded-md bg-[#00D170] text-white text-[10px] font-black">
                    S
                  </span>
                  <span>
                    {isEn ? 'SnappPay Official Gateway & 4-Installment BNPL' : 'درگاه رسمی اسنپ‌پی (پرداخت ۴ قسطه + نقدی)'}
                  </span>
                </div>
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-black text-emerald-800">
                  {isEn ? '0% BNPL' : 'بدون کارمزد'}
                </span>
              </div>
              <p className="text-[11px] font-medium text-slate-600 leading-relaxed">
                {isEn
                  ? 'Pay in 4 equal monthly installments (first quarter today) or pay the full Toman amount directly through SnappPay.'
                  : 'امکان پرداخت اشتراک نرم‌افزاری در ۴ قسط مساوی ماهانه (بدون سود و ضامن) یا پرداخت نقدی یک‌جا از طریق درگاه رسمی اسنپ‌پی.'}
              </p>
            </div>

            {/* SnappPay Sub-Mode Toggle: 4 Installments vs Direct Gateway */}
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setSnappPayMode('installment_4')}
                className={`p-3 rounded-2xl border text-start transition-all cursor-pointer space-y-1 ${
                  snappPayMode === 'installment_4'
                    ? 'border-[#00D170] bg-emerald-50/70 ring-1 ring-[#00D170]/30'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <div className="text-xs font-black text-slate-900">
                  {isEn ? '4 Monthly Installments' : 'پرداخت ۴ قسطه اسنپ‌پی'}
                </div>
                <div className="text-[11px] font-bold text-emerald-700 font-mono">
                  {installmentToman.toLocaleString(isEn ? 'en-US' : 'fa-IR')} {isEn ? 'Toman / mo' : 'تومان / قسط'}
                </div>
                <div className="text-[10px] text-slate-500">
                  {isEn ? '1st quarter today, 3 monthly' : '۱ قسط امروز + ۳ قسط ماهانه'}
                </div>
              </button>

              <button
                type="button"
                onClick={() => setSnappPayMode('direct')}
                className={`p-3 rounded-2xl border text-start transition-all cursor-pointer space-y-1 ${
                  snappPayMode === 'direct'
                    ? 'border-[#00D170] bg-emerald-50/70 ring-1 ring-[#00D170]/30'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <div className="text-xs font-black text-slate-900">
                  {isEn ? 'SnappPay Direct Gateway' : 'درگاه مستقیم اسنپ‌پی (نقدی)'}
                </div>
                <div className="text-[11px] font-bold text-slate-700 font-mono">
                  {totalToman.toLocaleString(isEn ? 'en-US' : 'fa-IR')} {isEn ? 'Toman' : 'تومان'}
                </div>
                <div className="text-[10px] text-slate-500">
                  {isEn ? 'Single full payment' : 'تسویه یک‌جا و آنی'}
                </div>
              </button>
            </div>

            {/* Mobile input required by SnappPay API */}
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700">
                {isEn ? 'SnappPay Account Mobile Number' : 'شماره موبایل حساب اسنپ‌پی شما'}
              </label>
              <input
                type="tel"
                dir="ltr"
                value={snappPayMobile}
                onChange={(e) => setSnappPayMobile(e.target.value)}
                placeholder="09123456789"
                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-mono text-slate-900 focus:border-[#00D170] focus:outline-none focus:ring-2 focus:ring-[#00D170]/20"
                required
              />
            </div>

            {snappPayConfigured === false && (
              <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-3 text-[11px] text-amber-900 space-y-1 leading-relaxed">
                <div className="font-black">
                  {isEn
                    ? 'Merchant Activation Required (portal.snapppay.ir)'
                    : 'در انتظار تکمیل پذیرندگی و کلیدهای رسمی اسنپ‌پی'}
                </div>
                <p>
                  {isEn
                    ? 'The SnappPay REST extension (OAuth2, Eligibility, Token, Verify & Settle) is ready. Set SNAPPPAY_CLIENT_ID, SNAPPPAY_CLIENT_SECRET, SNAPPPAY_USERNAME, and SNAPPPAY_PASSWORD after merchant approval on '
                    : 'ماژول رسمی اسنپ‌پی (OAuth2، استعلام، توکن، Verify و Settle) آماده است. پس از تایید اینماد و دریافت کلیدهای پذیرنده از '}
                  <a
                    href={snappPayPortalUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="underline font-bold"
                  >
                    portal.snapppay.ir
                  </a>
                  {isEn ? ' to enable live transactions.' : '، متغیرهای SNAPPPAY_* را در سرور تنظیم کنید.'}
                </p>
              </div>
            )}

            <button
              type="submit"
              disabled={isSubmitting || snappPayConfigured === false}
              className="w-full rounded-xl bg-[#00A859] hover:bg-[#00944e] py-3 text-xs font-black text-white shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-50 cursor-pointer"
            >
              <ShieldCheck className="h-4 w-4" />
              <span>
                {isSubmitting
                  ? (isEn ? 'Connecting to SnappPay...' : 'در حال اتصال به درگاه اسنپ‌پی...')
                  : snappPayMode === 'installment_4'
                    ? (isEn
                        ? `Pay 1st Installment (${installmentToman.toLocaleString('en-US')} Toman) via SnappPay`
                        : `پرداخت قسط اول (${installmentToman.toLocaleString('fa-IR')} تومان) با اسنپ‌پی`)
                    : (isEn
                        ? `Pay ${totalToman.toLocaleString('en-US')} Toman via SnappPay`
                        : `پرداخت نقدی ${totalToman.toLocaleString('fa-IR')} تومان با اسنپ‌پی`)}
              </span>
              <ExternalLink className="h-3.5 w-3.5" />
            </button>
          </form>
        ) : isCompanion ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 space-y-2">
              <div className="flex items-center gap-2 text-slate-900 font-bold text-xs">
                <Smartphone className="h-4 w-4 text-brand-600" />
                <span>{t('modal.companionTitle')}</span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                {t('modal.companionDesc')}
              </p>
            </div>
          </div>
        ) : (
          (() => {
            const activeStore: 'bazaar' | 'myket' = isApk ? (isBazaar ? 'bazaar' : 'myket') : (method === 'bazaar' ? 'bazaar' : 'myket');
            const activeIsBazaar = activeStore === 'bazaar';
            return (
              <div className="mt-5 space-y-4">
                <div className="rounded-2xl border border-brand-100 bg-brand-50/50 p-4 space-y-2">
                  <div className="flex items-center gap-2 text-brand-900 font-bold text-xs">
                    <img
                      src={activeIsBazaar ? '/assets/logos/bazaar.png' : '/assets/logos/myket.png'}
                      alt={activeIsBazaar ? 'Cafe Bazaar' : 'Myket'}
                      className="h-5 w-5 object-contain"
                    />
                    <span>{activeIsBazaar ? t('modal.bazaarTitle') : t('modal.myketTitle')}</span>
                  </div>
                  <p className="text-xs text-slate-600 leading-relaxed">
                    {activeIsBazaar
                      ? t('modal.bazaarDesc', {
                          amount: isBazaarApk
                            ? (plan.base_price_toman + (plan.bot_addon_price_toman || 0)).toLocaleString(
                                isEn ? 'en-US' : 'fa-IR'
                              )
                            : plan.base_price_toman.toLocaleString('en-US'),
                        })
                      : t('modal.myketDesc', {
                          amount: isMyketApk
                            ? (plan.base_price_toman + (plan.bot_addon_price_toman || 0)).toLocaleString(
                                isEn ? 'en-US' : 'fa-IR'
                              )
                            : plan.base_price_toman.toLocaleString('en-US'),
                        })}
                  </p>
                  {isBazaarApk && liveBazaarPrice && (
                    <p className="text-[11px] font-bold text-brand-800">
                      {isEn
                        ? `Live Cafe Bazaar Store Price: ${liveBazaarPrice}`
                        : `قیمت لحظه‌ای ثبت‌شده در کافه‌بازار: ${liveBazaarPrice}`}
                    </p>
                  )}
                  {isMyketApk && liveMyketPrice && (
                    <p className="text-[11px] font-bold text-brand-800">
                      {isEn
                        ? `Live Myket Store Price: ${liveMyketPrice}`
                        : `قیمت لحظه‌ای ثبت‌شده در مایکت: ${liveMyketPrice}`}
                    </p>
                  )}
                </div>

                {(isBazaarApk || isMyketApk) && (
                  <div className="rounded-xl border border-amber-200/80 bg-amber-50/70 p-3 text-[11px] font-medium text-amber-900 leading-relaxed">
                    {isEn
                      ? 'Digital Subscription & Risk Disclosure: This purchase grants access to analytical and software automation tools only. No profits are guaranteed, and all trading risk rests solely with the user.'
                      : 'سلب مسئولیت ریسک و اشتراک دیجیتال: این پرداخت صرفاً بابت اشتراک دیجیتال ابزارهای تحلیلی و اتوماسیون نرم‌افزاری است. هیچ‌گونه تضمین سود وجود ندارد و مسئولیت کامل ریسک معاملات با کاربر است.'}
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => handleStorePurchase(activeStore)}
                  disabled={isSubmitting}
                  className="w-full rounded-xl bg-brand-600 hover:bg-brand-500 py-3 text-xs font-black text-white shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-50 cursor-pointer"
                >
                  <CreditCard className="h-4 w-4" />
                  <span>
                    {isApk
                      ? (activeIsBazaar ? t('modal.bazaarBtnApk') : t('modal.myketBtnApk'))
                      : (activeIsBazaar ? t('modal.bazaarBtnWeb') : t('modal.myketBtnWeb'))}
                  </span>
                  <ExternalLink className="h-3.5 w-3.5" />
                </button>
              </div>
            );
          })()
        )}
      </div>
    </div>
  );
};
