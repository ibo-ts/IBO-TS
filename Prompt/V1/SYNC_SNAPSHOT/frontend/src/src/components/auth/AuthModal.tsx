import React, { useState } from 'react';
import { AuthService } from '../../services/auth';
import { dispatchToast } from '../../services/toast';
import { X, Lock, ArrowRight, ShieldCheck, Mail, Smartphone } from 'lucide-react';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export const AuthModal: React.FC<AuthModalProps> = ({ isOpen, onClose, onSuccess }) => {
  const [step, setStep] = useState<'input' | 'otp'>('input');
  const [identifier, setIdentifier] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleSendOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!identifier.trim()) {
      dispatchToast('لطفاً ایمیل یا شماره موبایل خود را وارد کنید', 'warning');
      return;
    }

    setLoading(true);
    try {
      const res = await AuthService.requestOtp(identifier.trim());
      dispatchToast(res.message, 'success');
      setStep('otp');
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'خطا در برقراری ارتباط';
      dispatchToast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otpCode.trim() || otpCode.length < 4) {
      dispatchToast('کد تایید معتبر ۴ الی ۶ رقمی را وارد کنید', 'warning');
      return;
    }

    setLoading(true);
    try {
      await AuthService.verifyOtp(identifier.trim(), otpCode.trim());
      dispatchToast('ورود موفقیت‌آمیز بود', 'success');
      onSuccess();
      onClose();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'کد نامعتبر است';
      dispatchToast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm animate-fade-in">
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
            {step === 'input' ? 'ورود یا ثبت‌نام در IBO-TS' : 'تایید کد یکبار مصرف'}
          </h2>
          <p className="text-xs text-slate-500">
            {step === 'input'
              ? 'برای دسترسی به سیگنال‌ها و اتصال صرافی وارد شوید'
              : `کد ارسال شده به ${identifier} را وارد کنید`}
          </p>
        </div>

        {/* Step 1: Target Input */}
        {step === 'input' ? (
          <form onSubmit={handleSendOtp} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                ایمیل یا شماره موبایل
              </label>
              <div className="relative">
                <input
                  type="text"
                  dir="ltr"
                  placeholder="name@example.com یا 0912..."
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                />
                <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
                  {identifier.includes('@') ? (
                    <Mail className="h-4 w-4" />
                  ) : (
                    <Smartphone className="h-4 w-4" />
                  )}
                </div>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-brand-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال ارسال...' : 'ارسال کد یکبار مصرف (OTP)'}
              <ArrowRight className="h-4 w-4 rotate-180" />
            </button>
          </form>
        ) : (
          /* Step 2: OTP Verification */
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                کد تایید پیامک/ایمیل شده
              </label>
              <div className="relative">
                <input
                  type="text"
                  dir="ltr"
                  maxLength={6}
                  placeholder="123456"
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-center text-lg font-bold tracking-widest text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 font-sans"
                  required
                  autoFocus
                />
                <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
                  <Lock className="h-4 w-4" />
                </div>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-emerald-600 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-emerald-500 focus:outline-none disabled:opacity-50 transition-colors"
            >
              {loading ? 'در حال راستی‌آزمایی...' : 'تایید و ورود'}
            </button>

            <button
              type="button"
              onClick={() => setStep('input')}
              className="w-full text-center text-xs text-slate-500 hover:text-slate-800 transition-colors"
            >
              تغییر شماره یا ایمیل
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
