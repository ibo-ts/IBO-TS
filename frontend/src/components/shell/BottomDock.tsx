import React from 'react';
import {
  Trophy,
  LayoutDashboard,
  Radio,
  Gem,
  Headphones
} from '../common/TailwindIcons';
import { useI18n } from '../../i18n';

interface BottomDockProps {
  activeTab?: string;
  onNavigateTab: (tab: string) => void;
  isApk?: boolean;
  isLoggedIn?: boolean;
  onLogout?: () => void;
  onOpenMenu?: () => void;
}

export const BottomDock: React.FC<BottomDockProps> = ({
  activeTab = 'dashboard',
  onNavigateTab,
}) => {
  const { locale, t } = useI18n();

  return (
    <nav className="fixed bottom-4 inset-x-0 mx-auto w-[94%] sm:w-auto sm:min-w-[500px] max-w-xl z-50 rounded-3xl border border-blue-200/90 bg-white/95 backdrop-blur-2xl shadow-[0_16px_50px_rgba(2,132,199,0.18)] p-1.5 pb-safe transition-all hover:shadow-[0_20px_60px_rgba(2,132,199,0.25)]">
      <div className="flex h-14 items-center justify-around px-2 gap-1 sm:gap-2">
        {/* 1. کارنامه (Performance) */}
        <button
          onClick={() => onNavigateTab('performance')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-all duration-200 relative ${
            activeTab === 'performance'
              ? 'text-slate-900 font-black'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {activeTab === 'performance' && (
            <span className="absolute -top-1 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-full shadow-sm shadow-brand-500/50" />
          )}
          <Trophy
            className={`h-5 w-5 ${
              activeTab === 'performance' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'
            }`}
          />
          <span
            className={`text-[10px] leading-none tracking-tight ${
              activeTab === 'performance' ? 'font-black text-slate-900' : 'font-bold'
            }`}
          >
            {t('dock.performance')}
          </span>
        </button>

        {/* 2. ربات اتوتریدر (Bot Trader) */}
        <button
          onClick={() => onNavigateTab('signals')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-all duration-200 relative ${
            activeTab === 'signals'
              ? 'text-slate-900 font-black'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {activeTab === 'signals' && (
            <span className="absolute -top-1 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-full shadow-sm shadow-brand-500/50" />
          )}
          <Radio
            className={`h-5 w-5 ${
              activeTab === 'signals' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'
            }`}
          />
          <span
            className={`text-[10px] leading-none tracking-tight ${
              activeTab === 'signals' ? 'font-black text-slate-900' : 'font-bold'
            }`}
          >
            {locale === 'fa' ? 'ربات خودکار' : 'Auto Bot'}
          </span>
        </button>

        {/* 3. داشبورد (Dashboard / Prominent Center) */}
        <button
          onClick={() => onNavigateTab('dashboard')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-all duration-200 relative ${
            activeTab === 'dashboard'
              ? 'text-slate-900 font-black'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {activeTab === 'dashboard' && (
            <span className="absolute -top-1 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-full shadow-sm shadow-brand-500/50" />
          )}
          <div
            className={`flex items-center justify-center ${
              activeTab === 'dashboard'
                ? 'p-1 rounded-xl bg-gradient-to-br from-brand-50 to-indigo-50 border border-brand-200/80 shadow-sm'
                : ''
            }`}
          >
            <LayoutDashboard
              className={`h-5 w-5 ${
                activeTab === 'dashboard' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'
              }`}
            />
          </div>
          <span
            className={`text-[10px] leading-none tracking-tight ${
              activeTab === 'dashboard' ? 'font-black text-slate-900' : 'font-bold'
            }`}
          >
            {t('dock.dashboard')}
          </span>
        </button>

        {/* 4. اشتراک (Pricing) */}
        <button
          onClick={() => onNavigateTab('pricing')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-all duration-200 relative ${
            activeTab === 'pricing'
              ? 'text-slate-900 font-black'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {activeTab === 'pricing' && (
            <span className="absolute -top-1 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-full shadow-sm shadow-brand-500/50" />
          )}
          <Gem
            className={`h-5 w-5 ${
              activeTab === 'pricing' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'
            }`}
          />
          <span
            className={`text-[10px] leading-none tracking-tight ${
              activeTab === 'pricing' ? 'font-black text-slate-900' : 'font-bold'
            }`}
          >
            {t('dock.pricing')}
          </span>
        </button>

        {/* 5. پشتیبانی (Support) */}
        <button
          onClick={() => onNavigateTab('support')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-all duration-200 relative ${
            activeTab === 'support'
              ? 'text-slate-900 font-black'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {activeTab === 'support' && (
            <span className="absolute -top-1 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-full shadow-sm shadow-brand-500/50" />
          )}
          <Headphones
            className={`h-5 w-5 ${
              activeTab === 'support' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'
            }`}
          />
          <span
            className={`text-[10px] leading-none tracking-tight ${
              activeTab === 'support' ? 'font-black text-slate-900' : 'font-bold'
            }`}
          >
            {locale === 'fa' ? 'پشتیبانی' : 'Support'}
          </span>
        </button>
      </div>
    </nav>
  );
};
