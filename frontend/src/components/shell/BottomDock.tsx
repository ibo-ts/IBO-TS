import React from 'react';
import {
  Trophy,
  LayoutDashboard,
  Radio,
  Gem,
  Smartphone,
  LogOut
} from 'lucide-react';

interface BottomDockProps {
  activeTab?: string;
  onNavigateTab: (tab: string) => void;
  isApk?: boolean;
  isLoggedIn?: boolean;
  onLogout?: () => void;
}

export const BottomDock: React.FC<BottomDockProps> = ({
  activeTab = 'dashboard',
  onNavigateTab,
  isApk = false,
  isLoggedIn = false,
  onLogout,
}) => {
  return (
    <nav className="fixed bottom-0 left-0 right-0 z-40 border-t border-slate-200/90 bg-white/95 backdrop-blur-2xl supports-[backdrop-filter]:bg-white/90 sm:hidden pb-safe shadow-[0_-10px_35px_rgba(0,0,0,0.08)]">
      <div className="flex h-16 items-center justify-around px-2 max-w-lg mx-auto">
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
            <span className="absolute top-0 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-b-md shadow-sm shadow-brand-500/50" />
          )}
          <Trophy className={`h-5 w-5 ${activeTab === 'performance' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'}`} />
          <span className={`text-[10px] leading-none tracking-tight ${activeTab === 'performance' ? 'font-black text-slate-900' : 'font-bold'}`}>کارنامه</span>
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
            <span className="absolute top-0 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-b-md shadow-sm shadow-brand-500/50" />
          )}
          <LayoutDashboard className={`h-5 w-5 ${activeTab === 'dashboard' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'}`} />
          <span className={`text-[10px] leading-none tracking-tight ${activeTab === 'dashboard' ? 'font-black text-slate-900' : 'font-bold'}`}>داشبورد</span>
        </button>

        {/* 3. خانه / سیگنال‌ها (Signals / Home - Prominent Center) */}
        <button
          onClick={() => onNavigateTab('signals')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-all duration-200 relative ${
            activeTab === 'signals'
              ? 'text-slate-900 font-black'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {activeTab === 'signals' && (
            <span className="absolute top-0 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-b-md shadow-sm shadow-brand-500/50" />
          )}
          <div className={`flex items-center justify-center ${activeTab === 'signals' ? 'p-1 rounded-xl bg-gradient-to-br from-brand-50 to-indigo-50 border border-brand-200/80 shadow-sm' : ''}`}>
            <Radio className={`h-5 w-5 ${activeTab === 'signals' ? 'stroke-[2.5px] text-brand-600 animate-pulse' : 'stroke-2 text-slate-400'}`} />
          </div>
          <span className={`text-[10px] leading-none tracking-tight ${activeTab === 'signals' ? 'font-black text-slate-900' : 'font-bold'}`}>سیگنال‌ها</span>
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
            <span className="absolute top-0 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-b-md shadow-sm shadow-brand-500/50" />
          )}
          <Gem className={`h-5 w-5 ${activeTab === 'pricing' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'}`} />
          <span className={`text-[10px] leading-none tracking-tight ${activeTab === 'pricing' ? 'font-black text-slate-900' : 'font-bold'}`}>اشتراک</span>
        </button>

        {/* 5. اپلیکیشن یا خروج (App / Logout for APK) */}
        {isApk && isLoggedIn ? (
          <button
            onClick={onLogout}
            className="flex flex-col items-center justify-center gap-1 w-full h-full text-center text-rose-500 hover:text-rose-700 transition-colors"
          >
            <LogOut className="h-5 w-5 stroke-2" />
            <span className="text-[10px] leading-none tracking-tight font-black">خروج</span>
          </button>
        ) : (
          <button
            onClick={() => onNavigateTab('download')}
            className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-all duration-200 relative ${
              activeTab === 'download'
                ? 'text-slate-900 font-black'
                : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            {activeTab === 'download' && (
              <span className="absolute top-0 inset-x-3 h-1 bg-gradient-to-r from-brand-600 via-indigo-600 to-purple-600 animate-gradient-flow rounded-b-md shadow-sm shadow-brand-500/50" />
            )}
            <Smartphone className={`h-5 w-5 ${activeTab === 'download' ? 'stroke-[2.5px] text-brand-600' : 'stroke-2 text-slate-400'}`} />
            <span className={`text-[10px] leading-none tracking-tight ${activeTab === 'download' ? 'font-black text-slate-900' : 'font-bold'}`}>اپلیکیشن</span>
          </button>
        )}
      </div>
    </nav>
  );
};
