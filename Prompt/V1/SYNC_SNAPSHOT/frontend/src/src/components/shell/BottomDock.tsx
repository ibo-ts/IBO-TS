import React from 'react';
import { Home, Zap, Sliders, LineChart, User } from 'lucide-react';

interface BottomDockProps {
  activeTab?: string;
}

export const BottomDock: React.FC<BottomDockProps> = ({ activeTab = 'dashboard' }) => {
  const navItems = [
    { id: 'dashboard', label: 'داشبورد', icon: Home, href: '/dashboard.html' },
    { id: 'signals', label: 'سیگنال‌ها', icon: Zap, href: '/signals.html' },
    { id: 'performance', label: 'عملکرد', icon: LineChart, href: '/performance.html' },
    { id: 'settings', label: 'تنظیمات', icon: Sliders, href: '/settings.html' },
    { id: 'profile', label: 'پروفایل', icon: User, href: '/profile.html' },
  ];

  return (
    <nav className="fixed bottom-0 left-0 right-0 z-40 border-t border-slate-200 bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/85 sm:hidden pb-safe">
      <div className="flex h-16 items-center justify-around px-2">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <a
              key={item.id}
              href={item.href}
              className={`flex flex-col items-center justify-center gap-1 w-full h-full text-center transition-colors ${
                isActive ? 'text-brand-600 font-bold' : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              <Icon className={`h-5 w-5 ${isActive ? 'stroke-[2.25px]' : 'stroke-2'}`} />
              <span className="text-[10px] leading-none tracking-tight">{item.label}</span>
            </a>
          );
        })}
      </div>
    </nav>
  );
};
