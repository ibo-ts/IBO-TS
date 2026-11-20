import React, { useEffect, useState } from 'react';

export interface SplashScreenProps {
  message?: string;
  subMessage?: string;
  fullScreen?: boolean;
  minDurationMs?: number;
  onDismiss?: () => void;
}

export const SplashScreen: React.FC<SplashScreenProps> = ({
  message = 'در حال راه‌اندازی سامانه معاملات کوانتومی IBO-TS...',
  subMessage = 'Initializing IBO-TS Quantitative Trading Intelligence...',
  fullScreen = true,
  minDurationMs,
  onDismiss,
}) => {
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
    ? 'fixed inset-0 z-50 flex flex-col items-center justify-center bg-slate-950 text-slate-100 select-none overflow-hidden transition-opacity duration-350 ease-out'
    : 'relative w-full py-16 flex flex-col items-center justify-center bg-slate-950 text-slate-100 select-none overflow-hidden rounded-2xl border border-slate-800';

  return (
    <div
      className={`${containerClasses} ${fading ? 'opacity-0 pointer-events-none' : 'opacity-100'}`}
      dir="rtl"
    >
      {/* Background ambient radial glow */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden flex items-center justify-center">
        <div className="w-[500px] h-[500px] rounded-full bg-emerald-500/10 blur-[100px] animate-pulse" />
        <div className="w-[350px] h-[350px] rounded-full bg-cyan-500/10 blur-[80px] -translate-y-8" />
      </div>

      {/* Center Quantum Logo & Orbit Ring */}
      <div className="relative z-10 flex flex-col items-center text-center px-4 max-w-md w-full">
        <div className="relative w-28 h-28 mb-6 flex items-center justify-center">
          {/* Outer rotating dashed orbit ring */}
          <div
            className="absolute inset-0 rounded-full border border-dashed border-cyan-400/40 animate-[spin_12s_linear_infinite]"
            style={{ animationDirection: 'normal' }}
          />
          {/* Inner reverse rotating orbit ring */}
          <div
            className="absolute inset-2 rounded-full border border-dotted border-emerald-400/50 animate-[spin_8s_linear_infinite]"
            style={{ animationDirection: 'reverse' }}
          />
          {/* Halo Glow */}
          <div className="absolute inset-4 rounded-full bg-gradient-to-tr from-cyan-500/20 to-emerald-500/30 blur-md animate-pulse" />

          {/* Core Crest / Logo Icon */}
          <div className="relative z-10 w-16 h-16 rounded-2xl bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 border border-cyan-500/40 shadow-xl shadow-cyan-500/10 flex items-center justify-center">
            <svg
              className="w-10 h-10 text-cyan-400 drop-shadow-[0_0_8px_rgba(6,182,212,0.8)]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <polygon points="12 2 2 7 12 12 22 7 12 2" />
              <polyline points="2 17 12 22 22 17" />
              <polyline points="2 12 12 17 22 12" />
            </svg>
          </div>
        </div>

        {/* Brand Title */}
        <div className="flex items-center gap-2 mb-2">
          <span className="text-2xl font-black tracking-widest bg-gradient-to-r from-cyan-400 via-teal-300 to-emerald-400 bg-clip-text text-transparent">
            IBO-TS
          </span>
          <span className="px-2 py-0.5 text-[10px] font-mono tracking-wider font-bold bg-cyan-950/80 text-cyan-300 border border-cyan-500/40 rounded-full">
            QUANTUM AI
          </span>
        </div>

        {/* Status Message */}
        <p className="text-sm font-medium text-slate-200 mb-1 leading-relaxed">
          {message}
        </p>
        <p className="text-xs font-normal text-slate-400 mb-6 dir-ltr tracking-wide">
          {subMessage}
        </p>

        {/* High-tech Loading Progress Bar */}
        <div className="w-56 h-1.5 bg-slate-900/90 rounded-full overflow-hidden border border-slate-800 relative mb-4 shadow-inner">
          <div
            className="h-full bg-gradient-to-r from-cyan-500 via-teal-400 to-emerald-500 rounded-full animate-[pulse_1.5s_ease-in-out_infinite]"
            style={{
              width: '100%',
              animation: 'shimmerProgress 2s cubic-bezier(0.4, 0, 0.2, 1) infinite',
            }}
          />
        </div>

        {/* Live specs chips */}
        <div className="flex items-center justify-center gap-3 text-[10px] font-mono text-slate-400/90 border-t border-slate-800/80 pt-3">
          <span className="flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping inline-block" />
            18 EXCHANGES
          </span>
          <span>•</span>
          <span>SHARPE: 12.82</span>
          <span>•</span>
          <span>&lt;20ms LATENCY</span>
        </div>
      </div>
    </div>
  );
};

export default SplashScreen;
