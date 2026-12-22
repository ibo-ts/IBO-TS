import React from 'react';
import { Trophy, LayoutDashboard, Radio, Gem, Headphones } from '../common/TailwindIcons';
import { useI18n } from '../../i18n';

interface BottomDockProps { activeTab?: string; onNavigateTab: (tab: string) => void; isApk?: boolean; isLoggedIn?: boolean; onLogout?: () => void; onOpenMenu?: () => void; }

export const BottomDock: React.FC<BottomDockProps> = ({ activeTab = 'dashboard', onNavigateTab }) => {
  const { t } = useI18n();
  const items = [
    { id: 'performance', label: t('dock.performance'), icon: Trophy },
    { id: 'signals', label: t('dock.signals'), icon: Radio },
    { id: 'dashboard', label: t('dock.dashboard'), icon: LayoutDashboard },
    { id: 'pricing', label: t('dock.pricing'), icon: Gem },
    { id: 'support', label: t('common.support'), icon: Headphones },
  ];

  return (
    <nav aria-label="Primary navigation" className="fixed inset-x-0 bottom-0 z-50 mx-auto w-full border-t border-line bg-surface/95 px-safe pb-safe backdrop-blur-xl sm:bottom-4 sm:w-auto sm:max-w-xl sm:rounded-[16px] sm:border">
      <div className="flex h-16 items-center justify-around gap-1 px-2 sm:h-14 sm:gap-2">
        {items.map(({ id, label, icon: Icon }) => {
          const isActive = activeTab === id;
          return (
            <button key={id} onClick={() => onNavigateTab(id)} aria-current={isActive ? 'page' : undefined} className={`relative flex h-full min-w-0 flex-1 flex-col items-center justify-center gap-1 rounded-[10px] px-1 text-center transition-colors ${isActive ? 'text-primary' : 'text-secondary hover:bg-elevated hover:text-primary'}`}>
              <Icon className={`h-5 w-5 ${isActive ? 'text-brand' : ''}`} aria-hidden="true" />
              <span className="max-w-full truncate text-[10px] font-medium leading-none">{label}</span>
              {isActive && <span className="absolute bottom-1 h-0.5 w-8 rounded-full bg-brand" aria-hidden="true" />}
            </button>
          );
        })}
      </div>
    </nav>
  );
};
