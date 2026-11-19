import React, { useState } from 'react';
import { UserMe, AuthService } from '../../services/auth';
import { dispatchToast } from '../../services/toast';
import {
  User,
  Shield,
  KeyRound,
  Gem,
  Smartphone,
  Mail,
  ArrowRight,
  LogOut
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
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!oldPassword || !newPassword) {
      dispatchToast('لطفاً همه فیلدهای رمز عبور را پر فرمایید', 'warning');
      return;
    }
    if (newPassword !== confirmPassword) {
      dispatchToast('رمز عبور جدید با تکرار آن یکسان نیست', 'error');
      return;
    }
    if (newPassword.length < 8) {
      dispatchToast('طول رمز عبور جدید باید حداقل 8 کاراکتر باشد', 'warning');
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
      if (!res.ok) throw new Error(data.detail || 'خطا در تغییر رمز عبور');
      // The backend rotates every session on password change; adopt the new pair.
      if (data.token) AuthService.setToken(data.token, data.refresh_token);
      dispatchToast('رمز عبور با موفقیت به‌روزرسانی شد', 'success');
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'خطا در عملیات';
      dispatchToast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  if (!currentUser) {
    return (
      <div className="space-y-6 font-sans">
        <div className="flex items-center justify-between border-b border-slate-200 pb-4">
          <h1 className="text-xl font-black text-slate-900 tracking-tight">پروفایل کاربری</h1>
          <button
            onClick={onBackToDashboard}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 shadow-sm hover:bg-slate-50 transition-colors"
          >
            <span>بازگشت به داشبورد</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center shadow-sm space-y-4">
          <User className="h-12 w-12 text-slate-400 mx-auto" />
          <h2 className="text-base font-bold text-slate-900">
            برای مشاهده و مدیریت پروفایل ابتدا وارد حساب شوید
          </h2>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            دسترسی به اطلاعات امنیتی، رمز عبور و اشتراک نیازمند ورود به حساب کاربری است.
          </p>
          <button
            onClick={onOpenAuth}
            className="rounded-xl bg-brand-600 px-6 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-brand-500 transition-colors"
          >
            ورود به حساب کاربری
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
            پروفایل و مدیریت حساب کاربری
          </h1>
          <p className="text-xs text-slate-500">
            بررسی مشخصات کاربری، تغییر رمز عبور و کنترل دسترسی‌های امنیتی.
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

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* User Card */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
          <div className="flex flex-col items-center text-center space-y-3">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 border border-brand-100 shadow-sm">
              <User className="h-8 w-8" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900">
                {currentUser.email || currentUser.phone || 'کاربر معامله‌گر'}
              </h2>
              <span className="text-[11px] text-slate-400 font-mono" dir="ltr">
                ID: {currentUser.id.substring(0, 8)}...
              </span>
            </div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700 border border-emerald-200">
              <Gem className="h-3.5 w-3.5" />
              <span>اشتراک: {currentUser.subscription_status?.toUpperCase() || 'FREE'}</span>
            </div>
          </div>

          <div className="border-t border-slate-100 pt-4 space-y-3 text-xs">
            <div className="flex items-center justify-between text-slate-600">
              <span className="flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5 text-slate-400" />
                <span>ایمیل ثبت‌شده:</span>
              </span>
              <span className="font-mono text-slate-800" dir="ltr">
                {currentUser.email || '—'}
              </span>
            </div>
            <div className="flex items-center justify-between text-slate-600">
              <span className="flex items-center gap-1.5">
                <Smartphone className="h-3.5 w-3.5 text-slate-400" />
                <span>شماره همراه:</span>
              </span>
              <span className="font-mono text-slate-800" dir="ltr">
                {currentUser.phone || '—'}
              </span>
            </div>
            <div className="flex items-center justify-between text-slate-600">
              <span className="flex items-center gap-1.5">
                <Shield className="h-3.5 w-3.5 text-slate-400" />
                <span>نقش کاربری:</span>
              </span>
              <span className="font-bold text-brand-700">
                {currentUser.role === 'admin' ? 'مدیر سیستم' : 'معامله‌گر عادی'}
              </span>
            </div>
          </div>

          <button
            onClick={() => AuthService.logout()}
            className="w-full flex items-center justify-center gap-1.5 rounded-xl border border-red-200 bg-red-50 py-2.5 text-xs font-bold text-red-600 hover:bg-red-100 transition-colors"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span>خروج از حساب کاربری</span>
          </button>
        </div>

        {/* Change Password Form */}
        <div className="md:col-span-2 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
          <div className="flex items-center gap-2.5 border-b border-slate-100 pb-3">
            <KeyRound className="h-5 w-5 text-brand-600" />
            <h3 className="text-sm font-bold text-slate-900">تغییر رمز عبور حساب کاربری</h3>
          </div>

          <form onSubmit={handleChangePassword} className="space-y-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">رمز عبور فعلی</label>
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
                  رمز عبور جدید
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
                  تکرار رمز عبور جدید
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
              {loading ? 'در حال ثبت...' : 'به‌روزرسانی رمز عبور'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
