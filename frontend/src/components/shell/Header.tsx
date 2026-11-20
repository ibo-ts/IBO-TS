import React from 'react';
import {
  Download,
  Menu,
  Globe,
  Gem
} from '../common/TailwindIcons';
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
  activeTab = 'dashboard',
  onNavigateTab,
  onOpenDownload,
  onOpenMenu,
}) => {
  const { locale, setLocale, isApk, t } = useI18n();

  return (
    <div className="sticky top-3 z-40 w-full px-3 sm:px-6 transition-all duration-300">
      <header className="mx-auto max-w-7xl rounded-3xl border border-slate-200/80 bg-white/95 backdrop-blur-2xl shadow-[0_10px_35px_rgba(0,0,0,0.05)] transition-all">
        <div className="flex h-16 items-center justify-between px-4 sm:px-6">
          {/* Brand & Identity */}
          <div
            onClick={() => onNavigateTab('dashboard')}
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
                <span className="text-base font-black text-slate-900 tracking-tight leading-none">
                  {title}
                </span>
                <span className="rounded bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 px-1.5 py-0.5 text-[9px] font-black text-white uppercase tracking-wider shadow-sm animate-gradient-flow">
                  V2.4
                </span>
              </div>
              <span className="text-[10px] text-slate-500 font-extrabold font-mono tracking-tight block mt-0.5">
                QUANTITATIVE TRADING PLATFORM
              </span>
            </div>
          </div>

          {/* Wide Navigation Bar Hidden - Full Minimalist Focus with Menu drawer */}
          <div className="hidden" />

          {/* Actions: Status, Language Switch, Download, Menu Button */}
          <div className="flex items-center gap-2 sm:gap-3">
            {/* Live System Indicator */}
            <div className="hidden sm:flex items-center gap-2 rounded-full bg-slate-50 border border-slate-200/80 px-3 py-1 shadow-sm">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  systemStatus === 'online' ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'
                }`}
              />
              <span className="text-[11px] font-black text-slate-700">
                {systemStatus === 'online' ? t('common.online') : 'Checking'}
              </span>
            </div>

            {/* Affiliate 15% Quick Action */}
            <button
              onClick={() => onNavigateTab('affiliate')}
              className={`hidden md:inline-flex items-center gap-1.5 rounded-2xl px-3 py-2 text-xs font-black transition-all cursor-pointer ${
                activeTab === 'affiliate'
                  ? 'bg-emerald-600 text-white shadow-md shadow-emerald-500/20'
                  : 'border border-emerald-200/90 bg-emerald-50/70 text-emerald-800 hover:bg-emerald-100 hover:border-emerald-300'
              }`}
              title={locale === 'fa' ? 'همکاری در فروش و دریافت 15% پورسانت آنی' : '15% Instant Crypto Affiliate Commission'}
            >
              <Gem className="h-4 w-4 text-emerald-600" />
              <span>{locale === 'fa' ? 'همکاری در فروش (15%)' : 'Affiliate (15%)'}</span>
            </button>

            {/* Language Switch Button (FA | EN) with Automatic Domain Redirect */}
            {/* Language Switcher - strictly hidden inside APK */}
            {!isApk && (
              <button
                onClick={() => setLocale(locale === 'fa' ? 'en' : 'fa')}
                className="flex items-center gap-1.5 rounded-2xl border border-slate-200/90 bg-gradient-to-r from-white to-slate-50 px-3 py-2 text-xs font-black text-slate-800 shadow-sm hover:border-brand-500 hover:text-brand-600 transition-all cursor-pointer"
                title={locale === 'fa' ? 'Switch to English (ibo-ts.com)' : 'تغییر به فارسی (ibo-ts.ir)'}
              >
                <Globe className="h-4 w-4 text-brand-600" />
                <span className="font-mono font-black">{locale === 'fa' ? 'EN' : 'FA'}</span>
              </button>
            )}

            {/* Android APK Download Button (hidden inside APK) */}
            {!isApk && (
              <button
                onClick={() => (onOpenDownload ? onOpenDownload() : onNavigateTab('download'))}
                className="hidden sm:inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow text-white px-4 py-2 text-xs font-black shadow-md hover:shadow-lg transition-all transform hover:-translate-y-0.5 cursor-pointer"
              >
                <Download className="h-4 w-4" />
                <span>{t('nav.download')}</span>
              </button>
            )}

            {/* Menu Hamburger Button */}
            <button
              onClick={onOpenMenu}
              className="flex items-center justify-center h-10 w-10 rounded-2xl border border-slate-200/90 bg-white text-slate-800 shadow-sm hover:border-brand-500 hover:text-brand-600 hover:bg-slate-50 transition-all transform active:scale-95 cursor-pointer"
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
