import React, { useState } from 'react';
import { useI18n } from '../../i18n';
import { UserMe, AuthService } from '../../services/auth';
import { dispatchToast } from '../../services/toast';
import {
  User,
  Shield,
  KeyRound,
  Gem,
  Smartphone,
  Mail,
  LogOut
} from '../common/TailwindIcons';

interface ProfileViewProps {
  currentUser: UserMe | null;
  onBackToDashboard: () => void;
  onOpenAuth: () => void;
  onNavigateTab?: (tab: string) => void;
}

export const ProfileView: React.FC<ProfileViewProps> = ({
  currentUser,
  onOpenAuth,
  onNavigateTab,
}) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteInput, setDeleteInput] = useState('');
  const [deleteLoading, setDeleteLoading] = useState(false);

  const handleDeleteAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!deleteInput.trim()) {
      dispatchToast(isEn ? 'Please enter confirmation or current password.' : 'لطفاً رمز عبور فعلی یا عبارت DELETE را وارد کنید.', 'warning');
      return;
    }
    setDeleteLoading(true);
    try {
      const payload = deleteInput.trim().toUpperCase() === 'DELETE'
        ? { confirmation: 'DELETE' }
        : { password: deleteInput };
      const res = await AuthService.authFetch('/api/v1/auth/me/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || (isEn ? 'Could not delete account' : 'حذف حساب کاربری انجام نشد'));
      }
      dispatchToast(isEn ? 'Account permanently deleted.' : 'حساب کاربری شما به‌صورت دائمی حذف شد.', 'success');
      AuthService.clearTokens();
      setTimeout(() => window.location.reload(), 1200);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : (isEn ? 'Operation failed' : 'خطا در عملیات حذف');
      dispatchToast(msg, 'error');
    } finally {
      setDeleteLoading(false);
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
        <div className="border-b border-slate-200 pb-4">
          <h1 className="text-xl font-black text-slate-900 tracking-tight">
            {isEn ? 'User Profile' : 'پروفایل کاربری'}
          </h1>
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
      {/* Header */}
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-xl font-black text-slate-900 tracking-tight">
          {isEn ? 'Account Profile & Security Management' : 'پروفایل و مدیریت حساب کاربری'}
        </h1>
        <p className="text-xs text-slate-500">
          {isEn ? 'Review credentials, change password, and manage security authorizations.' : 'بررسی مشخصات کاربری، تغییر رمز عبور و کنترل دسترسی‌های امنیتی.'}
        </p>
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

          {currentUser.role === 'admin' && onNavigateTab && (
            <button
              onClick={() => onNavigateTab('admin-affiliate')}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 py-2.5 text-xs font-black text-white shadow-md shadow-indigo-500/20 transition-all cursor-pointer"
            >
              <Shield className="h-4 w-4" />
              <span>{isEn ? 'Affiliate CMS & Operations Hub' : 'پنل مدیریت و حساب‌وکتاب افیلیت'}</span>
            </button>
          )}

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

          {/* Account Deletion / Privacy Compliance (Huawei Section 7.6, Samsung, GDPR) */}
          {currentUser.role !== 'admin' && (
            <div className="mt-6 pt-5 border-t border-rose-100 space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <h4 className="text-xs font-black text-rose-700">
                    {isEn ? 'Permanent Account Deletion' : 'حذف دائمی حساب کاربری'}
                  </h4>
                  <p className="text-[11px] text-slate-500">
                    {isEn
                      ? 'Permanently erase your account, exchange API keys, and stored personal data.'
                      : 'پاک‌سازی دائمی حساب کاربری، کلیدهای صرافی ذخیره‌شده و تمامی داده‌های شخصی.'}
                  </p>
                </div>
                {!deleteOpen && (
                  <button
                    type="button"
                    onClick={() => setDeleteOpen(true)}
                    className="self-start sm:self-auto rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-[11px] font-bold text-rose-700 hover:bg-rose-100 transition-colors"
                  >
                    {isEn ? 'Delete Account' : 'درخواست حذف حساب'}
                  </button>
                )}
              </div>

              {deleteOpen && (
                <form onSubmit={handleDeleteAccount} className="rounded-xl border border-rose-200 bg-rose-50/50 p-4 space-y-3">
                  <p className="text-[11px] font-semibold text-rose-900 leading-relaxed">
                    {isEn
                      ? 'This action is irreversible. Enter your account password (or type DELETE if signed in via Google/Telegram):'
                      : 'این عملیات غیرقابل بازگشت است. رمز عبور فعلی خود را وارد کنید (یا برای ورود با گوگل/تلگرام عبارت DELETE را بنویسید):'}
                  </p>
                  <div className="flex flex-col sm:flex-row gap-2">
                    <input
                      type="text"
                      dir="ltr"
                      value={deleteInput}
                      onChange={(e) => setDeleteInput(e.target.value)}
                      placeholder={isEn ? 'Password or DELETE' : 'Password or DELETE'}
                      className="flex-1 rounded-xl border border-rose-200 bg-white px-3 py-2 text-xs font-mono text-slate-900 focus:border-rose-500 focus:outline-none"
                      required
                    />
                    <button
                      type="submit"
                      disabled={deleteLoading}
                      className="rounded-xl bg-rose-600 hover:bg-rose-500 px-4 py-2 text-xs font-bold text-white transition-colors disabled:opacity-50"
                    >
                      {deleteLoading ? (isEn ? 'Deleting...' : 'در حال حذف...') : (isEn ? 'Confirm Delete' : 'تایید حذف دائم')}
                    </button>
                    <button
                      type="button"
                      onClick={() => { setDeleteOpen(false); setDeleteInput(''); }}
                      className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                    >
                      {isEn ? 'Cancel' : 'انصراف'}
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
