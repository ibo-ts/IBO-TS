import React from 'react';
import {
  Download,
  Trophy,
  LayoutDashboard,
  Radio,
  Gem,
  Zap,
  Sliders,
  Headphones,
  Menu,
  Globe
} from 'lucide-react';
import { useI18n } from '../../i18n';

export interface HeaderProps {
  systemStatus?: 'online' | 'degraded' | 'offline';
  title?: string;
  activeTab: string;
  onNavigateTab: (tab: string) => void;
  onOpenDownload?: () => void;
  onOpenMenu?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  systemStatus = 'online',
  title = 'IBO-TS',
  activeTab,
  onNavigateTab,
  onOpenDownload,
  onOpenMenu,
}) => {
  const { locale, setLocale, isApk, t } = useI18n();

  const desktopNavItems = [
    ...(isApk ? [] : [{ id: 'signals', label: t('nav.signals'), icon: Radio }]),
    { id: 'performance', label: t('nav.performance'), icon: Trophy },
    { id: 'dashboard', label: t('nav.dashboard'), icon: LayoutDashboard },
    { id: 'pricing', label: t('nav.pricing'), icon: Gem },
    { id: 'features', label: t('nav.features'), icon: Zap },
    { id: 'settings', label: t('nav.settings'), icon: Sliders },
    { id: 'support', label: t('nav.support'), icon: Headphones },
  ];

  return (
    <div className="sticky top-3 z-40 w-full px-3 sm:px-6 transition-all duration-300">
      <header className="mx-auto max-w-7xl rounded-3xl border border-white/80 dark:border-slate-800/80 bg-white/85 dark:bg-slate-900/85 backdrop-blur-2xl shadow-[0_10px_35px_rgba(0,0,0,0.07)] transition-all">
        <div className="flex h-16 items-center justify-between px-4 sm:px-6">
          {/* Brand & Identity */}
          <div
            onClick={() => onNavigateTab(isApk ? 'performance' : 'signals')}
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
              <div className="hidden h-9 w-9 items-center justify-center rounded-2xl bg-gradient-to-tr from-brand-700 to-indigo-600 text-white shadow-sm font-black text-lg">
                IB
              </div>
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="text-base font-black text-slate-900 dark:text-white tracking-tight leading-none">
                  {title}
                </span>
                <span className="rounded bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 px-1.5 py-0.2 text-[9px] font-black text-white uppercase tracking-wider shadow-sm animate-gradient-flow">
                  V2.4
                </span>
              </div>
              <span className="text-[10px] text-slate-400 font-extrabold font-mono tracking-tight block mt-0.5">
                QUANTITATIVE TRADING PLATFORM
              </span>
            </div>
          </div>

          {/* Unified Integrated Desktop Navigation Bar */}
          <nav className="hidden lg:flex items-center gap-1 bg-slate-100/70 p-1 rounded-2xl border border-slate-200/50 shadow-inner">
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
                  <Icon
                    className={`h-4 w-4 ${
                      isActive ? 'text-brand-600 stroke-[2.5px]' : 'text-slate-400 stroke-2'
                    }`}
                  />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          {/* Actions: Status, Language Switch, Download, Menu Button */}
          <div className="flex items-center gap-2 sm:gap-3">
            {/* Live System Indicator */}
            <div className="hidden md:flex items-center gap-2 rounded-full bg-slate-50 border border-slate-200/80 px-3 py-1 shadow-sm">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  systemStatus === 'online' ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'
                }`}
              />
              <span className="text-[11px] font-black text-slate-700">
                {systemStatus === 'online' ? t('common.online') : 'Checking'}
              </span>
            </div>

            {/* Language Switch Button (FA | EN) */}
            <button
              onClick={() => setLocale(locale === 'fa' ? 'en' : 'fa')}
              className="flex items-center gap-1.5 rounded-2xl border border-slate-200/90 bg-white/90 px-3 py-2 text-xs font-black text-slate-700 shadow-sm hover:border-brand-500 hover:text-brand-600 transition-all"
              title={locale === 'fa' ? 'Switch to English (ibo-ts.com)' : 'تغییر به فارسی (ibo-ts.ir)'}
            >
              <Globe className="h-3.5 w-3.5 text-slate-400" />
              <span className="font-mono">{locale === 'fa' ? 'EN' : 'FA'}</span>
            </button>

            {/* Android APK Download Button (hidden inside APK) */}
            {!isApk && (
              <button
                onClick={() => (onOpenDownload ? onOpenDownload() : onNavigateTab('download'))}
                className="hidden xl:inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-brand-600 via-indigo-600 to-brand-700 animate-gradient-flow text-white px-4 py-2 text-xs font-black shadow-md hover:shadow-lg transition-all transform hover:-translate-y-0.5"
              >
                <Download className="h-4 w-4" />
                <span>{t('nav.download')}</span>
              </button>
            )}

            {/* Menu Hamburger Button */}
            <button
              onClick={onOpenMenu}
              className="flex items-center justify-center h-10 w-10 rounded-2xl border border-slate-200/90 bg-white/90 text-slate-700 shadow-sm hover:border-brand-500 hover:text-brand-600 hover:bg-slate-50 transition-all transform active:scale-95"
              aria-label="Navigation Menu"
              title="Menu"
            >
              <Menu className="h-5 w-5" />
            </button>
          </div>
        </div>
      </header>
    </div>
  );
};
