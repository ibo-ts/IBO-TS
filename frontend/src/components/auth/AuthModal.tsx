import React, { useState, useEffect, useCallback } from 'react';
import { AuthService } from '../../services/auth';
import { dispatchToast } from '../../services/toast';
import { useI18n } from '../../i18n';
import { X, Lock, ArrowRight, ShieldCheck, Mail, Send, KeyRound, RotateCcw } from '../common/TailwindIcons';

export const isGoogleAuthAllowed = (_overrideHost?: string): boolean => {
  return true;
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
  isEn: boolean;
}> = ({ onSuccess, onClose, loading, setLoading, isEn }) => {
  const [clientId, setClientId] = useState('');

  useEffect(() => {
    fetch('/api/v1/auth/google/config')
      .then((r) => r.json())
      .then((d) => {
        if (d.client_id) setClientId(d.client_id);
      })
      .catch(() => {});
  }, []);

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
          dispatchToast(isEn ? 'Google sign-in successful.' : 'ورود با Google با موفقیت انجام شد.', 'success');
          onSuccess();
          onClose();
        } else if (res.status === 409) {
          dispatchToast(
            isEn ? 'Email already registered with password — please sign in with email.' : 'این ایمیل با رمز عبور ثبت شده — لطفاً با ایمیل و رمز وارد شوید.',
            'warning'
          );
        } else {
          dispatchToast(data.detail || (isEn ? 'Google sign-in failed.' : 'ورود با گوگل ناموفق بود.'), 'error');
        }
      } catch {
        dispatchToast(isEn ? 'Network error' : 'خطای ارتباط با سرور', 'error');
      } finally {
        setLoading(false);
      }
    },
    [onSuccess, onClose, setLoading, isEn]
  );

  useEffect(() => {
    if (!clientId) return;

    const initGSI = () => {
      if (!window.google?.accounts?.id) return;
      try {
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: handleCredentialResponse,
          ux_mode: 'popup',
          cancel_on_tap_outside: true,
        });
      } catch {}
    };

    if (window.google?.accounts?.id) {
      initGSI();
      return;
    }

    const existing = document.getElementById('gsi-script');
    if (!existing) {
      const script = document.createElement('script');
      script.id = 'gsi-script';
      script.src = 'https://accounts.google.com/gsi/client';
      script.async = true;
      script.defer = true;
      script.onload = initGSI;
      document.head.appendChild(script);
    }
  }, [clientId, handleCredentialResponse]);

  const handleStartGoogle = () => {
    setLoading(true);
    window.location.href = '/api/v1/auth/google/start';
  };

  return (
    <button
      type="button"
      onClick={handleStartGoogle}
      disabled={loading}
      className="w-full flex items-center justify-center gap-2.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 py-2.5 px-3 text-xs font-bold text-slate-800 shadow-sm transition-all disabled:opacity-50"
    >
      <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24">
        <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
        <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
        <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
        <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
      </svg>
      <span>{isEn ? 'Google' : 'ورود با Google'}</span>
    </button>
  );
};

// ── GitHub Sign-In Button Component ─────────────────────────────────────────
const GitHubSignInButton: React.FC<{
  loading: boolean;
  setLoading: (v: boolean) => void;
  isEn: boolean;
}> = ({ loading, setLoading, isEn }) => {
  const handleGitHubClick = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/v1/auth/github/config');
      if (res.ok) {
        const data = await res.json();
        if (data.configured) {
          window.location.href = '/api/v1/auth/github/start';
          return;
        }
      }
      dispatchToast(
        isEn
          ? 'GitHub sign-in is not configured on this server yet.'
          : 'ورود با گیت‌هاب هنوز روی این سرور پیکربندی نشده است.',
        'warning'
      );
    } catch {
      dispatchToast(isEn ? 'Network error' : 'خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      type="button"
      onClick={handleGitHubClick}
      disabled={loading}
      className="w-full flex items-center justify-center gap-2.5 rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 py-2.5 px-3 text-xs font-bold text-white shadow-sm transition-all disabled:opacity-50"
    >
      <svg className="h-4 w-4 shrink-0 fill-current text-white" viewBox="0 0 24 24">
        <path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z" />
      </svg>
      <span>{isEn ? 'GitHub' : 'ورود با GitHub'}</span>
    </button>
  );
};

