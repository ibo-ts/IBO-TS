import React from 'react';
import {
  Trophy,
  LayoutDashboard,
  Home,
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
    <nav className="fixed bottom-0 left-0 right-0 z-40 border-t border-slate-200 bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/85 sm:hidden pb-safe shadow-lg">
      <div className="flex h-16 items-center justify-around px-2">
        {/* 1. کارنامه (Performance) */}
        <button
          onClick={() => onNavigateTab('performance')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-colors ${
            activeTab === 'performance' ? 'text-brand-600 font-bold' : 'text-slate-500 hover:text-slate-900'
          }`}
        >
          <Trophy className={`h-5 w-5 ${activeTab === 'performance' ? 'stroke-[2.25px]' : 'stroke-2'}`} />
          <span className="text-[10px] leading-none tracking-tight">کارنامه</span>
        </button>

        {/* 2. داشبورد (Dashboard) */}
        <button
          onClick={() => onNavigateTab('dashboard')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-colors ${
            activeTab === 'dashboard' ? 'text-brand-600 font-bold' : 'text-slate-500 hover:text-slate-900'
          }`}
        >
          <LayoutDashboard className={`h-5 w-5 ${activeTab === 'dashboard' ? 'stroke-[2.25px]' : 'stroke-2'}`} />
          <span className="text-[10px] leading-none tracking-tight">داشبورد</span>
        </button>

        {/* 3. خانه / سیگنال‌ها (Home / Signals) */}
        <button
          onClick={() => onNavigateTab('signals')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-colors ${
            activeTab === 'signals' ? 'text-brand-600 font-bold' : 'text-slate-500 hover:text-slate-900'
          }`}
        >
          <Home className={`h-5 w-5 ${activeTab === 'signals' ? 'stroke-[2.25px]' : 'stroke-2'}`} />
          <span className="text-[10px] leading-none tracking-tight">سیگنال‌ها</span>
        </button>

        {/* 4. اشتراک (Pricing) */}
        <button
          onClick={() => onNavigateTab('pricing')}
          className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-colors ${
            activeTab === 'pricing' ? 'text-brand-600 font-bold' : 'text-slate-500 hover:text-slate-900'
          }`}
        >
          <Gem className={`h-5 w-5 ${activeTab === 'pricing' ? 'stroke-[2.25px]' : 'stroke-2'}`} />
          <span className="text-[10px] leading-none tracking-tight">اشتراک</span>
        </button>

        {/* 5. اپلیکیشن یا خروج (App / Logout for APK) */}
        {isApk && isLoggedIn ? (
          <button
            onClick={onLogout}
            className="flex flex-col items-center justify-center gap-1 w-full h-full text-center text-red-500 hover:text-red-700 transition-colors"
          >
            <LogOut className="h-5 w-5 stroke-2" />
            <span className="text-[10px] leading-none tracking-tight">خروج</span>
          </button>
        ) : (
          <button
            onClick={() => onNavigateTab('download')}
            className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-colors ${
              activeTab === 'download' ? 'text-brand-600 font-bold' : 'text-slate-500 hover:text-slate-900'
            }`}
          >
            <Smartphone className={`h-5 w-5 ${activeTab === 'download' ? 'stroke-[2.25px]' : 'stroke-2'}`} />
            <span className="text-[10px] leading-none tracking-tight">اپلیکیشن</span>
          </button>
        )}
      </div>
    </nav>
  );
};
