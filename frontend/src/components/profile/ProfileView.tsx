import React, { useState, useEffect } from 'react';
import { useI18n } from '../../i18n';
import { UserMe, AuthService } from '../../services/auth';
import { AffiliateService, AffiliateWallet } from '../../services/affiliate';
import { dispatchToast } from '../../services/toast';
import {
  User,
  Shield,
  KeyRound,
  Gem,
  Smartphone,
  Mail,
  ArrowRight,
  LogOut,
  Wallet,
  Check
} from '../common/TailwindIcons';

interface ProfileViewProps {
  currentUser: UserMe | null;
  onBackToDashboard: () => void;
  onOpenAuth: () => void;
}

export const ProfileView: React.FC<ProfileViewProps> = ({
  currentUser,
  onBackToDashboard,
  onOpenAuth,
}) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);

  // Crypto Payout Wallet state
  const [payoutWallet, setPayoutWallet] = useState<AffiliateWallet | null>(null);
  const [walletAddress, setWalletAddress] = useState('');
  const [walletCurrency, setWalletCurrency] = useState('USDT');
  const [walletNetwork, setWalletNetwork] = useState('TRC20');
  const [isEditingWallet, setIsEditingWallet] = useState(false);
  const [isSavingWallet, setIsSavingWallet] = useState(false);

  useEffect(() => {
    if (currentUser) {
      AffiliateService.getAffiliateInfo().then((info) => {
        if (info?.wallet) {
          setPayoutWallet(info.wallet);
          setWalletAddress(info.wallet.address);
          setWalletCurrency(info.wallet.currency || 'USDT');
          setWalletNetwork(info.wallet.network || 'TRC20');
        } else {
          setIsEditingWallet(true);
        }
      });
    }
  }, [currentUser]);

  const handleSavePayoutWallet = async (e: React.FormEvent) => {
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
          ? 'Crypto payout wallet updated successfully.'
          : 'کیف پول واریز پورسانت با موفقیت ذخیره شد.',
        'success'
      );
      setPayoutWallet({
        address: walletAddress.trim(),
        currency: walletCurrency,
        network: walletNetwork,
      });
      setIsEditingWallet(false);
    } else {
      dispatchToast(
        res.message || (isEn ? 'Failed to update wallet.' : 'خطا در ثبت آدرس کیف پول.'),
        'error'
      );
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!oldPassword || !newPassword) {
      dispatchToast(isEn ? 'Please fill in all password fields.' : 'لطفاً همه فیلدهای رمز عبور را پر فرمایید', 'warning');
      return;
    }
    if (newPassword !== confirmPassword) {
      dispatchToast(isEn ? 'New password and confirmation do not match.' : 'رمز عبور جدید با تکرار آن یکسان نیست', 'error');
      return;
    }
    if (newPassword.length < 8) {
      dispatchToast(isEn ? 'New password must be at least 8 characters.' : 'طول رمز عبور جدید باید حداقل 8 کاراکتر باشد', 'warning');
      return;
    }

    setLoading(true);
    try {
      const res = await AuthService.authFetch('/api/v1/auth/me/password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          current_password: oldPassword,
          new_password: newPassword,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || (isEn ? 'Failed to update password' : 'خطا در تغییر رمز عبور'));
      if (data.token) AuthService.setToken(data.token, data.refresh_token);
      dispatchToast(isEn ? 'Password updated successfully' : 'رمز عبور با موفقیت به‌روزرسانی شد', 'success');
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : (isEn ? 'Operation error' : 'خطا در عملیات');
      dispatchToast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  if (!currentUser) {
    return (
      <div className="space-y-6 font-sans">
        <div className="flex items-center justify-between border-b border-slate-200 pb-4">
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            {isEn ? 'User Profile' : 'پروفایل کاربری'}
          </h1>
          {/* Canary Yellow Back Button with Bold Black Font */}
          <button
            onClick={onBackToDashboard}
            className="inline-flex items-center gap-1.5 rounded-xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-4 py-2 text-xs font-black shadow-md border border-yellow-500/30 transition-all hover:scale-[1.02] active:scale-[0.98]"
          >
            <span>{isEn ? 'Back to Dashboard' : 'بازگشت به داشبورد'}</span>
            <ArrowRight className={`h-4 w-4 ${isEn ? '' : 'rotate-180'}`} />
          </button>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center shadow-sm space-y-4">
          <User className="h-12 w-12 text-slate-400 mx-auto" />
          <h2 className="text-base font-bold text-slate-900">
            {isEn ? 'Sign In to View Your Account Profile' : 'برای مشاهده و مدیریت پروفایل ابتدا وارد حساب شوید'}
          </h2>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            {isEn ? 'Access to security settings, passwords, and active subscriptions requires sign-in.' : 'دسترسی به اطلاعات امنیتی، رمز عبور و اشتراک نیازمند ورود به حساب کاربری است.'}
          </p>
          <button
            onClick={onOpenAuth}
            className="rounded-xl bg-brand-600 px-6 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-brand-500 transition-colors"
          >
            {isEn ? 'Sign In to Account' : 'ورود به حساب کاربری'}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 font-sans">
      {/* Header & Back */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            {isEn ? 'Account Profile & Security Management' : 'پروفایل و مدیریت حساب کاربری'}
          </h1>
          <p className="text-xs text-slate-500">
            {isEn ? 'Review credentials, change password, and manage security authorizations.' : 'بررسی مشخصات کاربری، تغییر رمز عبور و کنترل دسترسی‌های امنیتی.'}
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

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* User Card */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
          <div className="flex flex-col items-center text-center space-y-3">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 border border-brand-100 shadow-sm">
              <User className="h-8 w-8" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900">
                {currentUser.email || currentUser.phone || (isEn ? 'Trader Account' : 'کاربر معامله‌گر')}
              </h2>
              <span className="text-[11px] text-slate-400 font-mono" dir="ltr">
                ID: {currentUser.id.substring(0, 8)}...
              </span>
            </div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700 border border-emerald-200">
              <Gem className="h-3.5 w-3.5" />
              <span>{isEn ? 'Plan: ' : 'اشتراک: '}{currentUser.subscription_status?.toUpperCase() || 'FREE'}</span>
            </div>
          </div>

          <div className="border-t border-slate-100 pt-4 space-y-3 text-xs">
            <div className="flex items-center justify-between text-slate-600">
              <span className="flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5 text-slate-400" />
                <span>{isEn ? 'Registered Email:' : 'ایمیل ثبت‌شده:'}</span>
              </span>
              <span className="font-mono text-slate-800" dir="ltr">
                {currentUser.email || '—'}
              </span>
            </div>
            <div className="flex items-center justify-between text-slate-600">
              <span className="flex items-center gap-1.5">
                <Smartphone className="h-3.5 w-3.5 text-slate-400" />
                <span>{isEn ? 'Mobile Number:' : 'شماره همراه:'}</span>
              </span>
              <span className="font-mono text-slate-800" dir="ltr">
                {currentUser.phone || '—'}
              </span>
            </div>
            <div className="flex items-center justify-between text-slate-600">
              <span className="flex items-center gap-1.5">
                <Shield className="h-3.5 w-3.5 text-slate-400" />
                <span>{isEn ? 'Role:' : 'نقش کاربری:'}</span>
              </span>
              <span className="font-bold text-brand-700">
                {currentUser.role === 'admin' ? (isEn ? 'Admin' : 'مدیر سیستم') : (isEn ? 'Standard Trader' : 'معامله‌گر عادی')}
              </span>
            </div>
          </div>

          <button
            onClick={() => AuthService.logout()}
            className="w-full flex items-center justify-center gap-1.5 rounded-xl border border-red-200 bg-red-50 py-2.5 text-xs font-bold text-red-600 hover:bg-red-100 transition-colors"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span>{isEn ? 'Sign Out' : 'خروج از حساب کاربری'}</span>
          </button>
        </div>

        {/* Change Password Form */}
        <div className="md:col-span-2 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
          <div className="flex items-center gap-2.5 border-b border-slate-100 pb-3">
            <KeyRound className="h-5 w-5 text-brand-600" />
            <h3 className="text-sm font-bold text-slate-900">{isEn ? 'Update Account Password' : 'تغییر رمز عبور حساب کاربری'}</h3>
          </div>

          <form onSubmit={handleChangePassword} className="space-y-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">
                {isEn ? 'Current Password' : 'رمز عبور فعلی'}
              </label>
              <input
                type="password"
                dir="ltr"
                value={oldPassword}
                onChange={(e) => setOldPassword(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs font-mono text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                required
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  {isEn ? 'New Password' : 'رمز عبور جدید'}
                </label>
                <input
                  type="password"
                  dir="ltr"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs font-mono text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  {isEn ? 'Confirm New Password' : 'تکرار رمز عبور جدید'}
                </label>
                <input
                  type="password"
                  dir="ltr"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs font-mono text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
                  required
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="rounded-xl bg-brand-600 px-6 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-brand-500 transition-colors disabled:opacity-50"
            >
              {loading ? (isEn ? 'Saving...' : 'در حال ثبت...') : (isEn ? 'Update Password' : 'به‌روزرسانی رمز عبور')}
            </button>
          </form>
        </div>

        {/* Crypto Payout Wallet Card */}
        <div className="md:col-span-3 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600 border border-emerald-100">
                <Wallet className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-slate-900">
                  {isEn ? 'Crypto Payout Wallet' : 'کیف پول دریافت پورسانت همکاری (Crypto Payout Wallet)'}
                </h3>
                <p className="text-[11px] text-slate-500">
                  {isEn
                    ? '15% instant commissions are automatically sent to this address.'
                    : 'پورسانت‌های آنی 15% همکاری در فروش مستقیماً به این آدرس واریز می‌شوند.'}
                </p>
              </div>
            </div>

            {payoutWallet && !isEditingWallet && (
              <button
                type="button"
                onClick={() => setIsEditingWallet(true)}
                className="self-start sm:self-auto rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 px-3.5 py-1.5 text-xs font-bold text-slate-700 transition-colors shadow-sm"
              >
                {isEn ? 'Edit Wallet' : 'ویرایش آدرس کیف پول'}
              </button>
            )}
          </div>

          {!isEditingWallet && payoutWallet ? (
            <div className="rounded-xl border border-emerald-100 bg-emerald-50/60 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-black px-2.5 py-0.5">
                  <Check className="h-3 w-3" />
                  <span>{isEn ? 'Active Payout Address' : 'کیف پول فعال و تاییدشده'}</span>
                </span>
                <span className="text-xs font-bold text-slate-700">
                  {payoutWallet.currency} ({payoutWallet.network})
                </span>
              </div>
              <div className="text-xs font-mono font-bold text-slate-900 break-all" dir="ltr">
                {payoutWallet.address}
              </div>
            </div>
          ) : (
            <form onSubmit={handleSavePayoutWallet} className="space-y-4 max-w-2xl">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1.5">
                    {isEn ? 'Asset / Currency' : 'ارز دریافتی'}
                  </label>
                  <select
                    value={walletCurrency}
                    onChange={(e) => setWalletCurrency(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-bold text-slate-800 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                  >
                    <option value="USDT">USDT (Tether)</option>
                    <option value="TON">TON (Toncoin)</option>
                    <option value="TRX">TRX (TRON)</option>
                    <option value="BTC">BTC (Bitcoin)</option>
                    <option value="ETH">ETH (Ethereum)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1.5">
                    {isEn ? 'Blockchain Network' : 'شبکه بلاک‌چین'}
                  </label>
                  <select
                    value={walletNetwork}
                    onChange={(e) => setWalletNetwork(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-bold text-slate-800 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                  >
                    <option value="TRC20">TRC20 (TRON - تتر)</option>
                    <option value="TON">TON Network</option>
                    <option value="BEP20">BEP20 (BNB Smart Chain)</option>
                    <option value="ERC20">ERC20 (Ethereum)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1.5">
                  {isEn ? 'Wallet Public Address' : 'آدرس عمومی کیف پول'}
                </label>
                <input
                  type="text"
                  dir="ltr"
                  placeholder="e.g. TXYZ12345... or 0xABCD..."
                  value={walletAddress}
                  onChange={(e) => setWalletAddress(e.target.value)}
                  required
                  className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs font-mono text-slate-900 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
                />
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="submit"
                  disabled={isSavingWallet}
                  className="rounded-xl bg-emerald-600 hover:bg-emerald-500 px-6 py-2.5 text-xs font-bold text-white shadow-sm transition-colors disabled:opacity-50"
                >
                  {isSavingWallet
                    ? (isEn ? 'Saving...' : 'در حال ثبت...')
                    : (isEn ? 'Save Payout Wallet' : 'ذخیره کیف پول پورسانت')}
                </button>

                {payoutWallet && (
                  <button
                    type="button"
                    onClick={() => setIsEditingWallet(false)}
                    className="rounded-xl border border-slate-200 bg-white hover:bg-slate-50 px-4 py-2.5 text-xs font-bold text-slate-600 transition-colors"
                  >
                    {isEn ? 'Cancel' : 'انصراف'}
                  </button>
                )}
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
