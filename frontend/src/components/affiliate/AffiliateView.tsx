import React, { useState, useEffect, useMemo } from 'react';
import { useI18n } from '../../i18n';
import { AffiliateService, AffiliateInfo, AffiliatePublicInfo } from '../../services/affiliate';
import { dispatchToast } from '../../services/toast';
import {
  ArrowRight,
  Wallet,
  Sparkles,
  Trophy,
  Copy,
  Check,
  Gem,
  ShieldCheck,
  LogIn,
  ExternalLink,
  HelpCircle,
  TrendingUp,
  Activity
} from '../common/TailwindIcons';

interface AffiliateViewProps {
  onBackToDashboard: () => void;
  onOpenAuth: () => void;
  isLoggedIn?: boolean;
}

export const AffiliateView: React.FC<AffiliateViewProps> = ({
  onBackToDashboard,
  onOpenAuth,
  isLoggedIn = false,
}) => {
  const { locale, t } = useI18n();
  const isEn = locale === 'en';

  const [affiliateInfo, setAffiliateInfo] = useState<AffiliateInfo | null>(null);
  const [publicInfo, setPublicInfo] = useState<AffiliatePublicInfo | null>(null);
  const [, setLoading] = useState(true);

  // Wallet form state
  const [walletAddress, setWalletAddress] = useState('');
  const [walletCurrency, setWalletCurrency] = useState('USDT');
  const [walletNetwork, setWalletNetwork] = useState('TRC20');
  const [isEditingWallet, setIsEditingWallet] = useState(false);
  const [isSavingWallet, setIsSavingWallet] = useState(false);

  // Calculator state
  const [calcSalesVolume, setCalcSalesVolume] = useState<number>(100);

  // Copy state
  const [copiedLink, setCopiedLink] = useState<'com' | 'ir' | 'code' | null>(null);

  // Fetch data
  const loadData = async () => {
    try {
      const pub = await AffiliateService.getPublicInfo();
      setPublicInfo(pub);

      if (isLoggedIn) {
        const me = await AffiliateService.getAffiliateInfo();
        if (me) {
          setAffiliateInfo(me);
          if (me.wallet) {
            setWalletAddress(me.wallet.address);
            setWalletCurrency(me.wallet.currency || 'USDT');
            setWalletNetwork(me.wallet.network || 'TRC20');
          } else {
            setIsEditingWallet(true);
          }
        }
      }
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [isLoggedIn]);

  // Handle wallet save
  const handleSaveWallet = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!walletAddress.trim()) {
      dispatchToast(
        isEn ? 'Please enter a valid crypto wallet address.' : 'لطفاً آدرس کیف پول معتبر وارد فرمایید.',
        'warning'
      );
      return;
    }

    setIsSavingWallet(true);
    const res = await AffiliateService.updatePayoutWallet(
      walletAddress.trim(),
      walletCurrency,
      walletNetwork
    );
    setIsSavingWallet(false);

    if (res.success) {
      dispatchToast(
        isEn
          ? 'Crypto payout wallet saved successfully.'
          : 'کیف پول واریز پورسانت با موفقیت ثبت و ذخیره شد.',
        'success'
      );
      setIsEditingWallet(false);
      loadData();
    } else {
      dispatchToast(
        res.message || (isEn ? 'Failed to save wallet address.' : 'خطا در ثبت آدرس کیف پول.'),
        'error'
      );
    }
  };

  // Copy helper
  const handleCopy = (text: string, type: 'com' | 'ir' | 'code') => {
    if (!text) return;
    navigator.clipboard.writeText(text);
    setCopiedLink(type);
    dispatchToast(
      isEn ? 'Link copied to clipboard.' : 'لینک اختصاصی شما در کلیپ‌بورد کپی شد.',
      'success'
    );
    setTimeout(() => setCopiedLink(null), 2500);
  };

  const referralCode = affiliateInfo?.referral_code || 'IBO-PARTNER';
  const referralLinkCom = affiliateInfo?.referral_link_com || `https://ibo-ts.com/?ref=${referralCode}`;
  const referralLinkIr = affiliateInfo?.referral_link_ir || `https://ibo-ts.ir/?ref=${referralCode}`;

  // 15% calculator
  const commissionRate = affiliateInfo?.commission_rate_pct ?? publicInfo?.commission_rate_pct ?? 15;
  const calculatedEarnings = useMemo(() => {
    return (calcSalesVolume * commissionRate) / 100;
  }, [calcSalesVolume, commissionRate]);

  return (
    <div className="space-y-8 font-sans">
      {/* ── Top Navigation & Strict Canary Yellow Back Button ── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200/90 pb-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap mb-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200/80 px-3 py-0.5 text-xs font-black text-emerald-700 shadow-sm">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
              </span>
              <span>{isEn ? '15% Instant Crypto Payout' : 'پورسانت آنی 15% به کیف پول کریپتو'}</span>
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-blue-50 border border-blue-200/80 px-2.5 py-0.5 text-[11px] font-bold text-blue-700">
              <Sparkles className="h-3 w-3 text-blue-600" />
              <span>{isEn ? 'Zero Subscription Required' : 'بدون نیاز به خرید اشتراک'}</span>
            </span>
          </div>
          <h1 className="text-xl sm:text-2xl font-black text-slate-900 tracking-tight">
            {isEn ? 'Affiliate Partner Desk & Instant Crypto Payouts' : 'میز کار همکاری در فروش و دریافت پورسانت آنی'}
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {isEn
              ? 'Earn direct 15% commissions in USDT/Crypto on every referred subscriber with zero subscription barrier.'
              : 'کسب درآمد دلاری با معرفی تریدرها — بدون نیاز به خرید اشتراک، تسویه خودکار و آنی به کیف پول کریپتو.'}
          </p>
        </div>

        {/* STRICT INVARIANT: Canary Yellow Back Button — The ONLY yellow button on this screen */}
        <button
          onClick={onBackToDashboard}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-4 py-2 text-xs font-black shadow-md border border-yellow-500/30 transition-all hover:scale-[1.02] active:scale-[0.98]"
        >
          <span>{isEn ? 'Back to Dashboard' : 'بازگشت به داشبورد'}</span>
          <ArrowRight className={`h-4 w-4 ${isEn ? '' : 'rotate-180'}`} />
        </button>
      </div>

      {/* ── Hero Dark Glassmorphism Banner ── */}
      <div className="rounded-3xl border border-emerald-500/30 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 text-white p-6 sm:p-8 shadow-2xl relative overflow-hidden">
        <div className="relative z-10 space-y-4 max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full bg-emerald-500/20 border border-emerald-400/40 px-3.5 py-1 text-xs font-black text-emerald-300 backdrop-blur-md">
            <Gem className="h-4 w-4 text-emerald-400" />
            <span>{isEn ? 'Official IBO-TS Partnership Network' : 'شبکه رسمی همکاران تجاری IBO-TS'}</span>
          </div>

          <h2 className="text-2xl sm:text-3xl font-black text-white tracking-tight leading-snug">
            {isEn
              ? '15% Instant Crypto Affiliate Commission'
              : 'همکاری در فروش و دریافت 15% پورسانت آنی به کیف پول کریپتو'}
          </h2>

          <div className="rounded-2xl border border-emerald-500/30 bg-emerald-950/40 backdrop-blur-md p-4 text-xs font-semibold text-emerald-200/90 leading-relaxed space-y-1">
            <p className="font-black text-white text-sm flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <span>
                {isEn
                  ? 'No subscription purchase needed; 100% free with just a simple login.'
                  : 'برای همکاری با ما حتی نیاز به خرید اشتراک ندارید و فقط با یک لاگین ساده فعال می‌شود.'}
              </span>
            </p>
            <p className="text-[11px] text-emerald-300/80">
              {isEn
                ? 'Anyone can register for free, share their referral link, and receive verified crypto payouts directly to their private wallet on every qualifying payment.'
                : 'هر کاربر بدون پرداخت هیچ هزینه‌ای می‌تواند لینک اختصاصی خود را دریافت کرده و به محض خرید کاربران معرفی‌شده، پورسانت نقدی دریافت نماید.'}
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-3 flex items-center gap-3">
              <div className="h-9 w-9 rounded-xl bg-emerald-500/20 flex items-center justify-center text-emerald-400 border border-emerald-500/30">
                <span className="font-mono font-black text-sm">15%</span>
              </div>
              <div>
                <div className="text-xs font-bold text-white">
                  {isEn ? 'Direct Commission' : 'پورسانت مستقیم'}
                </div>
                <div className="text-[10px] text-slate-400">
                  {isEn ? 'From all tier upgrades' : 'از تمامی پلن‌های اشتراک'}
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-3 flex items-center gap-3">
              <div className="h-9 w-9 rounded-xl bg-blue-500/20 flex items-center justify-center text-blue-400 border border-blue-500/30">
                <Wallet className="h-4 w-4" />
              </div>
              <div>
                <div className="text-xs font-bold text-white">
                  {isEn ? 'Crypto Payouts' : 'تسویه به کیف پول'}
                </div>
                <div className="text-[10px] text-slate-400">USDT, TON, TRX, BTC</div>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-3 flex items-center gap-3">
              <div className="h-9 w-9 rounded-xl bg-purple-500/20 flex items-center justify-center text-purple-400 border border-purple-500/30">
                <Activity className="h-4 w-4" />
              </div>
              <div>
                <div className="text-xs font-bold text-white">
                  {isEn ? 'Real-Time Tracking' : 'آمار و گزارش لحظه‌ای'}
                </div>
                <div className="text-[10px] text-slate-400">
                  {isEn ? 'Zero click loss' : 'شمارش دقیق ارجاعات'}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Ambient background blur */}
        <div className="absolute -top-24 -right-24 w-80 h-80 bg-emerald-500/15 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -left-24 w-80 h-80 bg-blue-500/15 rounded-full blur-3xl pointer-events-none" />
      </div>

      {/* ── 4 KPI Stats Cards ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: Total Referrals */}
        <div className="rounded-3xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50 to-white p-5 shadow-sm space-y-1">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-700">
              {isEn ? 'Total Referrals' : 'کل کاربران معرفی‌شده'}
            </span>
            <div className="p-2 rounded-2xl bg-blue-50 text-blue-600 border border-blue-100">
              <Trophy className="h-4 w-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-slate-900 font-mono" dir="ltr">
            {isLoggedIn ? (affiliateInfo?.total_referrals ?? 0).toLocaleString() : '0'}
          </div>
          <div className="text-[10px] font-semibold text-slate-500">
            {isEn ? 'Active registrations' : 'ثبت‌نام‌های تاییدشده'}
          </div>
        </div>

        {/* Card 2: Paid Conversions */}
        <div className="rounded-3xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50 to-white p-5 shadow-sm space-y-1">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-700">
              {isEn ? 'Paid Upgrades' : 'خریدهای اشتراک موفق'}
            </span>
            <div className="p-2 rounded-2xl bg-emerald-50 text-emerald-600 border border-emerald-100">
              <Gem className="h-4 w-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-emerald-600 font-mono" dir="ltr">
            {isLoggedIn ? (affiliateInfo?.paid_referrals ?? 0).toLocaleString() : '0'}
          </div>
          <div className="text-[10px] font-semibold text-slate-500">
            {isEn ? 'Eligible for 15% payout' : 'شامل پورسانت آنی 15%'}
          </div>
        </div>

        {/* Card 3: Total Earnings */}
        <div className="rounded-3xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50 to-white p-5 shadow-sm space-y-1">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-700">
              {isEn ? 'Cumulative Commission' : 'مجموع پورسانت واریزشده'}
            </span>
            <div className="p-2 rounded-2xl bg-emerald-50 text-emerald-600 border border-emerald-100">
              <TrendingUp className="h-4 w-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-emerald-700 font-mono" dir="ltr">
            {isLoggedIn
              ? `$${(affiliateInfo?.total_earnings_usdt ?? 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}`
              : '$0.00'}
          </div>
          <div className="text-[10px] font-semibold text-slate-500">USDT / Crypto Payout</div>
        </div>

        {/* Card 4: Wallet Status */}
        <div className="rounded-3xl border border-slate-200/90 bg-gradient-to-br from-white via-slate-50 to-white p-5 shadow-sm space-y-1">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-black text-slate-700">
              {isEn ? 'Payout Wallet' : 'وضعیت کیف پول واریز'}
            </span>
            <div className="p-2 rounded-2xl bg-purple-50 text-purple-600 border border-purple-100">
              <Wallet className="h-4 w-4" />
            </div>
          </div>
          <div className="text-base font-black text-slate-900 truncate">
            {isLoggedIn && affiliateInfo?.wallet ? (
              <span className="text-emerald-600 flex items-center gap-1">
                <Check className="h-4 w-4" />
                <span>{affiliateInfo.wallet.network} ({affiliateInfo.wallet.currency})</span>
              </span>
            ) : (
              <span className="text-slate-400">{isEn ? 'Not Configured' : 'ثبت‌نشده'}</span>
            )}
          </div>
          <div className="text-[10px] font-semibold text-slate-500">
            {isLoggedIn && affiliateInfo?.wallet ? (
              <span className="font-mono">{affiliateInfo.wallet.address.slice(0, 8)}...</span>
            ) : (
              isEn ? 'Set up to receive crypto' : 'جهت تسویه ثبت نمایید'
            )}
          </div>
        </div>
      </div>

      {/* ── Crypto Payout Wallet Setup Card (Post-Login & Onboarding) ── */}
      {isLoggedIn ? (
        <div className="rounded-3xl border border-slate-200/90 bg-white p-6 shadow-sm space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-2xl bg-emerald-50 text-emerald-600 border border-emerald-200 flex items-center justify-center">
                <Wallet className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-black text-slate-900">
                  {isEn ? 'Crypto Payout Wallet Configuration' : 'کیف پول دریافت پورسانت همکاری (Crypto Payout Wallet)'}
                </h3>
                <p className="text-xs text-slate-500">
                  {isEn
                    ? 'Commissions will be transferred directly to this decentralized wallet address.'
                    : 'تمامی پورسانت‌های نقدی به این آدرس کیف پول رمزاری واریز خواهند شد.'}
                </p>
              </div>
            </div>

            {affiliateInfo?.wallet && !isEditingWallet && (
              <button
                onClick={() => setIsEditingWallet(true)}
                className="self-start sm:self-auto rounded-2xl border border-slate-200 bg-slate-50 hover:bg-slate-100 px-4 py-2 text-xs font-black text-slate-700 transition-colors shadow-sm"
              >
                {isEn ? 'Edit Wallet' : 'ویرایش آدرس کیف پول'}
              </button>
            )}
          </div>

          {!affiliateInfo?.wallet && !isEditingWallet ? (
            <div className="rounded-2xl border border-amber-200/80 bg-amber-50/60 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="text-xs text-amber-900">
                <span className="font-black block text-sm">
                  {isEn ? 'Payout wallet is not set up yet!' : 'هنوز کیف پول دریافت پورسانت خود را ثبت نکرده‌اید!'}
                </span>
                <span className="font-medium text-amber-800">
                  {isEn
                    ? 'To automatically receive your 15% instant commissions in USDT, please configure your crypto wallet.'
                    : 'برای واریز آنی پورسانت‌های 15% به حساب شما، لطفاً آدرس کیف پول خود را وارد نمایید.'}
                </span>
              </div>
              <button
                onClick={() => setIsEditingWallet(true)}
                className="rounded-2xl bg-emerald-600 hover:bg-emerald-500 text-white px-5 py-2.5 text-xs font-black shadow-md shadow-emerald-500/20 transition-all self-start sm:self-auto shrink-0"
              >
                {isEn ? 'Set Up Payout Wallet' : 'ثبت آدرس کیف پول'}
              </button>
            </div>
          ) : isEditingWallet ? (
            <form onSubmit={handleSaveWallet} className="space-y-4 max-w-2xl">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-black text-slate-700 mb-1.5">
                    {isEn ? 'Payout Currency / Asset' : 'ارز دریافتی'}
                  </label>
                  <select
                    value={walletCurrency}
                    onChange={(e) => setWalletCurrency(e.target.value)}
                    className="w-full rounded-2xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-bold text-slate-800 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                  >
                    <option value="USDT">USDT (Tether)</option>
                    <option value="TON">TON (Toncoin)</option>
                    <option value="TRX">TRX (TRON)</option>
                    <option value="BTC">BTC (Bitcoin)</option>
                    <option value="ETH">ETH (Ethereum)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-black text-slate-700 mb-1.5">
                    {isEn ? 'Blockchain Network' : 'شبکه بلاک‌چین'}
                  </label>
                  <select
                    value={walletNetwork}
                    onChange={(e) => setWalletNetwork(e.target.value)}
                    className="w-full rounded-2xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-bold text-slate-800 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                  >
                    <option value="TRC20">{isEn ? 'TRC20 (TRON - Recommended for USDT)' : 'TRC20 (TRON - توصیه شده برای تتر)'}</option>
                    <option value="TON">TON Network</option>
                    <option value="BEP20">BEP20 (BNB Smart Chain)</option>
                    <option value="ERC20">ERC20 (Ethereum)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-black text-slate-700 mb-1.5">
                  {isEn ? 'Wallet Public Address' : 'آدرس عمومی کیف پول'}
                </label>
                <input
                  type="text"
                  dir="ltr"
                  placeholder="e.g. TXYZ12345... or 0xABCD..."
                  value={walletAddress}
                  onChange={(e) => setWalletAddress(e.target.value)}
                  required
                  className="w-full rounded-2xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-mono font-bold text-slate-900 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                />
                <span className="text-[10px] text-slate-400 mt-1 block">
                  {isEn
                    ? 'Make sure the address matches the selected network to prevent loss of funds.'
                    : 'لطفاً اطمینان حاصل فرمایید آدرس با شبکه انتخابی مطابقت کامل دارد.'}
                </span>
              </div>

              <div className="flex items-center gap-2 pt-2">
                <button
                  type="submit"
                  disabled={isSavingWallet}
                  className="rounded-2xl bg-emerald-600 hover:bg-emerald-500 text-white px-6 py-2.5 text-xs font-black shadow-md shadow-emerald-500/20 transition-all disabled:opacity-50"
                >
                  {isSavingWallet
                    ? (isEn ? 'Saving Wallet...' : 'در حال ثبت...')
                    : (isEn ? 'Save Payout Wallet' : 'ذخیره کیف پول پورسانت')}
                </button>

                {affiliateInfo?.wallet && (
                  <button
                    type="button"
                    onClick={() => setIsEditingWallet(false)}
                    className="rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 px-4 py-2.5 text-xs font-bold text-slate-600 transition-colors"
                  >
                    {isEn ? 'Cancel' : 'انصراف'}
                  </button>
                )}
              </div>
            </form>
          ) : (
            <div className="rounded-2xl border border-emerald-100 bg-emerald-50/50 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-black px-2.5 py-0.5">
                    <Check className="h-3 w-3" />
                    <span>{isEn ? 'Verified Payout Wallet' : 'کیف پول تاییدشده برای واریز'}</span>
                  </span>
                  <span className="text-xs font-black text-slate-700">
                    {affiliateInfo?.wallet?.currency} ({affiliateInfo?.wallet?.network})
                  </span>
                </div>
                <div className="text-xs font-mono font-bold text-slate-800 break-all" dir="ltr">
                  {affiliateInfo?.wallet?.address}
                </div>
              </div>
            </div>
          )}
        </div>
      ) : (
        /* Guest Banner to Prompt Login */
        <div className="rounded-3xl border border-blue-200/90 bg-gradient-to-br from-blue-50/50 via-white to-indigo-50/50 p-6 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <h3 className="text-sm font-black text-slate-900">
              {isEn ? 'Get Your Unique Referral Link & Wallet Setup' : 'دریافت لینک اختصاصی و ثبت کیف پول واریز'}
            </h3>
            <p className="text-xs font-semibold text-slate-500">
              {isEn
                ? 'Sign in to access your custom affiliate links, QR code, and live earnings desk.'
                : 'جهت دریافت لینک اختصاصی خود و ثبت آدرس کیف پول ابتدا وارد حساب کاربری شوید.'}
            </p>
          </div>
          <button
            onClick={onOpenAuth}
            className="rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white px-6 py-2.5 text-xs font-black shadow-md shadow-blue-500/20 transition-all flex items-center gap-2 self-start sm:self-auto shrink-0"
          >
            <LogIn className="h-4 w-4" />
            <span>{t('common.loginRegister')}</span>
          </button>
        </div>
      )}

      {/* ── Referral Link Generator & QR Code Section ── */}
      <div className="rounded-3xl border border-slate-200/90 bg-white p-6 shadow-sm space-y-5">
        <div className="flex items-center gap-2.5 border-b border-slate-100 pb-3">
          <Gem className="h-5 w-5 text-emerald-600" />
          <h3 className="text-base font-black text-slate-900">
            {isEn ? 'Your Personalized Referral Links' : 'لینک‌های دعوت و بنرهای اختصاصی شما'}
          </h3>
        </div>

        {isLoggedIn ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-center">
            {/* Links and Share buttons (Span 2) */}
            <div className="lg:col-span-2 space-y-4">
              {/* International .com link */}
              <div className="space-y-1.5">
                <label className="text-xs font-black text-slate-700 flex items-center justify-between">
                  <span>{isEn ? 'Global Referral Link (ibo-ts.com)' : 'لینک ارجاع بین‌المللی (نسخه دلاری)'}</span>
                  <span className="text-[10px] font-bold text-slate-400">English / Global</span>
                </label>
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    readOnly
                    dir="ltr"
                    value={referralLinkCom}
                    className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs font-mono font-bold text-slate-800"
                  />
                  <button
                    onClick={() => handleCopy(referralLinkCom, 'com')}
                    className="rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 p-2.5 text-slate-700 shadow-sm transition-colors shrink-0"
                    title={isEn ? 'Copy' : 'کپی'}
                  >
                    {copiedLink === 'com' ? (
                      <Check className="h-4 w-4 text-emerald-600" />
                    ) : (
                      <Copy className="h-4 w-4" />
                    )}
                  </button>
                </div>
              </div>

              {/* Iranian .ir link */}
              <div className="space-y-1.5">
                <label className="text-xs font-black text-slate-700 flex items-center justify-between">
                  <span>{isEn ? 'Iran Referral Link (ibo-ts.ir)' : 'لینک ارجاع محلی (نسخه فارسی)'}</span>
                  <span className="text-[10px] font-bold text-slate-400">Persian / Local</span>
                </label>
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    readOnly
                    dir="ltr"
                    value={referralLinkIr}
                    className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs font-mono font-bold text-slate-800"
                  />
                  <button
                    onClick={() => handleCopy(referralLinkIr, 'ir')}
                    className="rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 p-2.5 text-slate-700 shadow-sm transition-colors shrink-0"
                    title={isEn ? 'Copy' : 'کپی'}
                  >
                    {copiedLink === 'ir' ? (
                      <Check className="h-4 w-4 text-emerald-600" />
                    ) : (
                      <Copy className="h-4 w-4" />
                    )}
                  </button>
                </div>
              </div>

              {/* Social Share Buttons */}
              <div className="space-y-2 pt-2">
                <span className="text-xs font-black text-slate-700 block">
                  {isEn ? 'Quick Share on Social Media:' : 'اشتراک‌گذاری سریع در شبکه‌های اجتماعی:'}
                </span>
                <div className="flex items-center gap-2 flex-wrap">
                  {/* Telegram */}
                  <a
                    href={`https://t.me/share/url?url=${encodeURIComponent(
                      referralLinkCom
                    )}&text=${encodeURIComponent(
                      isEn
                        ? 'IBO-TS Quantum Automated Trading & AI Signals:'
                        : 'سامانه هوشمند معاملات خودکار و سیگنال‌های سودآور IBO-TS:'
                    )}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-2xl bg-sky-500 hover:bg-sky-400 text-white px-3.5 py-2 text-xs font-bold shadow-sm transition-all"
                  >
                    <span>Telegram</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>

                  {/* WhatsApp */}
                  <a
                    href={`https://api.whatsapp.com/send?text=${encodeURIComponent(
                      `IBO-TS Trading System: ${referralLinkCom}`
                    )}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-2xl bg-emerald-600 hover:bg-emerald-500 text-white px-3.5 py-2 text-xs font-bold shadow-sm transition-all"
                  >
                    <span>WhatsApp</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>

                  {/* X (Twitter) */}
                  <a
                    href={`https://twitter.com/intent/tweet?url=${encodeURIComponent(
                      referralLinkCom
                    )}&text=${encodeURIComponent('IBO-TS Quantum Quantitative Trading Platform:')}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-2xl bg-slate-900 hover:bg-slate-800 text-white px-3.5 py-2 text-xs font-bold shadow-sm transition-all"
                  >
                    <span>X (Twitter)</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            </div>

            {/* QR Code Card (Span 1) */}
            <div className="flex flex-col items-center justify-center p-4 rounded-2xl border border-slate-200/80 bg-slate-50/60 text-center space-y-2">
              <span className="text-xs font-black text-slate-800">
                {isEn ? 'Referral QR Code' : 'بارکد سریع دعوت (QR)'}
              </span>
              <div className="p-2 bg-white rounded-2xl border border-slate-200 shadow-inner">
                <img
                  src={`https://api.qrserver.com/v1/create-qr-code/?size=150x150&data=${encodeURIComponent(
                    referralLinkCom
                  )}`}
                  alt="Referral QR Code"
                  className="h-32 w-32 object-contain rounded-lg"
                  onError={(e) => {
                    // Fallback to stylized SVG QR mockup
                    e.currentTarget.style.display = 'none';
                  }}
                />
              </div>
              <span className="text-[10px] text-slate-500 font-mono">
                Code: {referralCode}
              </span>
            </div>
          </div>
        ) : (
          <div className="py-6 text-center space-y-3">
            <p className="text-xs text-slate-500">
              {isEn
                ? 'Sign in to generate and customize your unique affiliate link.'
                : 'جهت دریافت لینک اختصاصی خود ابتدا وارد حساب کاربری شوید.'}
            </p>
            <button
              onClick={onOpenAuth}
              className="inline-flex items-center gap-2 rounded-2xl bg-blue-600 hover:bg-blue-500 text-white px-5 py-2.5 text-xs font-black shadow-md shadow-blue-500/20 transition-all"
            >
              <LogIn className="h-4 w-4" />
              <span>{isEn ? 'Sign In to Account' : 'ورود به حساب کاربری'}</span>
            </button>
          </div>
        )}
      </div>

      {/* ── Interactive 15% Commission Calculator ── */}
      <div className="rounded-3xl border border-blue-200/80 bg-gradient-to-br from-white via-blue-50/20 to-indigo-50/30 p-6 shadow-sm space-y-5">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 text-white flex items-center justify-center shadow-md shadow-blue-500/20">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-black text-slate-900">
                {isEn ? '15% Instant Commission Profit Calculator' : 'ماشین حساب تخمین پورسانت 15% آنی'}
              </h3>
              <p className="text-xs text-slate-500">
                {isEn
                  ? 'Calculate your direct USDT earnings based on referred user purchases.'
                  : 'محاسبه سود مستقیم دلاری شما به ازای خریدهای کاربران معرفی‌شده.'}
              </p>
            </div>
          </div>
          <span className="rounded-full bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-black px-3 py-1">
            {isEn ? '15% Direct Commission' : 'نرخ قطعی پورسانت: 15%'}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-center pt-2">
          <div className="space-y-4">
            <div>
              <div className="flex items-center justify-between text-xs font-black text-slate-700 mb-2">
                <span>{isEn ? 'Total Monthly Purchases by Referrals:' : 'حجم خرید کاربران معرفی‌شده در ماه:'}</span>
                <span className="font-mono text-blue-700 text-sm font-black">${calcSalesVolume} USDT</span>
              </div>
              <input
                type="range"
                min="30"
                max="2500"
                step="10"
                value={calcSalesVolume}
                onChange={(e) => setCalcSalesVolume(Number(e.target.value))}
                className="w-full accent-blue-600 cursor-pointer h-2 bg-slate-200 rounded-lg"
              />
            </div>

            {/* Presets */}
            <div className="flex items-center gap-2 flex-wrap">
              {[50, 100, 250, 500, 1000].map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => setCalcSalesVolume(preset)}
                  className={`rounded-xl px-3 py-1 text-xs font-bold transition-colors ${
                    calcSalesVolume === preset
                      ? 'bg-blue-600 text-white'
                      : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  ${preset}
                </button>
              ))}
            </div>
          </div>

          {/* Calculator Output Box */}
          <div className="rounded-2xl border border-emerald-200 bg-gradient-to-br from-emerald-50/70 via-white to-teal-50/50 p-5 text-center space-y-2 shadow-sm">
            <span className="text-xs font-bold text-slate-600">
              {isEn ? 'Your Net 15% Instant Commission Payout:' : 'پورسانت واریزی خالص به کیف پول شما:'}
            </span>
            <div className="text-3xl font-black text-emerald-600 font-mono" dir="ltr">
              ${calculatedEarnings.toFixed(2)} USDT
            </div>
            <p className="text-[11px] text-slate-500 font-medium">
              {isEn
                ? `e.g. On a $${calcSalesVolume} purchase, $${calculatedEarnings.toFixed(2)} is sent directly to your wallet.`
                : `به ازای خرید ${calcSalesVolume} تتر توسط کاربر، مبلغ ${calculatedEarnings.toFixed(2)} تتر مستقیماً به والت شما واریز می‌شود.`}
            </p>
          </div>
        </div>
      </div>

      {/* ── Affiliate Terms & FAQ Accordion ── */}
      <div className="rounded-3xl border border-slate-200/90 bg-white p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2.5 border-b border-slate-100 pb-3">
          <HelpCircle className="h-5 w-5 text-blue-600" />
          <h3 className="text-base font-black text-slate-900">
            {isEn ? 'Affiliate Program Guidelines & FAQ' : 'شرایط و سوالات متداول همکاری در فروش'}
          </h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4 space-y-1.5">
            <h4 className="font-black text-slate-900 flex items-center gap-1.5">
              <Check className="h-4 w-4 text-emerald-600" />
              <span>{isEn ? 'Do I need to buy a plan to become an affiliate?' : 'آیا برای همکاری در فروش نیاز به خرید اشتراک دارم؟'}</span>
            </h4>
            <p className="text-slate-600 leading-relaxed font-medium">
              {isEn
                ? 'No! The affiliate system is 100% free and activates with a simple free login. You do not need to spend any money to earn.'
                : 'خیر! سیستم همکاری در فروش کاملاً رایگان است و بلافاصله پس از یک لاگین ساده فعال می‌گردد. نیازی به پرداخت وجه یا خرید اشتراک برای کسب درآمد وجود ندارد.'}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4 space-y-1.5">
            <h4 className="font-black text-slate-900 flex items-center gap-1.5">
              <Check className="h-4 w-4 text-emerald-600" />
              <span>{isEn ? 'How and when are commissions paid out?' : 'پورسانت‌ها چگونه و چه زمانی واریز می‌شوند؟'}</span>
            </h4>
            <p className="text-slate-600 leading-relaxed font-medium">
              {isEn
                ? 'Commissions are calculated at 15% of the gross sale and transferred directly in USDT/Crypto to your registered wallet address.'
                : 'پورسانت‌ها با نرخ 15% از کل فاکتور محاسبه شده و مستقیماً به آدرس والت کریپتو (تتر TRC20/BEP20 و...) ثبت‌شده در پروفایل شما ارسال می‌شوند.'}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4 space-y-1.5">
            <h4 className="font-black text-slate-900 flex items-center gap-1.5">
              <Check className="h-4 w-4 text-emerald-600" />
              <span>{isEn ? 'How long are referral clicks attributed?' : 'ارجاعات و کوکی‌های بازاریابی تا چه زمانی معتبر هستند؟'}</span>
            </h4>
            <p className="text-slate-600 leading-relaxed font-medium">
              {isEn
                ? 'When a user visits with your link, your referral code is saved permanently upon their signup, ensuring you earn commissions on all their initial and future tier renewals.'
                : 'به محض ثبت‌نام کاربر با لینک یا کد معرف شما، حساب ایشان به طور دائمی به نام شما متصل شده و از تمام خریدهای فعلی و تمدیدهای آتی پورسانت دریافت خواهید کرد.'}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4 space-y-1.5">
            <h4 className="font-black text-slate-900 flex items-center gap-1.5">
              <Check className="h-4 w-4 text-emerald-600" />
              <span>{isEn ? 'Is there any minimum payout threshold?' : 'آیا سقف یا حداقلی برای تسویه حساب وجود دارد؟'}</span>
            </h4>
            <p className="text-slate-600 leading-relaxed font-medium">
              {isEn
                ? 'There are zero minimum thresholds. Every single conversion is accounted for and processed transparently.'
                : 'هیچ کف یا سقفی برای تسویه وجود ندارد. تمامی خریدهای موفق به صورت شفاف در پنل ثبت شده و تسویه می‌گردند.'}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
