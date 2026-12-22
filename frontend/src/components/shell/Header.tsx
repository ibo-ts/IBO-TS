import React from 'react';
import { Download, Menu, Globe } from '../common/TailwindIcons';
import { BackToDashboardButton } from '../common/BackToDashboardButton';
import { useI18n } from '../../i18n';

export interface HeaderProps {
  systemStatus?: 'online' | 'degraded' | 'offline';
  title?: string;
  activeTab?: string;
  onNavigateTab: (tab: string) => void;
  onOpenDownload?: () => void;
  onOpenMenu?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  systemStatus = 'online', title = 'IBO-TS', activeTab = 'dashboard',
  onNavigateTab, onOpenDownload, onOpenMenu,
}) => {
  const { locale, setLocale, isApk, t } = useI18n();
  const statusLabel = systemStatus === 'online' ? t('common.online') : locale === 'fa' ? 'در حال اتصال' : 'Checking';

  return (
    <div className="sticky top-0 z-40 w-full px-safe pt-safe">
      <header className="mx-auto flex h-16 max-w-[1440px] items-center justify-between border-b border-line bg-base/90 px-4 backdrop-blur-xl sm:px-6">
        <div className="flex items-center gap-2 sm:gap-3">
          <button onClick={onOpenMenu} className="flex h-10 w-10 items-center justify-center rounded-[10px] border border-line bg-surface text-secondary transition-colors hover:border-brand hover:text-primary" aria-label={locale === 'fa' ? 'منوی ناوبری' : 'Navigation menu'}>
            <Menu className="h-5 w-5" />
          </button>
          {activeTab && activeTab !== 'dashboard' && <BackToDashboardButton onClick={() => onNavigateTab('dashboard')} compactOnMobile />}
        </div>

        <div className="flex items-center gap-2 sm:gap-3">
          <div className="hidden items-center gap-2 rounded-full border border-line bg-surface px-3 py-1.5 sm:flex">
            <span className={`h-2 w-2 rounded-full ${systemStatus === 'online' ? 'bg-trade-profit' : systemStatus === 'degraded' ? 'bg-trade-warning' : 'bg-trade-loss'}`} aria-hidden="true" />
            <span className="text-[11px] font-medium text-secondary">{statusLabel}</span>
          </div>
          {!isApk && (
            <button onClick={() => setLocale(locale === 'fa' ? 'en' : 'fa')} className="flex h-10 items-center gap-1.5 rounded-[10px] border border-line bg-surface px-3 text-xs font-semibold text-secondary transition-colors hover:border-brand hover:text-primary" title={locale === 'fa' ? 'Switch to English' : 'تغییر به فارسی'}>
              <Globe className="h-4 w-4 text-brand" /><span className="font-mono">{locale === 'fa' ? 'EN' : 'FA'}</span>
            </button>
          )}
          {!isApk && (
            <button onClick={() => (onOpenDownload ? onOpenDownload() : onNavigateTab('download'))} className="hidden h-10 items-center gap-2 rounded-[10px] bg-brand px-4 text-xs font-semibold text-white transition-colors hover:bg-[#6b9dff] sm:inline-flex">
              <Download className="h-4 w-4" /><span>{t('nav.download')}</span>
            </button>
          )}
          <button onClick={() => onNavigateTab('dashboard')} className="group flex items-center gap-2 rounded-[10px] text-end" aria-label={locale === 'fa' ? 'بازگشت به داشبورد' : 'Go to dashboard'}>
            <div className="hidden sm:block"><div className="flex items-center justify-end gap-2"><span className="text-sm font-bold tracking-tight text-primary">{title}</span><span className="rounded-full border border-brand/40 bg-brand/10 px-2 py-0.5 text-[9px] font-bold text-[#9bbcff]">V2.4</span></div><span className="mt-0.5 block text-[10px] text-secondary">{locale === 'fa' ? 'سامانه معاملات الگوریتمی' : 'QUANTITATIVE TRADING PLATFORM'}</span></div>
            <div className="flex h-9 w-9 items-center justify-center overflow-hidden rounded-[10px] border border-line bg-surface"><img src="/assets/ibots_logo_transparent.png" alt="IBO-TS" className="h-8 w-8 object-contain" /></div>
          </button>
        </div>
      </header>
    </div>
  );
};
