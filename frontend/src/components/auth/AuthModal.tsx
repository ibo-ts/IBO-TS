import React, { useState, useEffect, useRef, useCallback } from 'react';
import { AuthService } from '../../services/auth';
import { PricingService } from '../../services/pricing';
import { dispatchToast } from '../../services/toast';
import { X, Lock, ArrowRight, ShieldCheck, Mail, Send, KeyRound, RotateCcw } from '../common/TailwindIcons';

export const isGoogleAuthAllowed = (overrideHost?: string): boolean => {
  if (typeof window === 'undefined') return false;
  // Always allowed inside APK when running on mobile
  if (PricingService.isMyketApp()) return true;
  if (overrideHost) {
    const h = overrideHost.toLowerCase();
    if (h.endsWith('.ir')) return false;
    return h.endsWith('.com') || h === 'localhost' || h === '127.0.0.1';
  }
  const host = (typeof window.location !== 'undefined' && window.location.hostname || '').toLowerCase();
  if (!host) return true;
  // Google Sign-In is allowed on .com, localhost, or inside APK
  return host.endsWith('.com') || host === 'localhost' || host === '127.0.0.1' || PricingService.isMyketApp();
};

// ── Google Identity Services types ─────────────────────────────────────────
declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (cfg: object) => void;
          renderButton: (el: HTMLElement, cfg: object) => void;
          prompt: () => void;
          cancel: () => void;
        };
      };
    };
    handleGoogleCredentialResponse?: (resp: { credential: string }) => void;
  }
}

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  initialMode?: 'login' | 'register';
}

type AuthMode = 'login' | 'register' | 'otp' | 'forgot' | 'reset';

// ── Google Sign-In Button Component ─────────────────────────────────────────
const GoogleSignInButton: React.FC<{
  onSuccess: () => void;
  onClose: () => void;
  loading: boolean;
  setLoading: (v: boolean) => void;
}> = ({ onSuccess, onClose, loading, setLoading }) => {
  const btnRef = useRef<HTMLDivElement>(null);
  const [clientId, setClientId] = useState('');
  const [gsiReady, setGsiReady] = useState(false);
  const [gsiError, setGsiError] = useState('');

  // 1. Fetch GOOGLE_CLIENT_ID from backend (only if allowed on current domain/platform)
  useEffect(() => {
    if (!isGoogleAuthAllowed()) return;
    fetch('/api/v1/auth/google/config')
      .then((r) => r.json())
      .then((d) => {
        if (d.client_id) setClientId(d.client_id);
        else setGsiError('سرویس ورود گوگل هنوز پیکربندی نشده است.');
      })
      .catch(() => setGsiError('دریافت پیکربندی گوگل با خطا مواجه شد.'));
  }, []);

  // 2. Load GSI script and render button
  const handleCredentialResponse = useCallback(
    async (resp: { credential: string }) => {
      if (!resp?.credential) return;
      setLoading(true);
      try {
        const res = await fetch('/api/v1/auth/google/verify-credential', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ credential: resp.credential }),
        });
        const data = await res.json();
        if (res.ok && data.token) {
          AuthService.setToken(data.token, data.refresh_token);
          dispatchToast('ورود با Google با موفقیت انجام شد.', 'success');
          onSuccess();
          onClose();
        } else if (res.status === 409) {
          // Email already exists with password account - friendly message
          dispatchToast(
            'این ایمیل با رمز عبور ثبت شده — لطفاً با ایمیل و رمز وارد شوید.',
            'warning'
          );
        } else {
          dispatchToast(data.detail || 'ورود با گوگل ناموفق بود.', 'error');
        }
      } catch {
        dispatchToast('خطای ارتباط با سرور', 'error');
      } finally {
        setLoading(false);
      }
    },
    [onSuccess, onClose, setLoading]
  );

  useEffect(() => {
    if (!clientId) return;

    const initGSI = () => {
      if (!window.google?.accounts?.id) return;
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: handleCredentialResponse,
        ux_mode: 'popup',
        cancel_on_tap_outside: true,
      });
      if (btnRef.current) {
        window.google.accounts.id.renderButton(btnRef.current, {
          theme: 'outline',
          size: 'large',
          shape: 'rectangular',
          width: btnRef.current.offsetWidth || 360,
          text: 'signin_with',
          locale: 'fa',
        });
      }
      setGsiReady(true);
    };

    if (window.google?.accounts?.id) {
      initGSI();
      return;
    }

    // Load GSI script dynamically
    const existing = document.getElementById('gsi-script');
    if (!existing) {
      const script = document.createElement('script');
      script.id = 'gsi-script';
      script.src = 'https://accounts.google.com/gsi/client';
      script.async = true;
      script.defer = true;
      script.onload = initGSI;
      script.onerror = () => setGsiError('بارگذاری سرویس گوگل ناموفق بود.');
      document.head.appendChild(script);
    } else {
      // Script tag exists but may not be loaded yet
      existing.addEventListener('load', initGSI);
    }

    return () => {
      window.google?.accounts?.id?.cancel?.();
    };
  }, [clientId, handleCredentialResponse]);

  if (!isGoogleAuthAllowed()) {
    return null;
  }

  if (gsiError) {
    return (
      <button
        type="button"
        onClick={() => { window.location.href = '/api/v1/auth/google/login'; }}
        className="w-full flex items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 p-3 text-xs font-black text-slate-800 shadow-sm transition-all"
      >
        <svg className="h-5 w-5 shrink-0" viewBox="0 0 24 24">
          <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
          <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
          <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
          <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
        </svg>
        <span>ورود سریع با حساب Google / Gmail</span>
      </button>
    );
  }

  return (
    <div className="relative w-full">
      {/* Native GSI rendered button */}
      <div
        ref={btnRef}
        className="w-full overflow-hidden rounded-xl"
        style={{ minHeight: 44 }}
      />
      {/* Overlay shimmer while loading */}
      {(!gsiReady || loading) && (
        <div className="absolute inset-0 flex items-center justify-center rounded-xl bg-white/80 border border-slate-200 gap-2 text-xs font-semibold text-slate-500">
          <svg className="h-4 w-4 animate-spin text-brand-500" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
          </svg>
          <span>در حال بارگذاری گوگل...</span>
        </div>
      )}
    </div>
  );
};

