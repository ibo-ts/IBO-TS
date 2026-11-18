import React from 'react';
import {
  Trophy,
  LayoutDashboard,
  Radio,
  Gem,
  Menu
} from 'lucide-react';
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
  onOpenMenu,
}) => {
  const { locale, t } = useI18n();

  return (
    <nav className="fixed bottom-3 inset-x-3 sm:hidden max-w-md mx-auto z-40 rounded-3xl border border-white/80 bg-white/90 backdrop-blur-2xl shadow-[0_12px_40px_rgba(0,0,0,0.12)] p-1 pb-safe transition-all">
      <div className="flex h-14 items-center justify-around px-1">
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

        {/* 2. داشبورد (Dashboard) */}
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
          <LayoutDashboard
            className={`h-5 w-5 ${
              activeTab === 'dashboard' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'
            }`}
          />
          <span
            className={`text-[10px] leading-none tracking-tight ${
              activeTab === 'dashboard' ? 'font-black text-slate-900' : 'font-bold'
            }`}
          >
            {t('dock.dashboard')}
          </span>
        </button>

        {/* 3. ربات اتوتریدر (Bot Trader / Prominent Center) */}
        <button
          onClick={() => onNavigateTab('settings')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-all duration-200 relative ${
            activeTab === 'settings'
              ? 'text-slate-900 font-black'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {activeTab === 'settings' && (
            <span className="absolute -top-1 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-full shadow-sm shadow-brand-500/50" />
          )}
          <div
            className={`flex items-center justify-center ${
              activeTab === 'settings'
                ? 'p-1 rounded-xl bg-gradient-to-br from-brand-50 to-indigo-50 border border-brand-200/80 shadow-sm'
                : ''
            }`}
          >
            <Radio
              className={`h-5 w-5 ${
                activeTab === 'settings'
                  ? 'stroke-[2.5px] text-brand-600 animate-pulse'
                  : 'stroke-2 text-slate-400'
              }`}
            />
          </div>
          <span
            className={`text-[10px] leading-none tracking-tight ${
              activeTab === 'settings' ? 'font-black text-slate-900' : 'font-bold'
            }`}
          >
            {locale === 'fa' ? 'ربات اتوتریدر' : 'Auto Bot'}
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

        {/* 5. منو (Categorized Menu Drawer Toggle) */}
        <button
          onClick={onOpenMenu ? onOpenMenu : () => onNavigateTab('download')}
          className="flex flex-col items-center justify-center gap-1 w-full h-full text-center text-slate-500 hover:text-slate-800 transition-colors"
        >
          <Menu className="h-5 w-5 stroke-2 text-slate-400" />
          <span className="text-[10px] leading-none tracking-tight font-bold">
            {locale === 'fa' ? 'منو' : 'Menu'}
          </span>
        </button>
      </div>
    </nav>
  );
};
