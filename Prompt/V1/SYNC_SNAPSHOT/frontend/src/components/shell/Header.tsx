import React from 'react';
import {
  Download,
  Trophy,
  LayoutDashboard,
  Radio,
  Gem,
  Zap,
  Sliders,
  Headphones
} from 'lucide-react';

export interface HeaderProps {
  systemStatus?: 'online' | 'degraded' | 'offline';
  title?: string;
  activeTab: string;
  onNavigateTab: (tab: string) => void;
  onOpenDownload?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  systemStatus = 'online',
  title = 'IBO-TS',
  activeTab,
  onNavigateTab,
  onOpenDownload,
}) => {
  const desktopNavItems = [
    { id: 'signals', label: 'سیگنال‌ها', icon: Radio },
    { id: 'performance', label: 'کارنامه و عملکرد', icon: Trophy },
    { id: 'dashboard', label: 'داشبورد', icon: LayoutDashboard },
    { id: 'pricing', label: 'پلن‌های اشتراک', icon: Gem },
    { id: 'features', label: 'امکانات', icon: Zap },
    { id: 'settings', label: 'تنظیمات', icon: Sliders },
    { id: 'support', label: 'پشتیبانی', icon: Headphones },
  ];

  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-200/80 bg-white/90 backdrop-blur-md supports-[backdrop-filter]:bg-white/75 shadow-sm transition-all duration-300">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        {/* Brand & Identity */}
        <div
          onClick={() => onNavigateTab('signals')}
          className="flex items-center gap-3 cursor-pointer group"
        >
          <div className="relative">
            <img
              src="/assets/ibots_logo_transparent.png"
              alt="IBO-TS Logo"
              className="h-9 w-9 object-contain transform group-hover:scale-105 transition-transform duration-200"
              onError={(e) => {
                e.currentTarget.style.display = 'none';
                if (e.currentTarget.nextElementSibling) {
                  (e.currentTarget.nextElementSibling as HTMLElement).style.display = 'flex';
                }
              }}
            />
            <div className="hidden h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-tr from-brand-700 to-indigo-600 text-white shadow-sm font-black text-lg">
              IB
            </div>
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="text-base font-black text-slate-900 tracking-tight leading-none">
                {title}
              </span>
              <span className="rounded bg-gradient-to-r from-brand-600 to-indigo-600 px-1.5 py-0.2 text-[9px] font-black text-white uppercase tracking-wider">
                V2.4
              </span>
            </div>
            <span className="text-[10px] text-slate-400 font-extrabold font-mono tracking-tight block mt-0.5">
              QUANTITATIVE TRADING PLATFORM
            </span>
          </div>
        </div>

        {/* Unified Integrated Desktop Navigation Bar */}
        <nav className="hidden lg:flex items-center gap-1 bg-slate-100/80 p-1 rounded-2xl border border-slate-200/60 shadow-inner">
          {desktopNavItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onNavigateTab(item.id)}
                className={`relative flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-black transition-all duration-200 overflow-hidden ${
                  isActive
                    ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-200/80 glow-active-pill'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-white/60'
                }`}
              >
                {isActive && (
                  <span className="absolute bottom-0 inset-x-2 h-0.5 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-full" />
                )}
                <Icon className={`h-4 w-4 ${isActive ? 'text-brand-600 stroke-[2.5px]' : 'text-slate-400 stroke-2'}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Live System Indicator & Android APK Button */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 rounded-full bg-slate-50 border border-slate-200 px-3 py-1 shadow-sm">
            <span
              className={`h-2.5 w-2.5 rounded-full ${
                systemStatus === 'online'
                  ? 'bg-emerald-500 animate-pulse'
                  : 'bg-amber-500'
              }`}
            />
            <span className="text-[11px] font-black text-slate-700">
              {systemStatus === 'online' ? 'سیستم برخط' : 'بررسی اتصال'}
            </span>
          </div>

          <button
            onClick={() => (onOpenDownload ? onOpenDownload() : onNavigateTab('download'))}
            className="hidden sm:inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 via-indigo-600 to-brand-700 animate-gradient-flow text-white px-4 py-2 text-xs font-black shadow-md hover:shadow-lg transition-all transform hover:-translate-y-0.5"
          >
            <Download className="h-4 w-4" />
            <span>دریافت نسخه اندروید</span>
          </button>
        </div>
      </div>
    </header>
  );
};