// ── Main AuthModal ───────────────────────────────────────────────────────────
export const AuthModal: React.FC<AuthModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  initialMode = 'login',
}) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [devOtpHint, setDevOtpHint] = useState<string | null>(null);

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

  if (!isOpen) return null;

  const headerInfo = {
    login: {
      title: isEn ? 'Sign In to IBO-TS' : 'ورود به حساب IBO-TS',
      subtitle: isEn ? 'Sign in to connect exchanges and launch the trading bot' : 'برای اتصال صرافی و اجرای ربات وارد شوید',
    },
    register: {
      title: isEn ? 'Create an Account' : 'ثبت‌نام حساب کاربری',
      subtitle: isEn ? 'Create your new trading account in seconds' : 'حساب کاربری جدید خود را در چند ثانیه بسازید',
    },
    otp: {
      title: isEn ? 'Email Verification' : 'تایید کد یکبار مصرف',
      subtitle: isEn ? `Enter the verification code sent to ${email}` : `کد تایید ارسال شده به ${email} را وارد کنید`,
    },
    forgot: {
      title: isEn ? 'Reset Password' : 'بازیابی کلمه عبور',
      subtitle: isEn ? 'Enter your email to receive a password recovery code' : 'ایمیل خود را وارد کنید تا کد بازیابی ارسال شود',
    },
    reset: {
      title: isEn ? 'Set New Password' : 'تعیین کلمه عبور جدید',
      subtitle: isEn ? `Enter the code sent to ${email} and your new password` : `کد دریافتی روی ${email} و رمز جدید را وارد کنید`,
    },
  };

  // ── Login ──────────────────────────────────────────────────────────────────
  const handlePasswordLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password.trim()) {
      dispatchToast(isEn ? 'Please enter email and password' : 'لطفاً ایمیل و رمز عبور را وارد فرمایید', 'warning');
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
        dispatchToast(isEn ? 'Signed in successfully.' : 'ورود با موفقیت انجام شد.', 'success');
        onSuccess();
        onClose();
      } else if (res.ok && data.status === 'pending_verification') {
        dispatchToast(data.message || (isEn ? 'Account requires verification.' : 'حساب کاربری نیازمند تایید کد است.'), 'info');
        if (data.dev_otp) { setDevOtpHint(data.dev_otp); setOtpCode(data.dev_otp); }
        setMode('otp');
      } else {
        dispatchToast(data.detail || (isEn ? 'Invalid email or password.' : 'ایمیل یا کلمه عبور نادرست است.'), 'error');
      }
    } catch {
      dispatchToast(isEn ? 'Server connection error' : 'خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  // ── Register ───────────────────────────────────────────────────────────────
  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password.trim()) {
      dispatchToast(isEn ? 'Please enter your email and password' : 'لطفاً ایمیل و رمز عبور دلخواه را وارد فرمایید', 'warning');
      return;
    }
    if (password.length < 6) {
      dispatchToast(isEn ? 'Password must be at least 6 characters' : 'طول کلمه عبور باید حداقل 6 کاراکتر باشد', 'warning');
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
        dispatchToast(data.message || (isEn ? 'Verification code sent to your email.' : 'کد تایید به ایمیل شما ارسال شد.'), 'success');
        if (data.dev_otp) { setDevOtpHint(data.dev_otp); setOtpCode(data.dev_otp); }
        setMode('otp');
      } else {
        dispatchToast(data.detail || (isEn ? 'Registration error' : 'خطا در ثبت‌نام کاربر'), 'error');
      }
    } catch {
      dispatchToast(isEn ? 'Server connection error' : 'خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  // ── OTP Verify ─────────────────────────────────────────────────────────────
  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otpCode.trim() || otpCode.length < 4) {
      dispatchToast(isEn ? 'Enter valid verification code' : 'کد تایید معتبر 4 الی 6 رقمی را وارد فرمایید', 'warning');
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
        dispatchToast(isEn ? 'Account verified successfully.' : 'حساب شما با موفقیت تایید و وارد شدید.', 'success');
        onSuccess();
        onClose();
      } else {
        dispatchToast(data.detail || (isEn ? 'Invalid or expired code.' : 'کد تایید وارد شده نامعتبر یا منقضی شده است.'), 'error');
      }
    } catch {
      dispatchToast(isEn ? 'Server connection error' : 'خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  // ── Forgot Password ─────────────────────────────────────────────────────────
  const handleForgotPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim()) {
      dispatchToast(isEn ? 'Please enter your email address' : 'لطفاً آدرس ایمیل خود را وارد فرمایید', 'warning');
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
        dispatchToast(data.message || (isEn ? 'Reset code sent to your email.' : 'کد بازیابی به ایمیل شما ارسال شد.'), 'success');
        if (data.dev_otp) { setDevOtpHint(data.dev_otp); setOtpCode(data.dev_otp); }
        setMode('reset');
      } else {
        dispatchToast(data.detail || (isEn ? 'Failed to send reset code.' : 'ارسال کد بازیابی با خطا مواجه شد.'), 'error');
      }
    } catch {
      dispatchToast(isEn ? 'Server connection error' : 'خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  // ── Reset Password ──────────────────────────────────────────────────────────
  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otpCode.trim() || otpCode.length < 4) {
      dispatchToast(isEn ? 'Enter valid reset code' : 'کد بازیابی معتبر را وارد فرمایید', 'warning');
      return;
    }
    if (!newPassword.trim() || newPassword.length < 6) {
      dispatchToast(isEn ? 'Password must be at least 6 characters' : 'کلمه عبور جدید باید حداقل 6 کاراکتر باشد', 'warning');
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
        dispatchToast(isEn ? 'Password reset successfully. Signed in.' : 'رمز عبور با موفقیت تغییر یافت. وارد شدید.', 'success');
        onSuccess();
        onClose();
      } else if (res.ok) {
        dispatchToast(data.message || (isEn ? 'Password reset successfully. Please log in.' : 'رمز عبور با موفقیت تغییر کرد. لطفاً وارد شوید.'), 'success');
        setMode('login');
      } else {
        dispatchToast(data.detail || (isEn ? 'Invalid or expired code.' : 'کد وارد شده نامعتبر یا منقضی شده است.'), 'error');
      }
    } catch {
      dispatchToast(isEn ? 'Server connection error' : 'خطای ارتباط با سرور', 'error');
    } finally {
      setLoading(false);
    }
  };

  const info = headerInfo[mode];
  const showSocialAuth = mode === 'login' || mode === 'register';

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm animate-fade-in font-sans">
      <div className="relative w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl border border-slate-100 max-h-[90vh] overflow-y-auto">

        {/* Close */}
        <button
          onClick={onClose}
          className="absolute rtl:left-4 ltr:right-4 top-4 rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition-colors"
          aria-label="Close"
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
            {isEn ? 'Test Verification Code: ' : 'کد تایید آزمایشی سرور: '}
            <strong className="font-mono text-base font-bold text-amber-900">{devOtpHint}</strong>
          </div>
        )}

        {/* ═══ SOCIAL SIGN-IN: GOOGLE & GITHUB (login + register modes) ═══ */}
        {showSocialAuth && (
          <>
            <div className="grid grid-cols-2 gap-2.5 w-full">
              <GoogleSignInButton
                onSuccess={onSuccess}
                onClose={onClose}
                loading={loading}
                setLoading={setLoading}
                isEn={isEn}
              />
              <GitHubSignInButton
                loading={loading}
                setLoading={setLoading}
                isEn={isEn}
              />
            </div>

            {/* Divider */}
            <div className="relative my-4 flex items-center">
              <div className="flex-1 border-t border-slate-200" />
              <span className="mx-3 flex-shrink-0 rounded-full bg-slate-100 px-3 py-0.5 text-[11px] font-bold text-slate-500">
                {isEn ? 'or with email & password' : 'یا با ایمیل و رمز'}
              </span>
              <div className="flex-1 border-t border-slate-200" />
            </div>
          </>
        )}

        {/* ══ LOGIN ══ */}
        {mode === 'login' && (
          <form onSubmit={handlePasswordLogin} className="space-y-4">
            <div>
              <label className="flex items-center justify-between text-xs font-semibold text-slate-700 mb-1.5">
                <span>{isEn ? 'Email' : 'ایمیل'}</span>
                <span className="text-[11px] font-mono text-slate-400">name@example.com</span>
              </label>
              <div className="relative">
                <input
                  type="email" dir="ltr" placeholder="name@example.com"
                  value={email} onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans text-left"
                  required
                />
                <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 pointer-events-none" />
              </div>
            </div>
            <div>
              <label className="flex items-center justify-between text-xs font-semibold text-slate-700 mb-1.5">
                <span>{isEn ? 'Password' : 'کلمه عبور'}</span>
              </label>
              <div className="relative">
                <input
                  type="password" dir="ltr" placeholder="••••••••"
                  value={password} onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans text-left"
                  required
                />
                <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 pointer-events-none" />
              </div>
            </div>
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => { setDevOtpHint(null); setOtpCode(''); setMode('forgot'); }}
                className="text-xs text-brand-600 hover:text-brand-700 font-semibold"
              >
                {isEn ? 'Forgot Password?' : 'فراموشی کلمه عبور؟'}
              </button>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? (isEn ? 'Verifying...' : 'در حال راستی‌آزمایی...') : (isEn ? 'Sign In' : 'ورود به حساب')}
              <ArrowRight className={`h-4 w-4 ${isEn ? '' : 'rotate-180'}`} />
            </button>
            <div className="pt-2 text-center text-xs text-slate-500 flex items-center justify-center gap-2">
              <span>{isEn ? "Don't have an account?" : 'حساب کاربری ندارید؟'}</span>
              <button type="button" onClick={() => setMode('register')} className="font-bold text-brand-600 hover:text-brand-700">
                {isEn ? 'Sign Up' : 'ثبت‌نام کنید'}
              </button>
            </div>
          </form>
        )}

        {/* ══ REGISTER ══ */}
        {mode === 'register' && (
          <form onSubmit={handleRegister} className="space-y-4">
            <div>
              <label className="flex items-center justify-between text-xs font-semibold text-slate-700 mb-1.5">
                <span>{isEn ? 'Valid Email' : 'ایمیل معتبر'}</span>
                <span className="text-[11px] font-mono text-slate-400">name@example.com</span>
              </label>
              <div className="relative">
                <input
                  type="email" dir="ltr" placeholder="name@example.com"
                  value={email} onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans text-left"
                  required
                />
                <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 pointer-events-none" />
              </div>
            </div>
            <div>
              <label className="flex items-center justify-between text-xs font-semibold text-slate-700 mb-1.5">
                <span>{isEn ? 'Set Password' : 'تعیین کلمه عبور'}</span>
                <span className="text-[11px] text-slate-400">{isEn ? '(min 6 chars)' : '(حداقل 6 کاراکتر)'}</span>
              </label>
              <div className="relative">
                <input
                  type="password" dir="ltr" placeholder="••••••••"
                  value={password} onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans text-left"
                  required
                />
                <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 pointer-events-none" />
              </div>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-emerald-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-emerald-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? (isEn ? 'Creating Account...' : 'در حال ایجاد حساب...') : (isEn ? 'Register & Get Code' : 'ثبت‌نام و دریافت کد تایید')}
              <Send className="h-4 w-4" />
            </button>
            <div className="pt-2 text-center text-xs text-slate-500 flex items-center justify-center gap-2">
              <span>{isEn ? 'Already registered?' : 'قبلاً ثبت‌نام کرده‌اید؟'}</span>
              <button type="button" onClick={() => setMode('login')} className="font-bold text-brand-600 hover:text-brand-700">
                {isEn ? 'Sign In' : 'وارد شوید'}
              </button>
            </div>
          </form>
        )}

        {/* ══ OTP ══ */}
        {mode === 'otp' && (
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                {isEn ? 'Verification Code from Email' : 'کد تایید ایمیل شده'}
              </label>
              <div className="relative">
                <input
                  type="text" dir="ltr" maxLength={6} placeholder="123456"
                  value={otpCode} onChange={(e) => setOtpCode(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-center text-lg font-bold tracking-widest text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-mono"
                  required autoFocus
                />
              </div>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? (isEn ? 'Verifying code...' : 'در حال بررسی کد...') : (isEn ? 'Verify & Continue' : 'تایید و ورود به سامانه')}
            </button>
            <button type="button" onClick={() => setMode('login')} className="w-full text-center text-xs text-slate-500 hover:text-slate-800 transition-colors">
              {isEn ? 'Back to Sign In' : 'بازگشت به فرم ورود'}
            </button>
          </form>
        )}

        {/* ══ FORGOT ══ */}
        {mode === 'forgot' && (
          <form onSubmit={handleForgotPassword} className="space-y-4">
            <div>
              <label className="flex items-center justify-between text-xs font-semibold text-slate-700 mb-1.5">
                <span>{isEn ? 'Registered Email Address' : 'آدرس ایمیل ثبت‌شده'}</span>
                <span className="text-[11px] font-mono text-slate-400">name@example.com</span>
              </label>
              <div className="relative">
                <input
                  type="email" dir="ltr" placeholder="name@example.com"
                  value={email} onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans text-left"
                  required autoFocus
                />
                <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 pointer-events-none" />
              </div>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? (isEn ? 'Sending code...' : 'در حال ارسال کد بازیابی...') : (isEn ? 'Send Reset Code' : 'ارسال کد بازیابی')}
              <RotateCcw className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setMode('login')}
              className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-yellow-400 hover:bg-yellow-300 active:bg-yellow-500 text-slate-950 px-4 py-2 text-xs font-black shadow-md border border-yellow-500/30 transition-all hover:scale-[1.01] active:scale-[0.99]"
            >
              {isEn ? 'Back to Sign In' : 'بازگشت به صفحه ورود'}
            </button>
          </form>
        )}

        {/* ══ RESET ══ */}
        {mode === 'reset' && (
          <form onSubmit={handleResetPassword} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                {isEn ? 'Received Reset Code' : 'کد بازیابی دریافتی'}
              </label>
              <input
                type="text" dir="ltr" maxLength={6} placeholder="123456"
                value={otpCode} onChange={(e) => setOtpCode(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-center text-lg font-bold tracking-widest text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-mono"
                required autoFocus
              />
            </div>
            <div>
              <label className="flex items-center justify-between text-xs font-semibold text-slate-700 mb-1.5">
                <span>{isEn ? 'New Password' : 'کلمه عبور جدید'}</span>
                <span className="text-[11px] text-slate-400">{isEn ? '(min 6 chars)' : '(حداقل 6 کاراکتر)'}</span>
              </label>
              <div className="relative">
                <input
                  type="password" dir="ltr" placeholder="••••••••"
                  value={newPassword} onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 pl-11 pr-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans text-left"
                  required
                />
                <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 pointer-events-none" />
              </div>
            </div>
            <button
              type="submit" disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-emerald-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-emerald-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? (isEn ? 'Updating password...' : 'در حال تغییر رمز عبور...') : (isEn ? 'Set Password & Sign In' : 'تغییر رمز و ورود')}
              <ShieldCheck className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => { setOtpCode(''); setMode('forgot'); }} className="w-full text-center text-xs text-slate-500 hover:text-slate-800 transition-colors">
              {isEn ? 'Resend Reset Code' : 'ارسال مجدد کد بازیابی'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
