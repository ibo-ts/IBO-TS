import React from 'react';
import { Download } from 'lucide-react';

interface HeaderProps {
  systemStatus?: 'online' | 'degraded' | 'offline';
  title?: string;
  onOpenDownload?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  systemStatus = 'online',
  title = 'IBO-TS Trader',
  onOpenDownload,
}) => {
  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-200 bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/80">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6">
        {/* Brand & Identity */}
        <div className="flex items-center gap-3">
          <img
            src="/assets/ibots_logo_transparent.png"
            alt="IBO-TS Logo"
            className="h-9 w-9 object-contain"
            onError={(e) => {
              e.currentTarget.style.display = 'none';
              if (e.currentTarget.nextElementSibling) {
                (e.currentTarget.nextElementSibling as HTMLElement).style.display = 'flex';
              }
            }}
          />
          <div className="hidden h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm shadow-brand-500/20 font-bold text-lg">
            IB
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-900 tracking-tight leading-none">{title}</h1>
            <span className="text-[11px] text-slate-500 font-medium font-sans">Multi-Exchange Trading Platform</span>
          </div>
        </div>

        {/* Live System Indicator & Controls */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
            <span
              className={`h-2 w-2 rounded-full ${
                systemStatus === 'online'
                  ? 'bg-emerald-500 animate-pulse'
                  : systemStatus === 'degraded'
                  ? 'bg-amber-500'
                  : 'bg-red-500'
              }`}
            />
            <span className="font-sans text-[11px]">
              {systemStatus === 'online' ? 'سیستم آنلاین' : 'بررسی اتصال'}
            </span>
          </div>

          <button
            onClick={onOpenDownload}
            className="hidden sm:flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
          >
            <Download className="h-3.5 w-3.5 text-slate-500" />
            <span>دریافت نسخه اندروید</span>
          </button>
        </div>
      </div>
    </header>
  );
};
