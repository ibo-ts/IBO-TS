import React, { useState } from 'react';
import {
  X,
  Copy,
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
  wallets,
  onSuccess,
}) => {
  const { locale, t } = useI18n();
  const isEn = locale === 'en';
  const isApk = PricingService.isMyketApp();
  const market = PricingService.getMarket();
  const isBazaar = market === 'bazaar';
  const isCompanion = PricingService.isCompanionOnlyStore();
  const [method, setMethod] = useState<'crypto' | 'store'>(isApk ? 'store' : 'crypto');
  const [network, setNetwork] = useState<'USDT_TRC20' | 'USDT_BEP20' | 'USDT_TON'>('USDT_TRC20');
  const [txHash, setTxHash] = useState('');
  const [isCopied, setIsCopied] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // If in APK, enforce store method strictly
  React.useEffect(() => {
    if (isApk && method !== 'store') {
      setMethod('store');
    }
  }, [isApk, method]);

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

  if (!isOpen || !plan) return null;

  const botAddonUsdt = plan.bot_addon_price_usdt || 15;
  const totalUsdt = plan.base_price_usdt + botAddonUsdt;
  const currentWallet = wallets[network] || t('modal.fetchingWallet');
  const planTitle = isEn ? (plan as any).title_en || PLAN_TITLES_EN[plan.code] || plan.title_fa : plan.title_fa;

  const handleCopyWallet = () => {
    if (currentWallet && navigator.clipboard) {
      navigator.clipboard.writeText(currentWallet);
      setIsCopied(true);
      setTimeout(() => setIsCopied(false), 2000);
    }
  };

  const handleCryptoSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!txHash.trim() || txHash.trim().length < 16) {
      setFeedback({ type: 'error', message: t('modal.txidRequired') });
      return;
    }

    setIsSubmitting(true);
    setFeedback(null);

    const res = await PricingService.verifyCryptoPayment({
      plan_code: plan.code,
      network: network,
      tx_hash: txHash,
      has_bot_addon: true,
    });

    setIsSubmitting(false);
    if (res.success) {
      setFeedback({ type: 'success', message: res.message });
      setTimeout(() => {
        onSuccess();
        onClose();
      }, 2500);
    } else {
      setFeedback({ type: 'error', message: res.message });
    }
  };

  const handleStorePurchase = async () => {
    if (isApk) {
      const dispatched = PricingService.triggerNativePurchase(plan.code, true);
      if (dispatched) {
        setFeedback({ type: 'success', message: isBazaar ? t('modal.bazaarOpening') : t('modal.myketOpening') });
      } else {
        setFeedback({ type: 'error', message: isBazaar ? t('modal.bazaarError') : t('modal.myketError') });
      }
    } else {
      setIsSubmitting(true);
      const res = await PricingService.getStorePurchaseIntent({
        plan_code: plan.code,
        store: isBazaar ? 'bazaar' : 'myket',
        has_bot_addon: true,
      });
      setIsSubmitting(false);

      if (res && res.intent_url) {
        if (res.is_direct_gateway) {
          window.location.href = res.intent_url;
        } else {
          window.open(res.intent_url, '_blank');
          setFeedback({ type: 'success', message: isBazaar ? t('modal.bazaarOpenedTab') : t('modal.myketOpenedTab') });
        }
      } else {
        setFeedback({ type: 'error', message: isBazaar ? t('modal.bazaarLinkError') : t('modal.myketLinkError') });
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
                {isApk ? (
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

        {/* Method Toggle (Only shown in web / non-APK mode; strictly hidden in APK for Myket store policy) */}
        {!isApk && (
          <div className="mt-5 grid grid-cols-2 gap-2 p-1 rounded-2xl bg-slate-100/80 border border-slate-200/60">
            <button
              type="button"
              onClick={() => setMethod('crypto')}
              className={`py-2 px-3 rounded-xl text-xs font-black transition-all flex items-center justify-center gap-1.5 ${
                method === 'crypto'
                  ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-200/80'
                  : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              <span>{t('modal.cryptoTab')}</span>
            </button>
            <button
              type="button"
              onClick={() => setMethod('store')}
              className={`py-2 px-3 rounded-xl text-xs font-black transition-all flex items-center justify-center gap-1.5 ${
                method === 'store'
                  ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-200/80'
                  : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              <span>{t('modal.storeTab')}</span>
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
          <form onSubmit={handleCryptoSubmit} className="mt-5 space-y-4">
            {/* Network Selector */}
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700">{t('modal.selectNetwork')}</label>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { id: 'USDT_TRC20', label: 'TRON (TRC20)', fee: t('modal.networkTronFee') },
                  { id: 'USDT_BEP20', label: 'BNB (BEP20)', fee: t('modal.networkBscFee') },
                  { id: 'USDT_TON', label: 'TON (USDT)', fee: t('modal.networkTonFee') },
                ].map((net) => (
                  <button
                    key={net.id}
                    type="button"
                    onClick={() => setNetwork(net.id as any)}
                    className={`p-2.5 rounded-xl border text-center transition-all ${
                      network === net.id
                        ? 'border-brand-500 bg-brand-50/50 text-brand-900 ring-1 ring-brand-500/20'
                        : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    <div className="text-[11px] font-black font-mono">{net.label}</div>
                    <div className="text-[9px] text-slate-400 mt-0.5">{net.fee}</div>
                  </button>
                ))}
              </div>
            </div>

            {/* Deposit Address Box */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <label className="text-xs font-bold text-slate-700">{t('modal.depositAddress')}</label>
                <span className="text-[10px] text-slate-400 font-mono">
                  {t('modal.depositExact', { amount: totalUsdt })}
                </span>
              </div>
              <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 p-2.5">
                <span className="flex-1 font-mono text-[11px] font-bold text-slate-800 break-all select-all" dir="ltr">
                  {currentWallet}
                </span>
                <button
                  type="button"
                  onClick={handleCopyWallet}
                  className="flex items-center gap-1 rounded-lg bg-white border border-slate-200 px-2.5 py-1.5 text-[11px] font-bold text-slate-700 shadow-sm hover:bg-slate-50 flex-shrink-0 transition-colors"
                >
                  {isCopied ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-600" />
                      <span className="text-emerald-600">{t('modal.copied')}</span>
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5 text-slate-500" />
                      <span>{t('modal.copy')}</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* TxID Input */}
            <div className="space-y-1.5">
              <label className="text-xs font-bold text-slate-700">
                {t('modal.txidLabel')}
              </label>
              <input
                type="text"
                dir="ltr"
                placeholder={t('modal.txidPlaceholder')}
                value={txHash}
                onChange={(e) => setTxHash(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-mono font-medium text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-xl bg-gradient-to-r from-emerald-600 to-emerald-700 hover:from-emerald-500 hover:to-emerald-600 py-3 text-xs font-black text-white shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-50"
            >
              {isSubmitting ? (
                <span>{t('modal.verifying')}</span>
              ) : (
                <>
                  <ShieldCheck className="h-4 w-4" />
                  <span>{t('modal.verifyBtn')}</span>
                </>
              )}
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
          <div className="mt-5 space-y-4">
            <div className="rounded-2xl border border-sky-100 bg-sky-50/50 p-4 space-y-2">
              <div className="flex items-center gap-2 text-sky-900 font-bold text-xs">
                <Smartphone className="h-4 w-4 text-sky-600" />
                <span>{isBazaar ? t('modal.bazaarTitle') : t('modal.myketTitle')}</span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                {isBazaar
                  ? t('modal.bazaarDesc', { amount: plan.base_price_toman.toLocaleString('en-US') })
                  : t('modal.myketDesc', { amount: plan.base_price_toman.toLocaleString('en-US') })}
              </p>
            </div>

            <button
              type="button"
              onClick={handleStorePurchase}
              disabled={isSubmitting}
              className="w-full rounded-xl bg-brand-600 hover:bg-brand-500 py-3 text-xs font-black text-white shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-50"
            >
              <CreditCard className="h-4 w-4" />
              <span>
                {isApk
                  ? (isBazaar ? t('modal.bazaarBtnApk') : t('modal.myketBtnApk'))
                  : (isBazaar ? t('modal.bazaarBtnWeb') : t('modal.myketBtnWeb'))}
              </span>
              <ExternalLink className="h-3.5 w-3.5" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
