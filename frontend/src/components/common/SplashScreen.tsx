import React, { useEffect, useState } from 'react';
import { useI18n } from '../../i18n';

export interface SplashScreenProps {
  message?: string;
  subMessage?: string;
  fullScreen?: boolean;
  minDurationMs?: number;
  onDismiss?: () => void;
}

export const SplashScreen: React.FC<SplashScreenProps> = ({
  message,
  subMessage,
  fullScreen = true,
  minDurationMs,
  onDismiss,
}) => {
  const { locale } = useI18n();
  const isEn = locale === 'en';

  const displayMessage =
    message ||
    (isEn
      ? 'Initializing IBO-TS Automated Trading Intelligence...'
      : 'در حال راه‌اندازی سامانه معاملات خودکار IBO-TS...');

  const displaySubMessage =
    subMessage ||
    (isEn
      ? 'Connecting to 18 institutional exchanges with <20ms latency...'
      : 'اتصال به 18 صرافی بین‌المللی و داخلی با سرعت زیر 20 میلی‌ثانیه...');

  const [fading, setFading] = useState(false);

  useEffect(() => {
    if (!minDurationMs || !onDismiss) return;
    const timer = setTimeout(() => {
      setFading(true);
      const dismissTimer = setTimeout(onDismiss, 350);
      return () => clearTimeout(dismissTimer);
    }, minDurationMs);
    return () => clearTimeout(timer);
  }, [minDurationMs, onDismiss]);

  const containerClasses = fullScreen
    ? 'fixed inset-0 z-50 flex flex-col items-center justify-center bg-slate-950 text-slate-100 select-none overflow-hidden transition-opacity duration-300 ease-out'
    : 'relative w-full py-16 flex flex-col items-center justify-center bg-slate-950 text-slate-100 select-none overflow-hidden rounded-3xl border border-slate-800';

  return (
    <div
      className={`${containerClasses} ${fading ? 'opacity-0 pointer-events-none' : 'opacity-100'}`}
      dir={isEn ? 'ltr' : 'rtl'}
    >
      {/* Ambient background glow */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden flex items-center justify-center">
        <div className="w-96 h-96 rounded-full bg-brand-600/10 blur-3xl animate-pulse" />
      </div>

      {/* Center Brand Card using Official Asset */}
      <div className="relative z-10 flex flex-col items-center text-center px-6 max-w-sm w-full">
        <div className="relative mb-6">
          <div className="h-20 w-20 rounded-3xl bg-slate-900 border border-slate-800 shadow-2xl flex items-center justify-center p-3">
            <img
              src="/assets/ibots_logo_transparent.png"
              alt="IBO-TS Logo"
              className="h-full w-full object-contain animate-pulse"
              onError={(e) => {
                e.currentTarget.style.display = 'none';
              }}
            />
          </div>
        </div>

        {/* Brand Title */}
        <div className="flex items-center gap-2 mb-2">
          <span className="text-2xl font-black text-white tracking-tight">
            IBO-TS
          </span>
          <span className="px-2 py-0.5 text-[10px] font-mono font-bold bg-brand-600 text-white rounded-md shadow-sm">
            V2.4
          </span>
        </div>

        {/* Status Message */}
        <p className="text-sm font-bold text-slate-200 mb-1 leading-relaxed">
          {displayMessage}
        </p>
        <p className="text-xs text-slate-400 mb-6 font-medium dir-ltr">
          {displaySubMessage}
        </p>

        {/* Standard Tailwind Loading Indicator */}
        <div className="w-48 h-1.5 bg-slate-800 rounded-full overflow-hidden mb-5">
          <div className="h-full bg-brand-500 rounded-full animate-pulse w-full" />
        </div>

        {/* Official Platform Invariants */}
        <div className="flex items-center justify-center gap-3 text-[11px] font-mono text-slate-400">
          <span>18 EXCHANGES</span>
          <span>•</span>
          <span>SHARPE: 12.82</span>
        </div>
      </div>
    </div>
  );
};