// ── Main AuthModal ───────────────────────────────────────────────────────────
export const AuthModal: React.FC<AuthModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  initialMode = 'login',
}) => {
  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [devOtpHint, setDevOtpHint] = useState<string | null>(null);

  if (!isOpen) return null;

  const headerInfo = {
    login:    { title: 'ورود به حساب IBO-TS',       subtitle: 'برای اتصال صرافی و اجرای ربات وارد شوید' },
    register: { title: 'ثبت‌نام حساب کاربری',         subtitle: 'حساب کاربری جدید خود را در چند ثانیه بسازید' },
    otp:      { title: 'تایید کد یکبار مصرف',          subtitle: `کد تایید ارسال شده به ${email} را وارد کنید` },
    forgot:   { title: 'بازیابی کلمه عبور',            subtitle: 'ایمیل خود را وارد کنید تا کد بازیابی ارسال شود' },
    reset:    { title: 'تعیین کلمه عبور جدید',         subtitle: `کد دریافتی روی ${email} و رمز جدید را وارد کنید` },
  };

  // ── Login ──────────────────────────────────────────────────────────────────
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
        if (data.dev_otp) { setDevOtpHint(data.dev_otp); setOtpCode(data.dev_otp); }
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

  // ── Register ───────────────────────────────────────────────────────────────
  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password.trim()) {
      dispatchToast('لطفاً ایمیل و رمز عبور دلخواه را وارد فرمایید', 'warning');
      return;
    }
    if (password.length < 6) {
      dispatchToast('طول کلمه عبور باید حداقل 6 کاراکتر باشد', 'warning');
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
        if (data.dev_otp) { setDevOtpHint(data.dev_otp); setOtpCode(data.dev_otp); }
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

  // ── OTP Verify ─────────────────────────────────────────────────────────────
  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otpCode.trim() || otpCode.length < 4) {
      dispatchToast('کد تایید معتبر 4 الی 6 رقمی را وارد فرمایید', 'warning');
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

  // ── Forgot Password ─────────────────────────────────────────────────────────
  const handleForgotPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim()) {
      dispatchToast('لطفاً آدرس ایمیل خود را وارد فرمایید', 'warning');
      return;
    }
    setLoading(true);
    setDevOtpHint(null);
    try {
      const res = await fetch('/api/v1/auth/forgot-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim() }),
      });
      const data = await res.json();
      if (res.ok) {
        dispatchToast(data.message || 'کد بازیابی به ایمیل شما ارسال شد.', 'success');
        if (data.dev_otp) { setDevOtpHint(data.dev_otp); setOtpCode(data.dev_otp); }
        setMode('reset');
      } else {
        dispatchToast(data.detail || 'ارسال کد بازیابی با خطا مواجه شد.', 'error');
      }
    } catch {
      dispatchToast('خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  // ── Reset Password ──────────────────────────────────────────────────────────
  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otpCode.trim() || otpCode.length < 4) {
      dispatchToast('کد بازیابی معتبر را وارد فرمایید', 'warning');
      return;
    }
    if (!newPassword.trim() || newPassword.length < 6) {
      dispatchToast('کلمه عبور جدید باید حداقل 6 کاراکتر باشد', 'warning');
      return;
    }
    setLoading(true);
    try {
      const res = await fetch('/api/v1/auth/reset-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim(), code: otpCode.trim(), new_password: newPassword.trim() }),
      });
      const data = await res.json();
      if (res.ok && data.token) {
        AuthService.setToken(data.token, data.refresh_token);
        dispatchToast('رمز عبور با موفقیت تغییر یافت. وارد شدید.', 'success');
        onSuccess();
        onClose();
      } else if (res.ok) {
        dispatchToast(data.message || 'رمز عبور با موفقیت تغییر کرد. لطفاً وارد شوید.', 'success');
        setMode('login');
      } else {
        dispatchToast(data.detail || 'کد وارد شده نامعتبر یا منقضی شده است.', 'error');
      }
    } catch {
      dispatchToast('خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  const info = headerInfo[mode];
  const showGoogleBtn = (mode === 'login' || mode === 'register') && isGoogleAuthAllowed();

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl border border-slate-100 max-h-[90vh] overflow-y-auto">

        {/* Close */}
        <button
          onClick={onClose}
          className="absolute left-4 top-4 rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition-colors"
        >
          <X className="h-5 w-5" />
        </button>

        {/* Header */}
        <div className="flex flex-col items-center text-center space-y-2 mb-5">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 mb-1">
            {mode === 'forgot' || mode === 'reset' ? (
              <KeyRound className="h-6 w-6" />
            ) : (
              <ShieldCheck className="h-6 w-6" />
            )}
          </div>
          <h2 className="text-xl font-bold text-slate-900">{info.title}</h2>
          <p className="text-xs text-slate-500">{info.subtitle}</p>
        </div>

        {/* Dev OTP hint */}
        {devOtpHint && (
          <div className="mb-4 rounded-xl border border-amber-300 bg-amber-50 p-3 text-center text-xs text-amber-800">
            کد تایید آزمایشی سرور: <strong className="font-mono text-base font-bold text-amber-900">{devOtpHint}</strong>
          </div>
        )}

        {/* ═══ GOOGLE SIGN-IN (login + register modes) ═══ */}
        {showGoogleBtn && (
          <>
            <GoogleSignInButton
              onSuccess={onSuccess}
              onClose={onClose}
              loading={loading}
              setLoading={setLoading}
            />

            {/* Divider */}
            <div className="relative my-5 flex items-center">
              <div className="flex-1 border-t border-slate-200" />
              <span className="mx-3 flex-shrink-0 rounded-full bg-slate-100 px-3 py-0.5 text-[11px] font-bold text-slate-500">
                یا با ایمیل و رمز
              </span>
              <div className="flex-1 border-t border-slate-200" />
            </div>
          </>
        )}

        {/* ══ LOGIN ══ */}
        {mode === 'login' && (
          <form onSubmit={handlePasswordLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">ایمیل</label>
              <div className="relative">
                <input
                  type="email" dir="ltr" placeholder="name@example.com"
                  value={email} onChange={(e) => setEmail(e.target.value)}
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
                  type="password" dir="ltr" placeholder="••••••••"
                  value={password} onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => { setDevOtpHint(null); setOtpCode(''); setMode('forgot'); }}
                className="text-xs text-brand-600 hover:text-brand-700 font-semibold"
              >
                فراموشی کلمه عبور؟
              </button>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال راستی‌آزمایی...' : 'ورود به حساب'}
              <ArrowRight className="h-4 w-4 rotate-180" />
            </button>
            <div className="pt-2 text-center text-xs text-slate-500 flex items-center justify-center gap-2">
              <span>حساب کاربری ندارید؟</span>
              <button type="button" onClick={() => setMode('register')} className="font-bold text-brand-600 hover:text-brand-700">
                ثبت‌نام کنید
              </button>
            </div>
          </form>
        )}

        {/* ══ REGISTER ══ */}
        {mode === 'register' && (
          <form onSubmit={handleRegister} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">ایمیل معتبر</label>
              <div className="relative">
                <input
                  type="email" dir="ltr" placeholder="name@example.com"
                  value={email} onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">تعیین کلمه عبور (حداقل 6 کاراکتر)</label>
              <div className="relative">
                <input
                  type="password" dir="ltr" placeholder="••••••••"
                  value={password} onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-emerald-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-emerald-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال ایجاد حساب...' : 'ثبت‌نام و دریافت کد تایید'}
              <Send className="h-4 w-4" />
            </button>
            <div className="pt-2 text-center text-xs text-slate-500 flex items-center justify-center gap-2">
              <span>قبلاً ثبت‌نام کرده‌اید؟</span>
              <button type="button" onClick={() => setMode('login')} className="font-bold text-brand-600 hover:text-brand-700">
                وارد شوید
              </button>
            </div>
          </form>
        )}

        {/* ══ OTP ══ */}
        {mode === 'otp' && (
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">کد تایید ایمیل شده</label>
              <div className="relative">
                <input
                  type="text" dir="ltr" maxLength={6} placeholder="123456"
                  value={otpCode} onChange={(e) => setOtpCode(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-center text-lg font-bold tracking-widest text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-mono"
                  required autoFocus
                />
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال بررسی کد...' : 'تایید و ورود به سامانه'}
            </button>
            <button type="button" onClick={() => setMode('login')} className="w-full text-center text-xs text-slate-500 hover:text-slate-800 transition-colors">
              بازگشت به فرم ورود
            </button>
          </form>
        )}

        {/* ══ FORGOT ══ */}
        {mode === 'forgot' && (
          <form onSubmit={handleForgotPassword} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">آدرس ایمیل ثبت‌شده</label>
              <div className="relative">
                <input
                  type="email" dir="ltr" placeholder="name@example.com"
                  value={email} onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required autoFocus
                />
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال ارسال کد بازیابی...' : 'ارسال کد بازیابی'}
              <RotateCcw className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => setMode('login')} className="w-full text-center text-xs text-slate-500 hover:text-slate-800 transition-colors">
              بازگشت به صفحه ورود
            </button>
          </form>
        )}

        {/* ══ RESET ══ */}
        {mode === 'reset' && (
          <form onSubmit={handleResetPassword} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">کد بازیابی دریافتی</label>
              <input
                type="text" dir="ltr" maxLength={6} placeholder="123456"
                value={otpCode} onChange={(e) => setOtpCode(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-center text-lg font-bold tracking-widest text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-mono"
                required autoFocus
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">کلمه عبور جدید (حداقل 6 کاراکتر)</label>
              <div className="relative">
                <input
                  type="password" dir="ltr" placeholder="••••••••"
                  value={newPassword} onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              </div>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-emerald-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-emerald-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال تغییر رمز عبور...' : 'تغییر رمز و ورود'}
              <ShieldCheck className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => { setOtpCode(''); setMode('forgot'); }} className="w-full text-center text-xs text-slate-500 hover:text-slate-800 transition-colors">
              ارسال مجدد کد بازیابی
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
