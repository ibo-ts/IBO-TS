import React, { useState } from 'react';
import { AuthService } from '../../services/auth';
import { dispatchToast } from '../../services/toast';
import { X, Lock, ArrowRight, ShieldCheck, Mail, Send } from 'lucide-react';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  initialMode?: 'login' | 'register';
}

export const AuthModal: React.FC<AuthModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  initialMode = 'login',
}) => {
  const [mode, setMode] = useState<'login' | 'register' | 'otp'>(initialMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [devOtpHint, setDevOtpHint] = useState<string | null>(null);

  if (!isOpen) return null;

  // Real Email + Password Login (Interfacing with /api/v1/auth/login)
  const handlePasswordLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password.trim()) {
      dispatchToast('لطفاً ایمیل و رمز عبور را وارد فرمایید', 'warning');
      return;
    }

    setLoading(true);
    setDevOtpHint(null);
    try {
      const res = await fetch('/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim(), password: password.trim() }),
      });
      const data = await res.json();

      if (res.ok && data.token) {
        AuthService.setToken(data.token, data.refresh_token);
        dispatchToast('ورود با موفقیت انجام شد.', 'success');
        onSuccess();
        onClose();
      } else if (res.ok && data.status === 'pending_verification') {
        dispatchToast(data.message || 'حساب کاربری نیازمند تایید کد است.', 'info');
        if (data.dev_otp) {
          setDevOtpHint(data.dev_otp);
          setOtpCode(data.dev_otp);
        }
        setMode('otp');
      } else {
        dispatchToast(data.detail || 'ایمیل یا کلمه عبور نادرست است.', 'error');
      }
    } catch {
      dispatchToast('خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  // Real Registration (Interfacing with /api/v1/auth/register)
  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password.trim()) {
      dispatchToast('لطفاً ایمیل و رمز عبور دلخواه را وارد فرمایید', 'warning');
      return;
    }
    if (password.length < 6) {
      dispatchToast('طول کلمه عبور باید حداقل ۶ کاراکتر باشد', 'warning');
      return;
    }

    setLoading(true);
    setDevOtpHint(null);
    try {
      const res = await fetch('/api/v1/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim(), password: password.trim() }),
      });
      const data = await res.json();

      if (res.ok) {
        dispatchToast(data.message || 'کد تایید به ایمیل شما ارسال شد.', 'success');
        if (data.dev_otp) {
          setDevOtpHint(data.dev_otp);
          setOtpCode(data.dev_otp);
        }
        setMode('otp');
      } else {
        dispatchToast(data.detail || 'خطا در ثبت‌نام کاربر', 'error');
      }
    } catch {
      dispatchToast('خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  // Real OTP Verification (Interfacing with /api/v1/auth/verify-otp)
  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otpCode.trim() || otpCode.length < 4) {
      dispatchToast('کد تایید معتبر ۴ الی ۶ رقمی را وارد فرمایید', 'warning');
      return;
    }

    setLoading(true);
    try {
      const res = await fetch('/api/v1/auth/verify-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim(), code: otpCode.trim() }),
      });
      const data = await res.json();

      if (res.ok && data.token) {
        AuthService.setToken(data.token, data.refresh_token);
        dispatchToast('حساب شما با موفقیت تایید و وارد شدید.', 'success');
        onSuccess();
        onClose();
      } else {
        dispatchToast(data.detail || 'کد تایید وارد شده نامعتبر یا منقضی شده است.', 'error');
      }
    } catch {
      dispatchToast('خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl border border-slate-100">
        {/* Close Button */}
        <button
          onClick={onClose}
          className="absolute left-4 top-4 rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition-colors"
        >
          <X className="h-5 w-5" />
        </button>

        {/* Modal Header */}
        <div className="flex flex-col items-center text-center space-y-2 mb-6">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 mb-1">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <h2 className="text-xl font-bold text-slate-900">
            {mode === 'login'
              ? 'ورود به حساب IBO-TS'
              : mode === 'register'
              ? 'ثبت‌نام حساب کاربری'
              : 'تایید کد یکبار مصرف'}
          </h2>
          <p className="text-xs text-slate-500">
            {mode === 'login'
              ? 'برای دسترسی به سیگنال‌ها و اتصال صرافی وارد شوید'
              : mode === 'register'
              ? 'حساب کاربری جدید خود را در چند ثانیه بسازید'
              : `کد تایید ارسال شده به ${email} را وارد کنید`}
          </p>
        </div>

        {/* Dev OTP Notification if SMTP not configured */}
        {devOtpHint && (
          <div className="mb-4 rounded-xl border border-amber-300 bg-amber-50 p-3 text-center text-xs text-amber-800">
            کد تایید آزمایشی سرور: <strong className="font-mono text-base font-bold text-amber-900">{devOtpHint}</strong>
          </div>
        )}

        {/* Mode 1: Login Form (Email + Password) */}
        {mode === 'login' && (
          <form onSubmit={handlePasswordLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">ایمیل</label>
              <div className="relative">
                <input
                  type="email"
                  dir="ltr"
                  placeholder="name@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">کلمه عبور</label>
              <div className="relative">
                <input
                  type="password"
                  dir="ltr"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال راستی‌آزمایی...' : 'ورود به حساب'}
              <ArrowRight className="h-4 w-4 rotate-180" />
            </button>

            <div className="pt-2 text-center text-xs text-slate-500 flex items-center justify-center gap-2">
              <span>حساب کاربری ندارید؟</span>
              <button
                type="button"
                onClick={() => setMode('register')}
                className="font-bold text-brand-600 hover:text-brand-700"
              >
                ثبت‌نام کنید
              </button>
            </div>
          </form>
        )}

        {/* Mode 2: Register Form */}
        {mode === 'register' && (
          <form onSubmit={handleRegister} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">ایمیل معتبر</label>
              <div className="relative">
                <input
                  type="email"
                  dir="ltr"
                  placeholder="name@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                تعیین کلمه عبور (حداقل ۶ کاراکتر)
              </label>
              <div className="relative">
                <input
                  type="password"
                  dir="ltr"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-emerald-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-emerald-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال ایجاد حساب...' : 'ثبت‌نام و دریافت کد تایید'}
              <Send className="h-4 w-4" />
            </button>

            <div className="pt-2 text-center text-xs text-slate-500 flex items-center justify-center gap-2">
              <span>قبلاً ثبت‌نام کرده‌اید؟</span>
              <button
                type="button"
                onClick={() => setMode('login')}
                className="font-bold text-brand-600 hover:text-brand-700"
              >
                وارد شوید
              </button>
            </div>
          </form>
        )}

        {/* Mode 3: OTP Verification Form */}
        {mode === 'otp' && (
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                کد تایید ایمیل شده
              </label>
              <div className="relative">
                <input
                  type="text"
                  dir="ltr"
                  maxLength={6}
                  placeholder="123456"
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-center text-lg font-bold tracking-widest text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-mono"
                  required
                  autoFocus
                />
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال بررسی کد...' : 'تایید و ورود به سامانه'}
            </button>

            <button
              type="button"
              onClick={() => setMode('login')}
              className="w-full text-center text-xs text-slate-500 hover:text-slate-800 transition-colors"
            >
              بازگشت به فرم ورود
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
